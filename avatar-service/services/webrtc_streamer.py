"""WebRTC streamer for low-latency avatar video streaming.

Uses aiortc with a proper VideoStreamTrack subclass that yields
JPEG frames from an async queue via recv().
"""
import asyncio
import contextlib
import fractions
import time
import uuid
from typing import Any

from core.config import settings
from core.logging import get_logger

logger = get_logger(__name__)

_aiortc = None
_av = None
_bg_tasks: set = set()


def _get_aiortc():
    global _aiortc
    if _aiortc is None:
        import aiortc as _mod

        # Monkey-patch and_direction in rtcpeerconnection to handle None values gracefully
        from aiortc import rtcpeerconnection as _rpc
        _orig_and_direction = _rpc.and_direction
        def _safe_and_direction(a, b):
            if a is None or b is None:
                return a if a is not None else (b if b is not None else "inactive")
            return _orig_and_direction(a, b)
        _rpc.and_direction = _safe_and_direction
        _aiortc = _mod
    return _aiortc


def _get_av():
    global _av
    if _av is None:
        import av as _mod
        _av = _mod
    return _av


class FrameQueue:
    """Thread-safe async queue for JPEG frames."""

    def __init__(self, maxsize: int = 64):
        self._queue: asyncio.Queue = asyncio.Queue(maxsize=maxsize)
        self._closed = False

    def put_nowait(self, item):
        if self._closed:
            return
        try:
            self._queue.put_nowait(item)
        except asyncio.QueueFull:
            with contextlib.suppress(asyncio.QueueEmpty):
                self._queue.get_nowait()
            self._queue.put_nowait(item)

    async def get(self, timeout: float = 5.0):
        return await asyncio.wait_for(self._queue.get(), timeout=timeout)

    def close(self):
        self._closed = True
        with contextlib.suppress(asyncio.QueueFull):
            self._queue.put_nowait(None)


class PushVideoStreamTrack:
    """
    Video track that yields frames from a queue.

    This class provides the interface expected by aiortc's
    addTrack(): kind, id, readyState, on, remove_all_listeners, stop, recv.
    """

    kind = "video"

    def __init__(self, fps: int = 15):
        self._id = str(uuid.uuid4())
        self._fps = fps
        self._frame_queue = FrameQueue()
        self._ended = False
        self._listeners: dict[str, list] = {}
        # aiortc timing state
        self._started = False
        self._start_time: float = 0
        self._timestamp: int = 0

    @property
    def id(self) -> str:
        return self._id

    @property
    def readyState(self) -> str:  # noqa: N802 - mirrors WebRTC MediaStreamTrack API
        return "ended" if self._ended else "live"

    def on(self, event: str, listener) -> None:
        if event not in self._listeners:
            self._listeners[event] = []
        self._listeners[event].append(listener)

    def remove_listener(self, event: str, listener) -> None:
        if event in self._listeners:
            self._listeners[event] = [kept for kept in self._listeners[event] if kept is not listener]

    def remove_all_listeners(self) -> None:
        self._listeners.clear()

    def emit(self, event: str) -> None:
        for listener in list(self._listeners.get(event, [])):
            with contextlib.suppress(Exception):
                listener()

    def stop(self) -> None:
        if not self._ended:
            self._ended = True
            self._frame_queue.close()
            self.emit("ended")
            self.remove_all_listeners()

    async def push_frame(self, jpeg_bytes: bytes) -> None:
        """Push a JPEG frame into the queue."""
        self._frame_queue.put_nowait(jpeg_bytes)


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
        self.pc = None
        self.video_track: PushVideoStreamTrack | None = None
        self._pending_candidates: list = []
        self._out_candidates: list = []


