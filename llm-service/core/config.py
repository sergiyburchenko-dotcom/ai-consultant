"""Application configuration for LLM Service."""
from functools import lru_cache
from typing import List, Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """LLM Service settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    # ===========================
    # General
    # ===========================
    PROJECT_NAME: str = "LLM Service"
    VERSION: str = "1.0.0"
    ENVIRONMENT: str = "production"
    DEBUG: bool = False
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"
    LOG_PATH: str = "./logs"

    # ===========================
    # Server
    # ===========================
    HOST: str = "0.0.0.0"
    PORT: int = 8004
    WORKERS: int = 1
    CORS_ORIGINS: List[str] = ["*"]

    # ===========================
    # Ollama
    # ===========================
    OLLAMA_HOST: str = "http://localhost:11434"
    OLLAMA_KEEP_ALIVE: str = "24h"
    OLLAMA_NUM_PARALLEL: int = 4
    OLLAMA_MAX_LOADED_MODELS: int = 2
    OLLAMA_TIMEOUT: int = 300  # seconds

    # ===========================
    # Default Models
    # ===========================
    DEFAULT_MODEL: str = "llama3.1:8b-instruct-q5_K_M"
    FALLBACK_MODEL: str = "mistral:7b-instruct-q5_K_M"
    CUSTOM_MODEL_NAME: str = "consultant-uk"
    EMBEDDING_MODEL: str = "bge-m3"  # або nomic-embed-text
    UKRAINIAN_MODEL: str = "llama3.1:8b-instruct-q5_K_M"

    # ===========================
    # Generation Defaults
    # ===========================
    LLM_CONTEXT_LENGTH: int = 8192
    LLM_TEMPERATURE: float = 0.7
    LLM_TOP_P: float = 0.9
    LLM_TOP_K: int = 40
    LLM_REPEAT_PENALTY: float = 1.1
    LLM_MAX_TOKENS: int = 2048
    LLM_GPU_LAYERS: int = 33  # 0 = CPU only
    LLM_SEED: int = -1  # -1 = random

    # ===========================
    # Custom Model Config
    # ===========================
    SYSTEM_PROMPT: str = """Ти - AI консультант університету. Твоя роль допомагати абітурієнтам та їхнім батькам з питаннями вступу, спеціальностей, факультетів, кар'єрних перспектив та документів. Відповідай ввічливо, професійно, українською мовою (якщо не попросили іншу мову). Якщо не знаєш відповіді - чесно скажи про це та запропонуй звернутися до оператора."""

    # ===========================
    # Auto Model Setup
    # ===========================
    AUTO_PULL_MODEL: bool = True
    AUTO_CREATE_CUSTOM: bool = True
    PULL_FALLBACK: bool = False
    PRELOAD_MODEL: bool = True

    # ===========================
    # Limits
    # ===========================
    MAX_PROMPT_LENGTH: int = 32000
    MAX_MESSAGES: int = 50
    REQUEST_TIMEOUT: int = 300

    # ===========================
    # Streaming
    # ===========================
    STREAM_CHUNK_SIZE: int = 1  # tokens per chunk
    STREAM_KEEP_ALIVE: str = "5m"

    # ===========================
    # Embeddings
    # ===========================
    EMBEDDING_DIMENSION: int = 1024  # bge-m3 = 1024
    EMBEDDING_BATCH_SIZE: int = 32

    # ===========================
    # Monitoring
    # ===========================
    ENABLE_METRICS: bool = True


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


settings = get_settings()
