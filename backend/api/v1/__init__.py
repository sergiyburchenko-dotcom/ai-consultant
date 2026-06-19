"""API v1 router aggregator."""
from fastapi import APIRouter

from api.v1.endpoints import auth, chat, health, rag, tickets, university

api_router = APIRouter()

# Health endpoints (no auth)
api_router.include_router(health.router)

# Auth
api_router.include_router(auth.router, prefix="/auth")

# Chat (WebSocket + REST)
api_router.include_router(chat.router, prefix="/chat")

# RAG (knowledge base search)
api_router.include_router(rag.router, prefix="")

# University data
api_router.include_router(university.router, prefix="/universities")

# Tickets
api_router.include_router(tickets.router, prefix="/tickets")
