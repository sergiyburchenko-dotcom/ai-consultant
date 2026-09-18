"""API v1 router aggregator."""

from fastapi import APIRouter

from api.v1.endpoints import analytics, auth, chat, health, rag, tickets, university

api_router = APIRouter()

# Health endpoints (no auth)
api_router.include_router(health.router)

# Auth
api_router.include_router(auth.router)

# Chat (WebSocket + REST)
api_router.include_router(chat.router)

# RAG (knowledge base search)
api_router.include_router(rag.router)

# University data
api_router.include_router(university.router)

# Tickets
api_router.include_router(tickets.router)

# Analytics (event ingest + KPI stats)
api_router.include_router(analytics.router)
