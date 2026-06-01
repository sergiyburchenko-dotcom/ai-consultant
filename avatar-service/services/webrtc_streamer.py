"""WebRTC streamer for low-latency avatar video streaming."""
import asyncio
import time
import uuid
from pathlib import Path
from typing import Any, Dict, Optional

from core.config import settings
from core.logging import get_logger

logger = get_logger(__name__)


class WebRTCStreamer:
    """
    Manages WebRTC peer connections for avatar video streaming.

    Architecture:
    - Each client gets a peer connection
    - Avatar frames are pushed as video track
    - Audio is streamed as separate audio track (synchronized)
    - Signaling via REST/SSE (not WebSocket-in-WebRTC)

    Uses aiortc for async WebRTC.
    """

    def __init__(self):
        self.peers: Dict[str, "PeerSession"] = {}
        self._initialized = False
        self._cleanup_task: Optional[asyncio.Task] = None

    async def initialize(self) -> None:
        """Initialize WebRTC stack."""
        if self._initialized:
            return

        try:
            import aiortc  # noqa: F401
            logger.info("webrtc_initialized", backend="aiortc")
        except ImportError:
            logger.warning(
                "aiortc_not_installed",
                message="aiortc not available, WebRTC streaming disabled",
            )

        self._initialized = True
        # Start cleanup task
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
        self.peers[sid] = peer

        logger.info("webrtc_peer_created", session_id=sid, avatar_id=peer.avatar_id)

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
        """Handle WebRTC offer from client."""
        if session_id not in self.peers:
            raise ValueError(f"Peer {session_id} not found")

        peer = self.peers[session_id]

        # In real implementation, use aiortc RTCPeerConnection
        # from aiortc import RTCPeerConnection, RTCSessionDescription

        # pc = RTCPeerConnection()
        # await pc.setRemoteDescription(RTCSessionDescription(sdp=sdp, type=sdp_type))
        # answer = await pc.createAnswer()
        # await pc.setLocalDescription(answer)
        # return {"sdp": pc.localDescription.sdp, "type": pc.localDescription.type}

        # Placeholder response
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

        # In real impl: pc.addIceCandidate(candidate)
        logger.debug("ice_candidate_added", session_id=session_id)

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
        count = 0

        async for frame in frames:
            # In real impl: video_track.push_frame(frame)
            peer.frames_pushed += 1
            count += 1

        return count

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
            # In real impl: await peer.pc.close()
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
        }

    def list_peers(self) -> list:
        """List all active peers."""
        return [
            {
                "session_id": sid,
                "avatar_id": p.avatar_id,
                "frames_pushed": p.frames_pushed,
                "uptime_seconds": time.time() - p.created_at,
            }
            for sid, p in self.peers.items()
        ]

    @staticmethod
    def _generate_answer_sdp(offer_sdp: str) -> str:
        """Generate a placeholder SDP answer."""
        # In real implementation, this comes from aiortc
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


# Global instance
webrtc_streamer = WebRTCStreamer()
