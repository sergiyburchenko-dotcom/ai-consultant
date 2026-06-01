"""TTS Service configuration."""
from functools import lru_cache
from typing import Dict, List, Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """TTS Service settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    # General
    PROJECT_NAME: str = "TTS Service"
    VERSION: str = "1.0.0"
    ENVIRONMENT: str = "production"
    DEBUG: bool = False
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"
    LOG_PATH: str = "./logs"

    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8003
    WORKERS: int = 1
    CORS_ORIGINS: List[str] = ["*"]

    # Silero TTS
    TTS_MODEL_VERSION: str = "v4_uk"  # v3_uk, v4_uk
    TTS_DEVICE: str = "cpu"  # Silero працює на CPU
    TTS_USE_TORCH: bool = True
    TTS_NUM_THREADS: int = 0  # 0 = auto

    # Audio output
    DEFAULT_SAMPLE_RATE: int = 48000
    SUPPORTED_SAMPLE_RATES: List[int] = [8000, 16000, 24000, 48000]
    DEFAULT_SPEAKER: str = "uk_ua_001"  # Ukrainian voice
    DEFAULT_SPEED: float = 1.0
    MIN_SPEED: float = 0.5
    MAX_SPEED: float = 2.0
    AUDIO_FORMAT: str = "wav"  # wav, mp3, opus, pcm

    # Limits
    MAX_TEXT_LENGTH: int = 5000
    MAX_CONCURRENT_REQUESTS: int = 4
    REQUEST_TIMEOUT: int = 60

    # Cache
    CACHE_ENABLED: bool = True
    CACHE_DIR: str = "/tmp/tts-cache"
    CACHE_MAX_SIZE_MB: int = 1000
    CACHE_TTL_SECONDS: int = 86400  # 24 hours

    # File storage
    SAVE_AUDIO_FILES: bool = True
    AUDIO_OUTPUT_DIR: str = "/tmp/tts-output"

    # Ukrainian speakers
    UKRAINIAN_SPEAKERS: List[str] = [
        "uk_ua_001",  # Female
        "uk_ua_002",  # Male
    ]


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings."""
    return Settings()


settings = get_settings()
