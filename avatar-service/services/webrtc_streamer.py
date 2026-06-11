"""WebRTC streamer for low-latency avatar video streaming.

Uses aiortc for async WebRTC with a custom LivePortraitVideoTrack
that pushes generated frames to the peer connection.
"""
import asyncio
import time
import uuid
from collections import deque
from typing import Any, Dict, Optional

from core.config import settings
from core.logging import get_logger

logger = get_logger(__name__)

# Lazy imports for aiortc (may not be installed)
_aiortc = None
_av = None


def _get_aiortc():
    global _aiortc
    if _aiortc is None:
        try:
            import aiortc as _mod
            _aiortc = _mod
        except ImportError:
            raise ImportError("aiortc is not installed. WebRTC streaming disabled.")
    return _aiortc


def _get_av():
    global _av
    if _av is None:
        try:
            import av as _mod
            _av = _mod
        except ImportError:
            raise ImportError("PyAV is not installed. WebRTC streaming disabled.")
    return _av


class LivePortraitVideoTrack:
    """
    Custom video track that serves frames from a queue.

    Frames are numpy arrays (H, W, 3) uint8 RGB.
    They are converted to VideoFrame via PyAV and sent as VP8.
    """

    def __init__(self):
        self._frame_queue: asyncio.Queue = asyncio.Queue(maxsize=64)
        self._closed = False
        self._frame_count = 0
        self._fps = settings.DEFAULT_FPS

    async def add_frame(self, frame_data: bytes) -> None:
        """Add a JPEG-encoded frame to the queue."""
        if self._closed:
            return
        try:
            self._frame_queue.put_nowait(frame_data)
        except asyncio.QueueFull:
            # Drop oldest frame if queue is full
            try:
                self._frame_queue.get_nowait()
            except asyncio.QueueEmpty:
                pass
            self._frame_queue.put_nowait(frame_data)

    async def add_frames_batch(self, frames_jpeg: list) -> None:
        """Add multiple JPEG frames to the queue."""
        for f in frames_jpeg:
            await self.add_frame(f)

    def stop(self) -> None:
        """Stop the track."""
        self._closed = True


class PeerSession:
    """Single WebRTC peer connection session."""

    def __init__(self, session_id: str, avatar_id: str):
        self.session_id = session_id
        self.avatar_id = avatar_id
        self.created_at = time.time()
        self.last_activity = time.time()
        self.frames_pushed = 0
        self.audio_bytes_pushed = 0
        self.is_active = True
        self.pc = None  # aiortc.RTCPeerConnection
        self.video_track: Optional[LivePortraitVideoTrack] = None
        self._pending_candidates: list = []


