"""API module."""

from api.endpoints import chat, completions, embeddings, models

api_router_modules = {
    "models": models,
    "chat": chat,
    "completions": completions,
    "embeddings": embeddings,
}

__all__ = ["api_router_modules", "chat", "completions", "embeddings", "models"]
