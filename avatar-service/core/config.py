"""Avatar Service configuration."""
from functools import lru_cache
from typing import Dict, List, Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Avatar Service settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    # General
    PROJECT_NAME: str = "Avatar Service"
    VERSION: str = "1.0.0"
    SERVICE_NAME: str = "avatar-service"
    SERVICE_VERSION: str = "1.0.0"
    SERVICE_PORT: int = 8001
    PRELOAD_MODEL: bool = True
    UVICORN_WORKERS: int = 1
    MAX_CONCURRENT_REQUESTS: int = 20
    TEMP_DIR: str = "/tmp/avatar-temp"
    ENVIRONMENT: str = "production"
    DEBUG: bool = False
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"
    LOG_PATH: str = "./logs"

    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8001
    WORKERS: int = 1
    CORS_ORIGINS: List[str] = ["*"]

    # LivePortrait
    LIVEPORTRAIT_REPO: str = "https://github.com/KwaiVGI/LivePortrait.git"
    LIVEPORTRAIT_MODEL_DIR: str = "/app/models/liveportrait"
    LIVEPORTRAIT_USE_HALF_PRECISION: bool = True  # FP16
    LIVEPORTRAIT_USE_MIXED_PRECISION: bool = True

    # GPU
    DEVICE: str = "cuda"
    GPU_DEVICE_ID: int = 0
    CUDA_VISIBLE_DEVICES: str = "0"

    # Animation
    DEFAULT_FPS: int = 25
    DEFAULT_QUALITY: str = "high"  # low, medium, high, ultra
    DEFAULT_RESOLUTION: str = "512x512"  # 256x256, 512x512, 720x720
    SUPPORTED_RESOLUTIONS: List[str] = ["256x256", "512x512", "720x720", "1024x1024"]

    # Audio
    DEFAULT_SAMPLE_RATE: int = 16000
    SUPPORTED_AUDIO_FORMATS: List[str] = ["wav", "mp3", "ogg", "flac"]
    AUDIO_CHUNK_DURATION: float = 1.0  # seconds for streaming

    # Video
    VIDEO_CODEC: str = "libx264"
    VIDEO_BITRATE: str = "2M"
    VIDEO_PRESET: str = "medium"  # ultrafast, fast, medium, slow
    OUTPUT_FORMAT: str = "mp4"

    # Lip-sync
    USE_WAV2LIP: bool = False  # Додатковий lip-sync enhancement
    WAV2LIP_MODEL: str = "wav2lip_gan.pth"
    LIPSYNC_ENHANCE: bool = True

    # Avatars
    AVATAR_ASSETS_DIR: str = "./assets"
    DEFAULT_AVATAR: str = "consultant_avatar"
    AVATAR_FORMATS: List[str] = ["jpg", "jpeg", "png", "webp"]

    # Limits
    MAX_CONCURRENT_ANIMATIONS: int = 2
    MAX_AUDIO_DURATION: int = 300  # 5 minutes
    REQUEST_TIMEOUT: int = 600

    # Cache
    CACHE_ENABLED: bool = True
    CACHE_DIR: str = "/tmp/avatar-cache"
    CACHE_TTL_SECONDS: int = 3600
    CACHE_MAX_SIZE_MB: int = 5000

    # WebRTC
    ENABLE_WEBRTC: bool = True
    WEBRTC_ICE_SERVERS: List[Dict] = [
        {"urls": ["stun:stun.l.google.com:19302"]},
        {
            "urls": [
                "turn:31.128.183.2:3478?transport=tcp",
                "turn:31.128.183.2:3478?transport=udp",
            ],
            "username": "consultant",
            "credential": "consultant123",
        },
    ]
    WEBRTC_ICE_SERVERS_INTERNAL: List[Dict] = [
        {"urls": ["stun:stun.l.google.com:19302"]},
        {
            "urls": [
                "turn:coturn:3478?transport=tcp",
                "turn:coturn:3478?transport=udp",
            ],
            "username": "consultant",
            "credential": "consultant123",
        },
    ]
    WEBRTC_VIDEO_CODEC: str = "VP8"  # VP8, VP9, H264
    WEBRTC_VIDEO_BITRATE: int = 1500000  # 1.5 Mbps
    WEBRTC_AUDIO_BITRATE: int = 64000  # 64 kbps
    WEBRTC_SESSION_TIMEOUT: int = 300  # 5 minutes

    # Internal auth
    INTERNAL_SERVICE_TOKEN: str = ""

    # Streaming
    STREAMING_CHUNK_MS: int = 200  # 200ms chunks
    STREAMING_BUFFER_SIZE: int = 10  # frames

    # File storage
    SAVE_OUTPUT_FILES: bool = True
    OUTPUT_DIR: str = "/tmp/avatar-output"
    STATIC_URL_PREFIX: str = "/static/avatar"

    # Models auto-download
    AUTO_DOWNLOAD_MODELS: bool = True
    HF_HOME: str = "/root/.cache/huggingface"


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings."""
    return Settings()


settings = get_settings()