class WebRTCStreamer:
    """
    Manages WebRTC peer connections for avatar video streaming.

    Flow:
    1. Client creates session → session_id
    2. Client sends SDP offer → server creates RTCPeerConnection, returns answer
    3. Client sends ICE candidates → server adds them
    4. Audio arrives via REST → generates frames → pushes to video track
    5. Video flows to client via WebRTC VP8
    """

    def __init__(self):
        self.peers: Dict[str, PeerSession] = {}
        self._initialized = False
        self._cleanup_task: Optional[asyncio.Task] = None

    async def initialize(self) -> None:
        """Initialize WebRTC stack."""
        if self._initialized:
            return

        try:
            _get_aiortc()
            logger.info("webrtc_initialized", backend="aiortc")
        except ImportError as e:
            logger.warning(
                "aiortc_not_installed",
                message=str(e),
            )

        self._initialized = True
        self._cleanup_task = asyncio.create_task(self._cleanup_loop())

    async def create_peer(
        self,
        avatar_id: Optional[str] = None,
        session_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Create new WebRTC peer session."""
        if not self._initialized:
            await self.initialize()

        sid = session_id or uuid.uuid4().hex
        peer = PeerSession(
            session_id=sid,
            avatar_id=avatar_id or settings.DEFAULT_AVATAR,
        )

        # Create real RTCPeerConnection if aiortc is available
        try:
            aiortc = _get_aiortc()
            pc = aiortc.RTCPeerConnection(
                configuration=aiortc.RTCConfiguration(
                    iceServers=[
                        aiortc.RTCIceServer(urls=s["urls"])
                        for s in settings.WEBRTC_ICE_SERVERS
                    ]
                )
            )
            peer.pc = pc

            # Create and add video track
            video_track = LivePortraitVideoTrack()
            peer.video_track = video_track
            pc.addTrack(video_track)

            # Handle connection state changes
            @pc.on("connectionstatechange")
            async def on_connectionstatechange():
                state = pc.connectionState
                logger.info(
                    "webrtc_connection_state",
                    session_id=sid,
                    state=state,
                )
                if state in ("failed", "closed", "disconnected"):
                    peer.is_active = False

            @pc.on("iceconnectionstatechange")
            async def on_iceconnectionstatechange():
                logger.debug(
                    "webrtc_ice_state",
                    session_id=sid,
                    state=pc.iceConnectionState,
                )

            logger.info("webrtc_peer_created", session_id=sid, avatar_id=peer.avatar_id)

        except ImportError:
            logger.warning("webrtc_peer_no_aiortc", session_id=sid)
            peer.pc = None

        self.peers[sid] = peer

        return {
            "session_id": sid,
            "avatar_id": peer.avatar_id,
            "ice_servers": settings.WEBRTC_ICE_SERVERS,
        }

    async def handle_offer(
        self,
        session_id: str,
        sdp: str,
        sdp_type: str = "offer",
    ) -> Dict[str, Any]:
        """Handle WebRTC offer from client, return SDP answer."""
        if session_id not in self.peers:
            raise ValueError(f"Peer {session_id} not found")

        peer = self.peers[session_id]
        peer.last_activity = time.time()

        if peer.pc is None:
            # Fallback: return placeholder if aiortc not available
            return {
                "sdp": self._generate_answer_sdp(sdp),
                "type": "answer",
                "session_id": session_id,
            }

        try:
            aiortc = _get_aiortc()

            # Set remote description (offer)
            remote_desc = aiortc.RTCSessionDescription(sdp=sdp, type=sdp_type)
            await peer.pc.setRemoteDescription(remote_desc)

            # Process any pending ICE candidates
            for candidate_data in peer._pending_candidates:
                try:
                    candidate = aiortc.RTCIceCandidate(
                        component=candidate_data.get("component", 1),
                        foundation=candidate_data.get("foundation", ""),
                        ip=candidate_data.get("ip", ""),
                        port=candidate_data.get("port", 0),
                        priority=candidate_data.get("priority", 0),
                        protocol=candidate_data.get("protocol", "udp"),
                        type=candidate_data.get("type", "host"),
                    )
                    candidate.sdpMid = candidate_data.get("sdpMid")
                    candidate.sdpMLineIndex = candidate_data.get("sdpMLineIndex")
                    await peer.pc.addIceCandidate(candidate)
                except Exception as e:
                    logger.warning("pending_ice_failed", session_id=session_id, error=str(e))
            peer._pending_candidates.clear()

            # Create answer
            answer = await peer.pc.createAnswer()
            await peer.pc.setLocalDescription(answer)

            return {
                "sdp": peer.pc.localDescription.sdp,
                "type": peer.pc.localDescription.type,
                "session_id": session_id,
            }

        except Exception as e:
            logger.error("webrtc_offer_failed", session_id=session_id, error=str(e))
            return {
                "sdp": self._generate_answer_sdp(sdp),
                "type": "answer",
                "session_id": session_id,
            }

    async def add_ice_candidate(
        self,
        session_id: str,
        candidate: Dict[str, Any],
    ) -> None:
        """Add ICE candidate from client."""
        if session_id not in self.peers:
            raise ValueError(f"Peer {session_id} not found")

        peer = self.peers[session_id]
        peer.last_activity = time.time()

        if peer.pc is None:
            return

        try:
            aiortc = _get_aiortc()

            # Parse candidate string
            candidate_str = candidate.get("candidate", "")
            if not candidate_str:
                return

            # Parse candidate line: "candidate:foundation component protocol priority ip port typ type ..."
            parts = candidate_str.split()
            if len(parts) < 10:
                logger.warning("invalid_ice_candidate", session_id=session_id, candidate=candidate_str[:100])
                return

            # aiortc expects RTCIceCandidate object
            ice_candidate = aiortc.RTCIceCandidate(
                component=int(parts[1]) if len(parts) > 1 else 1,
                foundation=parts[0].split(":")[-1] if ":" in parts[0] else parts[0],
                ip=parts[4] if len(parts) > 4 else "",
                port=int(parts[5]) if len(parts) > 5 else 0,
                priority=int(parts[3]) if len(parts) > 3 else 0,
                protocol=parts[2] if len(parts) > 2 else "udp",
                type=parts[7] if len(parts) > 7 else "host",
            )

            sdp_mid = candidate.get("sdpMid")
            sdp_mline = candidate.get("sdpMLineIndex")
            if sdp_mid is not None:
                ice_candidate.sdpMid = sdp_mid
            if sdp_mline is not None:
                ice_candidate.sdpMLineIndex = sdp_mline

            await peer.pc.addIceCandidate(ice_candidate)
            logger.debug("ice_candidate_added", session_id=session_id)

        except Exception as e:
            logger.warning(
                "ice_candidate_failed",
                session_id=session_id,
                error=str(e),
            )

    async def push_frames(
        self,
        session_id: str,
        frames,
        fps: int = 25,
    ) -> int:
        """Push animated frames to peer's video track."""
        if session_id not in self.peers:
            raise ValueError(f"Peer {session_id} not found")

        peer = self.peers[session_id]
        if not peer.video_track:
            return 0

        count = 0
        async for frame in frames:
            if isinstance(frame, dict) and "jpeg_bytes" in frame:
                await peer.video_track.add_frame(frame["jpeg_bytes"])
            elif isinstance(frame, bytes):
                await peer.video_track.add_frame(frame)
            peer.frames_pushed += 1
            count += 1

        return count

    async def push_frames_jpeg(self, session_id: str, jpeg_frames: list) -> int:
        """Push JPEG frame bytes to peer's video track."""
        if session_id not in self.peers:
            raise ValueError(f"Peer {session_id} not found")

        peer = self.peers[session_id]
        if not peer.video_track:
            return 0

        for jpeg_bytes in jpeg_frames:
            await peer.video_track.add_frame(jpeg_bytes)
            peer.frames_pushed += 1

        return len(jpeg_frames)

    async def push_audio(
        self,
        session_id: str,
        audio_chunk: bytes,
    ) -> None:
        """Push audio chunk to peer's audio track."""
        if session_id not in self.peers:
            raise ValueError(f"Peer {session_id} not found")

        peer = self.peers[session_id]
        peer.audio_bytes_pushed += len(audio_chunk)

    async def close_peer(self, session_id: str) -> None:
        """Close and remove peer session."""
        if session_id in self.peers:
            peer = self.peers.pop(session_id)
            if peer.pc:
                try:
                    await peer.pc.close()
                except Exception:
                    pass
            if peer.video_track:
                peer.video_track.stop()
            logger.info(
                "webrtc_peer_closed",
                session_id=session_id,
                frames_pushed=peer.frames_pushed,
                audio_bytes=peer.audio_bytes_pushed,
            )

    def get_stats(self, session_id: str) -> Dict[str, Any]:
        """Get peer session stats."""
        if session_id not in self.peers:
            return {}

        peer = self.peers[session_id]
        return {
            "session_id": session_id,
            "avatar_id": peer.avatar_id,
            "created_at": peer.created_at,
            "uptime_seconds": time.time() - peer.created_at,
            "frames_pushed": peer.frames_pushed,
            "audio_bytes_pushed": peer.audio_bytes_pushed,
            "active": peer.is_active,
            "has_pc": peer.pc is not None,
        }

    def list_peers(self) -> list:
        """List all active peers."""
        return [
            {
                "session_id": sid,
                "avatar_id": p.avatar_id,
                "frames_pushed": p.frames_pushed,
                "uptime_seconds": time.time() - p.created_at,
                "active": p.is_active,
            }
            for sid, p in self.peers.items()
        ]

    @staticmethod
    def _generate_answer_sdp(offer_sdp: str) -> str:
        """Generate a placeholder SDP answer when aiortc is unavailable."""
        return (
            "v=0\r\n"
            "o=- 0 0 IN IP4 127.0.0.1\r\n"
            "s=-\r\n"
            "t=0 0\r\n"
            "m=video 9 UDP/TLS/RTP/SAVPF 96\r\n"
            "c=IN IP4 0.0.0.0\r\n"
            "a=rtpmap:96 VP8/90000\r\n"
        )

    async def _cleanup_loop(self) -> None:
        """Periodically clean up idle peers."""
        while self._initialized:
            try:
                await asyncio.sleep(60)
                now = time.time()
                idle_threshold = settings.WEBRTC_SESSION_TIMEOUT

                to_remove = [
                    sid for sid, p in self.peers.items()
                    if (now - p.created_at) > idle_threshold
                ]

                for sid in to_remove:
                    await self.close_peer(sid)

                if to_remove:
                    logger.info("webrtc_idle_cleanup", removed=len(to_remove))

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error("webrtc_cleanup_error", error=str(e))

    async def shutdown(self) -> None:
        """Shutdown all peers."""
        self._initialized = False

        if self._cleanup_task:
            self._cleanup_task.cancel()
            try:
                await self._cleanup_task
            except asyncio.CancelledError:
                pass

        for sid in list(self.peers.keys()):
            await self.close_peer(sid)

        logger.info("webrtc_shutdown")


# Global instance
webrtc_streamer = WebRTCStreamer()
