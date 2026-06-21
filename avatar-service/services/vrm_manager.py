"""VRM avatar manager: upload, list, serve VRM 3D models."""
import json
import os
import time
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

from core.config import settings
from core.exceptions import AvatarNotFoundError, ValidationError
from core.logging import get_logger

logger = get_logger(__name__)

VRM_MAGIC = b"glTF"  # VRM files are glTF with VRM extension
VRM_MAX_SIZE = 100 * 1024 * 1024  # 100MB
VRM_METADATA_FILE = "vrm_metadata.json"
SUPPORTED_EXTENSIONS = (".vrm", ".glb")


class VRMManager:
    """Manage VRM 3D avatar models."""

    def __init__(self):
        self.assets_dir = Path(settings.AVATAR_ASSETS_DIR)
        self.vrm_dir = self.assets_dir / "vrm"
        self.vrm_dir.mkdir(parents=True, exist_ok=True)
        self._metadata = self._load_metadata()

    def _metadata_path(self) -> Path:
        return self.vrm_dir / VRM_METADATA_FILE

    def _load_metadata(self) -> Dict[str, Dict[str, Any]]:
        path = self._metadata_path()
        if path.exists():
            try:
                return json.loads(path.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                logger.warning("vrm_metadata_corrupt", path=str(path))
        return {}

    def _save_metadata(self) -> None:
        path = self._metadata_path()
        path.write_text(json.dumps(self._metadata, indent=2, ensure_ascii=False), encoding="utf-8")

    @staticmethod
    def _validate_vrm(data: bytes) -> None:
        if len(data) < 12:
            raise ValidationError("File too small to be a valid VRM")
        if data[:4] != VRM_MAGIC:
            raise ValidationError("Not a valid VRM file (missing glTF magic bytes)")
        if len(data) > VRM_MAX_SIZE:
            raise ValidationError(f"VRM file too large (max {VRM_MAX_SIZE // 1024 // 1024}MB)")

    @staticmethod
    def _generate_id(name: str) -> str:
        avatar_id = name.lower().replace(" ", "_").replace("-", "_")
        avatar_id = "".join(c for c in avatar_id if c.isalnum() or c == "_")
        return avatar_id

    def _find_all_models(self) -> List[Path]:
        """Find all supported 3D model files (.vrm and .glb)."""
        models = []
        for file_path in self.vrm_dir.iterdir():
            if file_path.suffix.lower() in SUPPORTED_EXTENSIONS and file_path.name != VRM_METADATA_FILE:
                models.append(file_path)
        return models

    def list_vrms(self) -> List[Dict[str, Any]]:
        """List all VRM/3D avatars."""
        vrms = []
        for file_path in self._find_all_models():
            vrm_id = file_path.stem
            meta = self._metadata.get(vrm_id, {})
            vrms.append({
                "id": vrm_id,
                "name": meta.get("name", vrm_id.replace("_", " ").title()),
                "description": meta.get("description", ""),
                "filename": file_path.name,
                "size_bytes": file_path.stat().st_size,
                "created_at": meta.get("created_at", ""),
                "preview_url": f"{settings.STATIC_URL_PREFIX}/vrm/{file_path.name}",
            })
        vrms.sort(key=lambda x: x.get("created_at", ""), reverse=True)
        return vrms

    def get_vrm_info(self, vrm_id: str) -> Dict[str, Any]:
        """Get VRM metadata."""
        file_path = None
        for ext in SUPPORTED_EXTENSIONS:
            candidate = self.vrm_dir / f"{vrm_id}{ext}"
            if candidate.exists():
                file_path = candidate
                break
        if file_path is None:
            raise AvatarNotFoundError(f"VRM avatar '{vrm_id}' not found")
        meta = self._metadata.get(vrm_id, {})
        return {
            "id": vrm_id,
            "name": meta.get("name", vrm_id.replace("_", " ").title()),
            "description": meta.get("description", ""),
            "filename": file_path.name,
            "size_bytes": file_path.stat().st_size,
            "created_at": meta.get("created_at", ""),
            "preview_url": f"{settings.STATIC_URL_PREFIX}/vrm/{file_path.name}",
        }

    def get_vrm_path(self, vrm_id: str) -> Path:
        """Get path to VRM file."""
        file_path = None
        for ext in SUPPORTED_EXTENSIONS:
            candidate = self.vrm_dir / f"{vrm_id}{ext}"
            if candidate.exists():
                file_path = candidate
                break
        if file_path is None:
            raise AvatarNotFoundError(f"VRM avatar '{vrm_id}' not found")
        return file_path

    def upload_vrm(
        self,
        name: str,
        vrm_data: bytes,
        description: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Upload a new VRM avatar."""
        if not name or not name.strip():
            raise ValidationError("VRM avatar name is required")

        self._validate_vrm(vrm_data)

        vrm_id = self._generate_id(name)
        if not vrm_id:
            raise ValidationError("Invalid avatar name")

        filename = f"{vrm_id}.vrm"
        filepath = self.vrm_dir / filename
        filepath.write_bytes(vrm_data)

        created_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        self._metadata[vrm_id] = {
            "name": name,
            "description": description or "",
            "created_at": created_at,
        }
        self._save_metadata()

        logger.info("vrm_uploaded", vrm_id=vrm_id, size=len(vrm_data))

        return {
            "id": vrm_id,
            "name": name,
            "description": description or "",
            "filename": filename,
            "size_bytes": len(vrm_data),
            "created_at": created_at,
            "preview_url": f"{settings.STATIC_URL_PREFIX}/vrm/{filename}",
        }

    def delete_vrm(self, vrm_id: str) -> bool:
        """Delete a VRM avatar."""
        file_path = None
        for ext in SUPPORTED_EXTENSIONS:
            candidate = self.vrm_dir / f"{vrm_id}{ext}"
            if candidate.exists():
                file_path = candidate
                break
        if file_path is None:
            raise AvatarNotFoundError(f"VRM avatar '{vrm_id}' not found")
        file_path.unlink()
        self._metadata.pop(vrm_id, None)
        self._save_metadata()
        logger.info("vrm_deleted", vrm_id=vrm_id)
        return True


# Global instance
vrm_manager = VRMManager()
