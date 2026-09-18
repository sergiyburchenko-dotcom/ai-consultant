"""Service clients for external services."""

from services.avatar_client import AvatarClient, avatar_client
from services.base_client import BaseHTTPClient
from services.llm_client import LLMClient, llm_client
from services.orchestrator_client import OrchestratorClient, orchestrator_client
from services.stt_client import STTClient, stt_client
from services.tts_client import TTSClient, tts_client

__all__ = [
    "BaseHTTPClient",
    "LLMClient",
    "llm_client",
    "STTClient",
    "stt_client",
    "TTSClient",
    "tts_client",
    "AvatarClient",
    "avatar_client",
    "OrchestratorClient",
    "orchestrator_client",
]
