"""Avatar manager: load, list, upload avatars."""
import os
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np

from core.config import settings
from core.exceptions import AvatarNotFoundError, ValidationError
from core.logging import get_logger

logger = get_logger(__name__)


class AvatarManager:
    """Manage avatar assets (source images for animation)."""

    # Default avatar metadata
    DEFAULT_AVATARS = {
        "consultant_avatar": {
            "name": "AI Консультант",
            "description": "Професійний AI-консультант університету",
            "gender": "neutral",
            "age_range": "30-40",
            "style": "professional",
        },
        "consultant_female": {
            "name": "Оксана (жінка)",
            "description": "Жіночий образ консультанта",
            "gender": "female",
            "age_range": "25-35",
            "style": "friendly",
        },
        "consultant_male": {
            "name": "Богдан (чоловік)",
            "description": "Чіоловічий образ консультанта",
            "gender": "male",
            "age_range": "30-40",
            "style": "professional",
        },
    }

    def __init__(self):
        self.assets_dir = Path(settings.AVATAR_ASSETS_DIR)
        self.assets_dir.mkdir(parents=True, exist_ok=True)
        self._cache: Dict[str, np.ndarray] = {}

    def list_avatars(self) -> List[Dict[str, Any]]:
        """List all available avatars."""
        avatars = []

        for file_path in self.assets_dir.iterdir():
            if file_path.suffix.lower().lstrip(".") in settings.AVATAR_FORMATS:
                avatar_id = file_path.stem
                metadata = self.DEFAULT_AVATARS.get(avatar_id, {})

                avatars.append({
                    "id": avatar_id,
                    "name": metadata.get("name", avatar_id.replace("_", " ").title()),
                    "description": metadata.get("description", ""),
                    "image_url": f"{settings.STATIC_URL_PREFIX}/{file_path.name}",
                    "thumbnail_url": f"{settings.STATIC_URL_PREFIX}/{file_path.name}",
                    "gender": metadata.get("gender"),
                    "age_range": metadata.get("age_range"),
                    "style": metadata.get("style"),
                    "is_default": avatar_id == settings.DEFAULT_AVATAR,
                    "metadata": {},
                })

        # Sort: default first
        avatars.sort(key=lambda x: (not x["is_default"], x["id"]))

        return avatars

    def get_avatar_path(self, avatar_id: Optional[str] = None) -> Path:
        """Get path to avatar image."""
        avatar_id = avatar_id or settings.DEFAULT_AVATAR

        # Try common extensions
        for ext in settings.AVATAR_FORMATS:
            path = self.assets_dir / f"{avatar_id}.{ext}"
            if path.exists():
                return path

        # Try with subdirectory (e.g., consultant_avatar/image.jpg)
        for ext in settings.AVATAR_FORMATS:
            path = self.assets_dir / avatar_id / f"image.{ext}"
            if path.exists():
                return path

        raise AvatarNotFoundError(f"Avatar {avatar_id} not found")

    def get_avatar_info(self, avatar_id: Optional[str] = None) -> Dict[str, Any]:
        """Get avatar metadata."""
        avatar_id = avatar_id or settings.DEFAULT_AVATAR
        avatars = self.list_avatars()

        for a in avatars:
            if a["id"] == avatar_id:
                return a

        raise AvatarNotFoundError(f"Avatar {avatar_id} not found")

    def load_avatar_image(self, avatar_id: Optional[str] = None) -> np.ndarray:
        """Load avatar image as numpy array."""
        avatar_id = avatar_id or settings.DEFAULT_AVATAR

        # Check cache
        if avatar_id in self._cache:
            return self._cache[avatar_id]

        path = self.get_avatar_path(avatar_id)

        try:
            import cv2
            img = cv2.imread(str(path))
            img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        except ImportError:
            from PIL import Image
            img = np.array(Image.open(path).convert("RGB"))

        # Cache
        self._cache[avatar_id] = img
        return img

    def upload_avatar(
        self,
        name: str,
        image_data: bytes,
        description: Optional[str] = None,
        gender: Optional[str] = None,
        age_range: Optional[str] = None,
        style: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Upload new avatar image."""
        if not name or not name.strip():
            raise ValidationError("Avatar name is required")

        # Generate ID
        avatar_id = name.lower().replace(" ", "_").replace("-", "_")
        avatar_id = "".join(c for c in avatar_id if c.isalnum() or c == "_")

        # Determine format
        if image_data[:4] == b"\x89PNG":
            ext = "png"
        elif image_data[:2] == b"\xff\xd8":
            ext = "jpg"
        elif image_data[:4] == b"RIFF" and image_data[8:12] == b"WEBP":
            ext = "webp"
        else:
            raise ValidationError("Unsupported image format (use PNG, JPG, or WebP)")

        # Save
        filename = f"{avatar_id}.{ext}"
        filepath = self.assets_dir / filename
        filepath.write_bytes(image_data)

        logger.info("avatar_uploaded", avatar_id=avatar_id, size=len(image_data))

        return {
            "id": avatar_id,
            "name": name,
            "description": description or "",
            "image_url": f"{settings.STATIC_URL_PREFIX}/{filename}",
            "gender": gender,
            "age_range": age_range,
            "style": style,
            "is_default": False,
            "metadata": {},
        }

    def delete_avatar(self, avatar_id: str) -> bool:
        """Delete avatar."""
        if avatar_id == settings.DEFAULT_AVATAR:
            raise ValidationError("Cannot delete default avatar")

        try:
            path = self.get_avatar_path(avatar_id)
            path.unlink()
            self._cache.pop(avatar_id, None)
            return True
        except AvatarNotFoundError:
            return False

    def clear_cache(self) -> None:
        """Clear image cache."""
        self._cache.clear()

    def get_total_count(self) -> int:
        """Get total avatar count."""
        return len(list(self.assets_dir.iterdir()))


# Global instance
avatar_manager = AvatarManager()