class WebRTCStreamer:
    """Manages WebRTC peer connections for avatar video streaming."""

    def __init__(self):
        self.peers: dict[str, PeerSession] = {}
        self._initialized = False
        self._cleanup_task: asyncio.Task | None = None

    async def initialize(self) -> None:
        if self._initialized:
            return
        try:
            aiortc = _get_aiortc()
            logger.info("webrtc_initialized", backend="aiortc", version=getattr(aiortc, '__version__', 'unknown'))
        except ImportError as e:
            logger.warning("aiortc_not_installed", message=str(e))
        self._initialized = True
        self._cleanup_task = asyncio.create_task(self._cleanup_loop())

    async def create_peer(
        self,
        avatar_id: str | None = None,
        session_id: str | None = None,
    ) -> dict[str, Any]:
        if not self._initialized:
            await self.initialize()

        sid = session_id or uuid.uuid4().hex
        peer = PeerSession(
            session_id=sid,
            avatar_id=avatar_id or settings.DEFAULT_AVATAR,
        )

        try:
            aiortc = _get_aiortc()
            pc = aiortc.RTCPeerConnection(
                configuration=aiortc.RTCConfiguration(
                    iceServers=[
                        aiortc.RTCIceServer(
                            urls=s["urls"],
                            username=s.get("username", ""),
                            credential=s.get("credential", ""),
                        )
                        for s in settings.WEBRTC_ICE_SERVERS_INTERNAL
                    ]
                )
            )
            peer.pc = pc

            push_track = PushVideoStreamTrack(fps=15)
            peer.video_track = push_track
            wrapped = _wrap_push_track(push_track)
            pc.addTrack(wrapped)

            @pc.on("connectionstatechange")
            async def on_connectionstatechange():
                state = pc.connectionState
                logger.info("webrtc_connection_state", session_id=sid, state=state)
                if state in ("failed", "closed", "disconnected"):
                    peer.is_active = False
                if state in ("failed", "closed"):
                    _ct = asyncio.create_task(self.close_peer(sid))
                    _bg_tasks.add(_ct)
                    _ct.add_done_callback(_bg_tasks.discard)

            @pc.on("icecandidate")
            async def on_icecandidate(candidate):
                if candidate:
                    peer._out_candidates.append({
                        "candidate": candidate.candidate,
                        "sdpMid": candidate.sdpMid,
                        "sdpMLineIndex": candidate.sdpMLineIndex,
                    })

            logger.info("webrtc_peer_created", session_id=sid, avatar_id=peer.avatar_id)

        except Exception as e:
            logger.error("webrtc_peer_create_failed", session_id=sid, error=str(e), exc_info=True)
            raise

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
    ) -> dict[str, Any]:
        if session_id not in self.peers:
            raise ValueError(f"Peer {session_id} not found")

        peer = self.peers[session_id]
        peer.last_activity = time.time()

        if peer.pc is None:
            fallback_sdp = self._generate_answer_sdp(sdp)
            fallback_sdp = self._fix_sdp_answer(fallback_sdp)
            return {
                "sdp": fallback_sdp,
                "type": "answer",
                "session_id": session_id,
            }

        try:
            aiortc = _get_aiortc()

            logger.info("webrtc_offer_received", session_id=session_id, sdp_length=len(sdp), sdp_preview=sdp[:500])

            remote_desc = aiortc.RTCSessionDescription(sdp=sdp, type=sdp_type)
            await peer.pc.setRemoteDescription(remote_desc)

            # Fix transceiver directions — aiortc sometimes leaves direction/_offerDirection as None
            # for transceivers created from the remote offer, which causes
            # and_direction() in setLocalDescription to throw ValueError: None is not in list
            for transceiver in peer.pc.getTransceivers():
                if transceiver.kind == "video":
                    if transceiver.direction != "sendonly":
                        transceiver.direction = "sendonly"
                    if getattr(transceiver, "_offerDirection", None) is None:
                        transceiver._offerDirection = "recvonly"
                elif transceiver.kind == "audio":
                    if transceiver.direction != "inactive":
                        transceiver.direction = "inactive"
                    if getattr(transceiver, "_offerDirection", None) is None:
                        transceiver._offerDirection = "inactive"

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

            answer = await peer.pc.createAnswer()
            try:
                await peer.pc.setLocalDescription(answer)
            except Exception as gather_err:
                logger.warning("webrtc_ice_gather_failed", session_id=session_id, error=str(gather_err))
                # ICE gathering failed (e.g. TURN 401). aiortc may not set localDescription
                # if __gather() fails. Fall through using the raw answer SDP from createAnswer().

            answer_sdp = (peer.pc.localDescription.sdp if peer.pc.localDescription else answer.sdp)
            logger.info("webrtc_answer_raw", session_id=session_id, raw_length=len(answer_sdp), raw_preview=answer_sdp[:500])
            answer_sdp = self._fix_sdp_answer(answer_sdp)
            logger.info("webrtc_answer_generated", session_id=session_id, sdp=answer_sdp)

            # Debug: check for known Chrome-rejected lines
            for bad in ["fmtp:114", "fmtp:115", "rtpmap:109", "rtpmap:110", "rtpmap:113", "rtpmap:114", "rtpmap:115", "ice-options", "end-of-candidates", "a=candidate"]:
                if bad in answer_sdp:
                    logger.warning("webrtc_sdp_bad_line_found", session_id=session_id, bad_line=bad)

            return {
                "sdp": answer_sdp,
                "type": "answer",
                "session_id": session_id,
            }

        except Exception as e:
            logger.error("webrtc_offer_failed", session_id=session_id, error=str(e), exc_info=True)
            fallback_sdp = self._generate_answer_sdp(sdp)
            fallback_sdp = self._fix_sdp_answer(fallback_sdp)
            return {
                "sdp": fallback_sdp,
                "type": "answer",
                "session_id": session_id,
            }

    async def add_ice_candidate(
        self,
        session_id: str,
        candidate: dict[str, Any],
    ) -> list:
        if session_id not in self.peers:
            raise ValueError(f"Peer {session_id} not found")

        peer = self.peers[session_id]
        peer.last_activity = time.time()

        if peer.pc is None:
            return []

        try:
            aiortc = _get_aiortc()

            candidate_str = candidate.get("candidate", "")
            if not candidate_str:
                return peer._out_candidates

            parts = candidate_str.split()
            if len(parts) < 10:
                return peer._out_candidates

            ice_candidate = aiortc.RTCIceCandidate(
                component=int(parts[1]) if len(parts) > 1 else 1,
                foundation=parts[0].split(":")[-1] if ":" in parts[0] else parts[0],
                ip=parts[4] if len(parts) > 4 else "",
                port=int(parts[5]) if len(parts) > 5 else 0,
                priority=int(parts[3]) if len(parts) > 3 else 0,
                protocol=parts[2] if len(parts) > 2 else "udp",
                type=parts[8] if len(parts) > 8 else "host",
            )

            sdp_mid = candidate.get("sdpMid")
            sdp_mline = candidate.get("sdpMLineIndex")
            if sdp_mid is not None:
                ice_candidate.sdpMid = sdp_mid
            if sdp_mline is not None:
                ice_candidate.sdpMLineIndex = sdp_mline

            await peer.pc.addIceCandidate(ice_candidate)

        except Exception as e:
            logger.warning("ice_candidate_failed", session_id=session_id, error=str(e))

        out = list(peer._out_candidates)
        peer._out_candidates.clear()
        return out

    async def push_frames_jpeg(self, session_id: str, jpeg_frames: list) -> int:
        if session_id not in self.peers:
            raise ValueError(f"Peer {session_id} not found")

        peer = self.peers[session_id]
        if not peer.video_track:
            return 0

        count = 0
        for jpeg_bytes in jpeg_frames:
            await peer.video_track.push_frame(jpeg_bytes)
            peer.frames_pushed += 1
            count += 1

        return count

    async def push_audio(self, session_id: str, audio_chunk: bytes) -> None:
        if session_id not in self.peers:
            raise ValueError(f"Peer {session_id} not found")
        peer = self.peers[session_id]
        peer.audio_bytes_pushed += len(audio_chunk)

    async def close_peer(self, session_id: str) -> None:
        if session_id in self.peers:
            peer = self.peers.pop(session_id)
            if peer.video_track:
                peer.video_track.stop()
            if peer.pc:
                with contextlib.suppress(Exception):
                    await peer.pc.close()
            logger.info(
                "webrtc_peer_closed",
                session_id=session_id,
                frames_pushed=peer.frames_pushed,
                audio_bytes=peer.audio_bytes_pushed,
            )

    def get_stats(self, session_id: str) -> dict[str, Any]:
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
    def _fix_sdp_answer(answer_sdp: str) -> str:
        """Fix aiortc SDP answer for Chrome compatibility.

        Strategy: pass through aiortc's SDP as-is, only removing/fixing lines that
        Chrome's setRemoteDescription rejects:
        - a=setup:active -> a=setup:passive (aiortc generates active; Chrome expects passive as DTLS client)
        - a=candidate (Chrome rejects aiortc's candidate format)
        - a=end-of-candidates
        - a=ice-options:trickle
        - Codec lines for non-VP8/non-opus payload types (red, flexfec, etc.)"""
        import re

        # Chrome expects a=setup:passive (browser = DTLS client)
        answer_sdp = answer_sdp.replace("a=setup:active", "a=setup:passive")

        lines = answer_sdp.split("\r\n")

        # First pass: find which PTs are VP8 or opus by scanning rtpmap lines
        vp8_pts = set()
        opus_pts = set()
        for line in lines:
            if line.startswith("a=rtpmap:"):
                m = re.match(r'a=rtpmap:(\d+)\s+(\S+)', line)
                if m:
                    pt = int(m.group(1))
                    enc = m.group(2).lower()
                    if "vp8" in enc:
                        vp8_pts.add(pt)
                    elif "opus" in enc:
                        opus_pts.add(pt)

        # Also keep RTX for VP8 (identified by fmtp:XX apt=VP8_PT)
        rtx_for_vp8 = set()
        for line in lines:
            if line.startswith("a=fmtp:") and "apt=" in line:
                m = re.match(r'a=fmtp:(\d+)\s+apt=(\d+)', line)
                if m:
                    rtx_pt = int(m.group(1))
                    apt_pt = int(m.group(2))
                    if apt_pt in vp8_pts:
                        rtx_for_vp8.add(rtx_pt)

        allowed_pts = vp8_pts | opus_pts | rtx_for_vp8

        # Second pass: filter lines
        result = []
        for line in lines:
            if not line:
                continue
            # Skip candidates and ice-options Chrome rejects
            if line.startswith("a=candidate"):
                continue
            if line.startswith("a=end-of-candidates"):
                continue
            if line.startswith("a=ice-options:"):
                continue
            # Skip codec lines for disallowed PTs
            m = re.match(r'a=(rtpmap|rtcp-fb|fmtp):(\d+)', line)
            if m:
                pt = int(m.group(2))
                if pt not in allowed_pts:
                    continue
            # Skip m= line PTs that we removed
            if line.startswith("m=video"):
                parts = line.split()
                base = parts[:3]
                pts = [p for p in parts[3:] if p.isdigit() and int(p) in allowed_pts]
                line = " ".join(base + pts)
            result.append(line)

        return "\r\n".join(result) + "\r\n"

    @staticmethod
    def _fix_offer_for_aiortc(offer_sdp: str) -> str:
        """Change a=setup:actpass to a=setup:active in Chrome's offer.

        This makes aiortc generate a=setup:passive natively in its answer,
        matching Chrome's expectation (browser = DTLS client)."""
        return offer_sdp.replace("a=setup:actpass", "a=setup:active")

    @staticmethod
    def _generate_answer_sdp(offer_sdp: str) -> str:
        """Fallback SDP when aiortc can't parse the offer (e.g. SCTP-only).
        Still a valid VP8 video answer with dummy ICE credentials."""
        return (
            "v=0\r\n"
            "o=- 0 0 IN IP4 0.0.0.0\r\n"
            "s=-\r\n"
            "t=0 0\r\n"
            "a=group:BUNDLE 0\r\n"
            "a=msid-semantic:WMS *\r\n"
            "m=video 9 UDP/TLS/RTP/SAVPF 96\r\n"
            "c=IN IP4 0.0.0.0\r\n"
            "a=rtcp:9 IN IP4 0.0.0.0\r\n"
            "a=sendonly\r\n"
            "a=mid:0\r\n"
            "a=rtcp-mux\r\n"
            "a=rtpmap:96 VP8/90000\r\n"
            "a=rtcp-fb:96 nack\r\n"
            "a=rtcp-fb:96 nack pli\r\n"
            "a=rtcp-fb:96 goog-remb\r\n"
            "a=ice-ufrag:fake\r\n"
            "a=ice-pwd:fakepassword123456789\r\n"
            "a=fingerprint:sha-256 00:00:00:00:00:00:00:00:00:00:00:00:00:00:00:00:00:00:00:00:00:00:00:00:00:00:00:00:00:00:00:00\r\n"
            "a=setup:passive\r\n"
        )

    async def _cleanup_loop(self) -> None:
        while self._initialized:
            try:
                await asyncio.sleep(60)
                now = time.time()
                idle_threshold = settings.WEBRTC_SESSION_TIMEOUT
                to_remove = [
                    sid for sid, p in self.peers.items()
                    if (now - p.last_activity) > idle_threshold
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
        self._initialized = False
        if self._cleanup_task:
            self._cleanup_task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._cleanup_task
        for sid in list(self.peers.keys()):
            await self.close_peer(sid)
        logger.info("webrtc_shutdown")


def _wrap_push_track(push_track: PushVideoStreamTrack):
    """
    Create an aiortc VideoStreamTrack that wraps our PushVideoStreamTrack.

    aiortc.addTrack() requires isinstance(track, MediaStreamTrack).
    This function creates a proper aiortc.VideoStreamTrack subclass
    that delegates recv() to the push track's frame queue.
    """
    aiortc = _get_aiortc()
    av = _get_av()
    from aiortc.mediastreams import MediaStreamError

    video_clock_rate = 90000
    video_ptime = 1 / push_track._fps

    class WrappedVideoTrack(aiortc.VideoStreamTrack):
        """aiortc-compatible track that yields frames from PushVideoStreamTrack's queue."""

        def __init__(self):
            super().__init__()
            self._push_track = push_track
            self._ts_started = False
            self._ts_start_time = 0.0
            self._ts_current = 0

        async def next_timestamp(self):
            if self.readyState != "live":
                raise MediaStreamError

            if self._ts_started:
                self._ts_current += int(video_ptime * video_clock_rate)
                wait = self._ts_start_time + (self._ts_current / video_clock_rate) - time.time()
                if wait > 0:
                    await asyncio.sleep(wait)
            else:
                self._ts_start_time = time.time()
                self._ts_current = 0
                self._ts_started = True

            return self._ts_current, fractions.Fraction(1, video_clock_rate)

        async def recv(self):
            pts, time_base = await self.next_timestamp()

            while not self._push_track._ended:
                try:
                    jpeg_bytes = await self._push_track._frame_queue.get(timeout=5.0)
                except asyncio.TimeoutError:
                    # Send black frame to keep connection alive
                    frame = av.VideoFrame(width=256, height=256, format="rgb24")
                    frame.planes[0].update(b"\x00" * (256 * 256 * 3))
                    frame.pts = pts
                    frame.time_base = time_base
                    return frame

                if jpeg_bytes is None:
                    raise MediaStreamError

                try:
                    from io import BytesIO

                    import numpy as np
                    from PIL import Image

                    img = Image.open(BytesIO(jpeg_bytes))
                    img_rgb = np.array(img)
                    frame = av.VideoFrame.from_ndarray(img_rgb, format="rgb24")
                    frame.pts = pts
                    frame.time_base = time_base
                    return frame

                except Exception as e:
                    logger.warning("frame_decode_failed", error=str(e))
                    continue

            raise MediaStreamError

    return WrappedVideoTrack()


webrtc_streamer = WebRTCStreamer()
