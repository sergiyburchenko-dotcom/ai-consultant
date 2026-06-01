"""API v1 endpoints module."""
from fastapi import APIRouter

from api.endpoints import animate, avatars, webrtc, health

api_router = APIRouter()
api_router.include_router(health.router, prefix="/health", tags=["health"])
api_router.include_router(animate.router, prefix="/animate", tags=["animate"])
api_router.include_router(avatars.router, prefix="/avatars", tags=["avatars"])
api_router.include_router(webrtc.router, prefix="/webrtc", tags=["webrtc"])
