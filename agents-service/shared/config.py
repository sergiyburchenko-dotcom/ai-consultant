"""Shared configuration loaded from env."""
from functools import lru_cache
from typing import List, Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Global settings for agents-service."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Service
    SERVICE_NAME: str = "agents-service"
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"

    # LLM
    LLM_BASE_URL: str = "http://llm-service:8004"
    LLM_MODEL: str = "consultant-uk"
    LLM_TEMPERATURE: float = 0.7
    LLM_MAX_TOKENS: int = 2048
    LLM_TIMEOUT: int = 60

    # Embeddings (uses llm-service OpenAI-compatible /v1/embeddings endpoint)
    EMBEDDING_BASE_URL: str = "http://llm-service:8004"
    EMBEDDING_MODEL: str = "bge-m3"
    EMBEDDING_DIM: int = 1024

    # Vector DB (ChromaDB)
    CHROMA_HOST: str = "chromadb"
    CHROMA_PORT: int = 8000
    CHROMA_PERSIST_DIR: str = "/app/chroma_data"

    # Agent-to-agent discovery
    ORCHESTRATOR_URL: str = "http://orchestrator:8000"
    FAQ_AGENT_URL: str = "http://faq-agent:8101"
    ADMISSION_AGENT_URL: str = "http://admission-agent:8102"
    FACULTY_AGENT_URL: str = "http://faculty-agent:8103"
    CAREER_AGENT_URL: str = "http://career-agent:8104"
    DOCUMENTS_AGENT_URL: str = "http://documents-agent:8105"

    AGENT_DISCOVERY_TIMEOUT: int = 5
    AGENT_TIMEOUT: int = 30

    # Memory / sessions
    SESSION_STORE_URL: str = "redis://redis:6379/2"
    SESSION_TTL_SEC: int = 3600
    MAX_HISTORY_MESSAGES: int = 20

    # RAG
    RAG_TOP_K: int = 5
    RAG_SCORE_THRESHOLD: float = 0.5
    RAG_CHUNK_SIZE: int = 512
    RAG_CHUNK_OVERLAP: int = 50

    # Inter-service
    BACKEND_URL: str = "http://backend:8000"
    AVATAR_SERVICE_URL: str = "http://avatar-service:8001"
    TTS_SERVICE_URL: str = "http://tts-service:8003"
    STT_SERVICE_URL: str = "http://stt-service:8002"
    INTERNAL_SERVICE_TOKEN: str = Field(default="", description="Shared secret for inter-service auth (required in production)")

    # Tools
    TOOL_MAX_ITERATIONS: int = 5
    ENABLE_TICKET_CREATION: bool = True
    ENABLE_HUMAN_HANDOFF: bool = True

    # Streaming
    STREAM_CHUNK_SIZE: int = 50
    STREAM_DELAY_MS: int = 20


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
