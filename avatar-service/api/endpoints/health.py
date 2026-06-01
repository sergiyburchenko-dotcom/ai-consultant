"""Health check endpoints."""
import time

import psutil
from fastapi import APIRouter, Request

from core.config import settings
from core.logging import get_logger

router = APIRouter()
logger = get_logger(__name__)

START_TIME = time.time()


@router.get("/")
async def health_check(request: Request):
    """Basic liveness/readiness probe."""
    return {
        "status": "ok",
        "service": "avatar-service",
        "version": settings.SERVICE_VERSION,
        "uptime_seconds": round(time.time() - START_TIME, 2),
    }


@router.get("/ready")
async def readiness(request: Request):
    """Readiness check: is the model loaded?"""
    from services.liveportrait_wrapper import liveportrait

    return {
        "status": "ready" if liveportrait.is_loaded() else "loading",
        "model_loaded": liveportrait.is_loaded(),
        "model_type": liveportrait.model_type,
        "device": liveportrait.device,
    }


@router.get("/metrics")
async def metrics(request: Request):
    """System metrics."""
    process = psutil.Process()
    mem = process.memory_info()

    gpu_info = None
    try:
        import torch
        if torch.cuda.is_available():
            gpu_info = {
                "name": torch.cuda.get_device_name(0),
                "memory_allocated_mb": round(torch.cuda.memory_allocated(0) / 1024**2, 1),
                "memory_reserved_mb": round(torch.cuda.memory_reserved(0) / 1024**2, 1),
                "memory_total_mb": round(
                    torch.cuda.get_device_properties(0).total_memory / 1024**2, 1
                ),
            }
    except ImportError:
        pass

    return {
        "cpu_percent": psutil.cpu_percent(interval=0.1),
        "memory_rss_mb": round(mem.rss / 1024**2, 1),
        "memory_vms_mb": round(mem.vms / 1024**2, 1),
        "threads": process.num_threads(),
        "uptime_seconds": round(time.time() - START_TIME, 2),
        "gpu": gpu_info,
    }
