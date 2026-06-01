"""Simple file-based cache for TTS results."""
import hashlib
import json
import os
import time
from pathlib import Path
from typing import Any, Dict, Optional

from core.config import settings
from core.logging import get_logger

logger = get_logger(__name__)


class AudioCache:
    """File-based cache for synthesized audio."""

    def __init__(self):
        self.enabled = settings.CACHE_ENABLED
        if self.enabled:
            self.cache_dir = Path(settings.CACHE_DIR)
            self.cache_dir.mkdir(parents=True, exist_ok=True)
        else:
            self.cache_dir = None

    def get(self, key: str) -> Optional[bytes]:
        """Get cached audio."""
        if not self.enabled:
            return None

        filepath = self.cache_dir / f"{key}.cache"

        if not filepath.exists():
            return None

        # Check TTL
        mtime = filepath.stat().st_mtime
        if time.time() - mtime > settings.CACHE_TTL_SECONDS:
            filepath.unlink()
            return None

        try:
            with open(filepath, "rb") as f:
                return f.read()
        except Exception as e:
            logger.warning("cache_read_failed", key=key, error=str(e))
            return None

    def set(self, key: str, data: bytes) -> bool:
        """Save audio to cache."""
        if not self.enabled:
            return False

        filepath = self.cache_dir / f"{key}.cache"

        try:
            with open(filepath, "wb") as f:
                f.write(data)
            return True
        except Exception as e:
            logger.warning("cache_write_failed", key=key, error=str(e))
            return False

    def clear(self) -> int:
        """Clear all cache. Returns number of files deleted."""
        if not self.enabled:
            return 0

        count = 0
        for f in self.cache_dir.glob("*.cache"):
            try:
                f.unlink()
                count += 1
            except Exception:
                pass
        return count

    def stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        if not self.enabled:
            return {"enabled": False}

        files = list(self.cache_dir.glob("*.cache"))
        total_size = sum(f.stat().st_size for f in files)

        return {
            "enabled": True,
            "files": len(files),
            "total_size_mb": round(total_size / (1024 * 1024), 2),
            "max_size_mb": settings.CACHE_MAX_SIZE_MB,
            "ttl_seconds": settings.CACHE_TTL_SECONDS,
        }


# Global instance
audio_cache = AudioCache()
