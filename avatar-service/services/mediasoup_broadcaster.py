"""
Mediasoup Broadcaster - FFmpeg-based RTP streaming to mediasoup SFU.

Sends video frames from avatar-service (LivePortrait) to mediasoup
via PlainTransport using FFmpeg VP8 RTP encoding.
"""

import asyncio
import logging
import os
import subprocess

import aiohttp
import numpy as np

logger = logging.getLogger(__name__)

MEDIASOUP_URL = os.getenv("MEDIASOUP_URL", "http://mediasoup-service:4000")
ROOM_ID = os.getenv("MEDIASOUP_ROOM", "avatar-room")


class MediasoupBroadcaster:
    """Manages FFmpeg RTP streaming to mediasoup PlainTransport."""

    def __init__(self, session_id: str, room_id: str = ROOM_ID):
        self.session_id = session_id
        self.room_id = room_id
        self.broadcaster_id = f"avatar-{session_id}"
        self.ffmpeg_process: subprocess.Popen | None = None
        self.video_transport_id: str | None = None
        self.video_producer_id: str | None = None
        self.video_port: int | None = None
        self.video_rtcp_port: int | None = None
        self.video_ip: str | None = None
        self.video_ssrc = 22222
        self.video_pt = 101
        self._session: aiohttp.ClientSession | None = None
        self._connected = False
        self._stderr_task: asyncio.Task | None = None

    async def _get_session(self) -> aiohttp.ClientSession:
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession()
        return self._session

    async def connect(self) -> dict:
        """Connect to mediasoup and set up PlainTransport + Producer."""
        try:
            session = await self._get_session()

            # 1. Create broadcaster
            await session.post(
                f"{MEDIASOUP_URL}/rooms/{self.room_id}/broadcasters",
                json={
                    "peerId": self.broadcaster_id,
                    "displayName": "Avatar-FFmpeg",
                    "device": {"name": "FFmpeg", "flag": "ffmpeg"},
                },
            )
            logger.info(f"[Mediasoup] Broadcaster created: {self.broadcaster_id}")

            # 2. Create PlainTransport for video
            async with session.post(
                f"{MEDIASOUP_URL}/rooms/{self.room_id}/broadcasters/{self.broadcaster_id}/transports",
                json={"direction": "producer"},
            ) as resp:
                transport_data = await resp.json()
                self.video_transport_id = transport_data.get("transportId") or transport_data.get("id")
                self.video_port = transport_data["port"]
                self.video_rtcp_port = transport_data.get("rtcpPort")
                self.video_ip = transport_data["ip"]

            logger.info(f"[Mediasoup] Video transport: {self.video_ip}:{self.video_port}")

            # 3. Create VideoProducer
            rtp_parameters = {
                "codecs": [
                    {
                        "mimeType": "video/VP8",
                        "payloadType": self.video_pt,
                        "clockRate": 90000,
                        "rtcpFeedback": [
                            {"type": "nack"},
                            {"type": "nack", "parameter": "pli"},
                            {"type": "ccm", "parameter": "fir"},
                        ],
                    }
                ],
                "encodings": [{"ssrc": self.video_ssrc}],
            }

            async with session.post(
                f"{MEDIASOUP_URL}/rooms/{self.room_id}/broadcasters/{self.broadcaster_id}/producers",
                json={
                    "transportId": self.video_transport_id,
                    "kind": "video",
                    "rtpParameters": rtp_parameters,
                    "appData": {"source": "avatar"},
                },
            ) as resp:
                producer_data = await resp.json()
                self.video_producer_id = producer_data["producerId"]

            logger.info(f"[Mediasoup] Video producer created: {self.video_producer_id}")

            self._connected = True
            return {
                "transport_id": self.video_transport_id,
                "producer_id": self.video_producer_id,
                "port": self.video_port,
                "rtcp_port": self.video_rtcp_port,
                "ip": self.video_ip,
            }

        except Exception as e:
            logger.error(f"[Mediasoup] Connect failed: {e}")
            raise

    def start_ffmpeg(self, width: int = 256, height: int = 256, fps: int = 25):
        """Start FFmpeg process for VP8 RTP encoding."""
        if self.ffmpeg_process is not None:
            self.stop_ffmpeg()

        transport_ip = self.video_ip or "127.0.0.1"

        rtp_url = f"rtp://{transport_ip}:{self.video_port}"
        if self.video_rtcp_port:
            rtp_url += f"?rtcpport={self.video_rtcp_port}"

        cmd = [
            "ffmpeg",
            "-y",
            "-f", "rawvideo",
            "-pix_fmt", "rgb24",
            "-s", f"{width}x{height}",
            "-r", str(fps),
            "-i", "pipe:0",
            "-c:v", "libvpx",
            "-b:v", "500k",
            "-deadline", "realtime",
            "-cpu-used", "4",
            "-an",  # No audio
            "-f", "rtp",
            "-x-vp8-quality", "realtime",
            rtp_url,
        ]

        logger.info(f"[Mediasoup] Starting FFmpeg: {' '.join(cmd)}")

        self.ffmpeg_process = subprocess.Popen(
            cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            bufsize=width * height * 3 * 10,  # Buffer ~10 frames
        )

        # Start stderr reader for logging (tracked task)
        if self._stderr_task is None or self._stderr_task.done():
            self._stderr_task = asyncio.create_task(self._read_ffmpeg_stderr())

    async def _read_ffmpeg_stderr(self):
        """Read FFmpeg stderr for logging."""
        if not self.ffmpeg_process or not self.ffmpeg_process.stderr:
            return

        loop = asyncio.get_event_loop()
        while True:
            try:
                line = await loop.run_in_executor(None, self.ffmpeg_process.stderr.readline)
                if not line:
                    break
                line = line.decode("utf-8", errors="replace").strip()
                if line:
                    logger.debug(f"[FFmpeg] {line}")
            except Exception:
                break

    def push_frame(self, frame: np.ndarray):
        """Push a single RGB frame to FFmpeg stdin.
        Auto-starts FFmpeg if not running.

        Args:
            frame: numpy array of shape (height, width, 3) with dtype uint8 (RGB)
        """
        if not self.ffmpeg_process or not self.ffmpeg_process.stdin or self.ffmpeg_process.poll() is not None:
            # Auto-start FFmpeg with correct dimensions
            h, w = frame.shape[:2]
            self.start_ffmpeg(w, h)
            logger.info(f"[Mediasoup] Auto-started FFmpeg {w}x{h}")

        try:
            if not frame.flags["C_CONTIGUOUS"]:
                frame = np.ascontiguousarray(frame)

            self.ffmpeg_process.stdin.write(frame.tobytes())
            self.ffmpeg_process.stdin.flush()
        except BrokenPipeError:
            logger.error("[Mediasoup] FFmpeg pipe broken, restarting...")
            self.stop_ffmpeg()
        except Exception as e:
            logger.error(f"[Mediasoup] Push frame error: {e}")

    async def push_frame_async(self, frame: np.ndarray):
        """Push frame asynchronously (non-blocking)."""
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, self.push_frame, frame)

    def stop_ffmpeg(self):
        """Stop FFmpeg process."""
        if self._stderr_task is not None and not self._stderr_task.done():
            self._stderr_task.cancel()
        self._stderr_task = None
        if self.ffmpeg_process:
            try:
                if self.ffmpeg_process.stdin:
                    self.ffmpeg_process.stdin.close()
                self.ffmpeg_process.terminate()
                self.ffmpeg_process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.ffmpeg_process.kill()
            except Exception as e:
                logger.error(f"[Mediasoup] FFmpeg stop error: {e}")
            finally:
                self.ffmpeg_process = None

    async def disconnect(self):
        """Disconnect from mediasoup and clean up."""
        self.stop_ffmpeg()

        if self._session and not self._session.closed:
            try:
                session = await self._get_session()
                await session.delete(
                    f"{MEDIASOUP_URL}/rooms/{self.room_id}/broadcasters/{self.broadcaster_id}"
                )
                logger.info(f"[Mediasoup] Broadcaster deleted: {self.broadcaster_id}")
            except Exception as e:
                logger.error(f"[Mediasoup] Disconnect error: {e}")
            finally:
                await self._session.close()
                self._session = None

        self._connected = False

    @property
    def is_connected(self) -> bool:
        return self._connected

    async def __aenter__(self):
        await self.connect()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.disconnect()
