"""Application configuration."""
from functools import lru_cache
from typing import List, Optional

from pydantic import Field, PostgresDsn, RedisDsn, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    # ===========================
    # General
    # ===========================
    PROJECT_NAME: str = "AI Avatar Consultant"
    VERSION: str = "1.0.0"
    API_V1_PREFIX: str = "/api/v1"
    ENVIRONMENT: str = "production"
    DEBUG: bool = False
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"
    LOG_PATH: str = "./logs"
    LOG_MAX_SIZE_MB: int = 10
    LOG_BACKUP_COUNT: int = 5
    TZ: str = "Europe/Kyiv"

    # ===========================
    # Server
    # ===========================
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    WORKERS: int = 2
    ALLOWED_HOSTS: List[str] = ["localhost", "127.0.0.1", "31.128.183.2"]
    CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost", "http://31.128.183.2"]

    # ===========================
    # Security
    # ===========================
    JWT_SECRET: str = Field(..., min_length=32)
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRATION_HOURS: int = 24
    JWT_REFRESH_EXPIRATION_DAYS: int = 7

    # ===========================
    # Database (PostgreSQL)
    # ===========================
    POSTGRES_HOST: str = "postgres"
    POSTGRES_PORT: int = 5432
    POSTGRES_DB: str = "consultant"
    POSTGRES_USER: str = "consultant"
    POSTGRES_PASSWORD: str
    DB_POOL_SIZE: int = 20
    DB_MAX_OVERFLOW: int = 10
    DB_ECHO: bool = False

    # ===========================
    # Redis
    # ===========================
    REDIS_HOST: str = "redis"
    REDIS_PORT: int = 6379
    REDIS_PASSWORD: Optional[str] = None
    REDIS_DB: int = 0
    REDIS_MAX_CONNECTIONS: int = 50
    CACHE_TTL_SECONDS: int = 3600

    # ===========================
    # ChromaDB
    # ===========================
    CHROMA_HOST: str = "chromadb"
    CHROMA_PORT: int = 8000
    CHROMA_AUTH_TOKEN: Optional[str] = None
    CHROMA_COLLECTION_NAME: str = "consultant_kb"

    # ===========================
    # LLM Service
    # ===========================
    LLM_SERVICE_URL: str = "http://llm-service:8004"
    LLM_DEFAULT_MODEL: str = "consultant-uk"
    LLM_TIMEOUT_SECONDS: int = 60
    LLM_MAX_TOKENS: int = 2048
    LLM_TEMPERATURE: float = 0.7

    # ===========================
    # STT Service
    # ===========================
    STT_SERVICE_URL: str = "http://stt-service:8002"
    STT_TIMEOUT_SECONDS: int = 30
    STT_LANGUAGE: str = "uk"

    # ===========================
    # TTS Service
    # ===========================
    TTS_SERVICE_URL: str = "http://tts-service:8003"
    TTS_TIMEOUT_SECONDS: int = 30
    TTS_DEFAULT_SPEAKER: str = "uk_ua_001"
    TTS_DEFAULT_SPEED: float = 1.0

    # ===========================
    # Avatar Service
    # ===========================
    AVATAR_SERVICE_URL: str = "http://avatar-service:8001"
    AVATAR_TIMEOUT_SECONDS: int = 30
    AVATAR_DEFAULT_IMAGE: str = "consultant_avatar.jpg"

    # ===========================
    # Orchestrator
    # ===========================
    ORCHESTRATOR_URL: str = "http://orchestrator:8000"
    ORCHESTRATOR_TIMEOUT_SECONDS: int = 60
    ORCHESTRATOR_A2A_VERSION: str = "1.0.0"

    # ===========================
    # Rate Limiting
    # ===========================
    RATE_LIMIT_PER_MINUTE: int = 60
    RATE_LIMIT_PER_HOUR: int = 500
    RATE_LIMIT_PER_DAY: int = 5000
    WEBSOCKET_MAX_CONNECTIONS: int = 100

    # ===========================
    # WebRTC
    # ===========================
    WEBRTC_STUN_SERVER: str = "stun:stun.l.google.com:19302"
    WEBRTC_TURN_SERVER: Optional[str] = None
    WEBRTC_TURN_USERNAME: Optional[str] = None
    WEBRTC_TURN_PASSWORD: Optional[str] = None

    # ===========================
    # Monitoring
    # ===========================
    ENABLE_METRICS: bool = True
    METRICS_PORT: int = 9091

    # ===========================
    # Feature Flags
    # ===========================
    ENABLE_FILE_UPLOAD: bool = True
    MAX_FILE_SIZE_MB: int = 10
    FALLBACK_TO_CPU: bool = True

    # ===========================
    # Computed
    # ===========================
    @property
    def database_url(self) -> str:
        """PostgreSQL connection URL (async)."""
        return (
            f"postgresql+asyncpg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    @property
    def database_url_sync(self) -> str:
        """PostgreSQL connection URL (sync, for Alembic)."""
        return (
            f"postgresql://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    @property
    def redis_url(self) -> str:
        """Redis connection URL."""
        auth = f":{self.REDIS_PASSWORD}@" if self.REDIS_PASSWORD else ""
        return f"redis://{auth}{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}"

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def assemble_cors_origins(cls, v):
        if isinstance(v, str):
            return [i.strip() for i in v.split(",")]
        return v

    @field_validator("ENVIRONMENT")
    @classmethod
    def validate_environment(cls, v):
        if v not in ["development", "staging", "production"]:
            raise ValueError("ENVIRONMENT must be development, staging, or production")
        return v


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


settings = get_settings()
