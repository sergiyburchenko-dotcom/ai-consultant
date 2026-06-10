"""STT Service configuration."""
from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """STT Service settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    # General
    PROJECT_NAME: str = "STT Service"
    VERSION: str = "1.0.0"
    ENVIRONMENT: str = "production"
    DEBUG: bool = False
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"
    LOG_PATH: str = "./logs"

    # Server
    HOST: str = "0.0.0.0"
    PORT: int = 8002
    WORKERS: int = 1
    CORS_ORIGINS: List[str] = ["*"]

    # Whisper model
    WHISPER_MODEL: str = "large-v3"
    WHISPER_DEVICE: str = "cuda"  # cuda | cpu
    WHISPER_COMPUTE_TYPE: str = "float16"  # int8, int8_float16, float16, float32
    WHISPER_CPU_THREADS: int = 0  # 0 = auto
    WHISPER_NUM_WORKERS: int = 1
    WHISPER_BEAM_SIZE: int = 5
    WHISPER_BEST_OF: int = 5
    WHISPER_PATIENCE: float = 1.0
    WHISPER_LENGTH_PENALTY: float = 1.0
    WHISPER_TEMPERATURE: float = 0.0  # 0 = greedy
    WHISPER_INITIAL_PROMPT: str = ""

    # Language
    DEFAULT_LANGUAGE: str = "uk"
    AUTO_DETECT_LANGUAGE: bool = True

    # VAD (Voice Activity Detection)
    USE_VAD: bool = True
    VAD_FILTER: bool = True
    VAD_MIN_SILENCE_DURATION_MS: int = 500
    VAD_SPEECH_PAD_MS: int = 300
    VAD_THRESHOLD: float = 0.5

    # Audio
    TARGET_SAMPLE_RATE: int = 16000
    MAX_AUDIO_DURATION_SECONDS: int = 600  # 10 minutes
    MAX_FILE_SIZE_MB: int = 100

    # Models cache
    MODELS_CACHE_DIR: str = "/app/.cache/huggingface"
    HF_HOME: str = "/app/.cache/huggingface"
    HF_HUB_CACHE: str = "/app/.cache/huggingface/hub"

    # Limits
    MAX_CONCURRENT_TRANSCRIPTIONS: int = 4
    REQUEST_TIMEOUT: int = 300

    # Auto-download
    AUTO_DOWNLOAD_MODEL: bool = True

    # WebSocket
    WS_MAX_AUDIO_SIZE_MB: int = 50
    WS_CHUNK_DURATION_MS: int = 1000  # 1 second chunks
    WS_ENABLE_PARTIAL_RESULTS: bool = True

    # Output formats
    SUPPORTED_OUTPUT_FORMATS: List[str] = ["json", "text", "srt", "vtt", "tsv"]


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings."""
    return Settings()


settings = get_settings()
