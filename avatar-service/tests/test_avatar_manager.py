"""Test avatar manager."""
import numpy as np
import pytest

from core.exceptions import AvatarNotFoundError, ValidationError


def test_list_avatars_empty(tmp_path, monkeypatch):
    from services.avatar_manager import AvatarManager
    from services import avatar_manager as am_module

    m = AvatarManager()
    m.assets_dir = tmp_path
    monkeypatch.setattr(am_module, "avatar_manager", m)

    avatars = m.list_avatars()
    assert avatars == []


def test_upload_avatar(tmp_path, monkeypatch):
    from services.avatar_manager import AvatarManager
    from services import avatar_manager as am_module

    m = AvatarManager()
    m.assets_dir = tmp_path
    monkeypatch.setattr(am_module, "avatar_manager", m)

    # Tiny PNG (1x1 transparent)
    png_data = bytes.fromhex(
        "89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c489"
        "0000000d49444154789c63f8cf00000003000100"
        "b27a3e990000000049454e44ae426082"
    )

    result = m.upload_avatar(name="Test Avatar", image_data=png_data)
    assert result["id"] == "test_avatar"
    assert result["name"] == "Test Avatar"
    assert (tmp_path / "test_avatar.png").exists()


def test_upload_avatar_invalid_format(tmp_path, monkeypatch):
    from services.avatar_manager import AvatarManager
    from services import avatar_manager as am_module

    m = AvatarManager()
    m.assets_dir = tmp_path
    monkeypatch.setattr(am_module, "avatar_manager", m)

    with pytest.raises(ValidationError):
        m.upload_avatar(name="Bad", image_data=b"not an image")


def test_get_avatar_path_not_found(tmp_path, monkeypatch):
    from services.avatar_manager import AvatarManager
    from services import avatar_manager as am_module

    m = AvatarManager()
    m.assets_dir = tmp_path
    monkeypatch.setattr(am_module, "avatar_manager", m)

    with pytest.raises(AvatarNotFoundError):
        m.get_avatar_path("nonexistent")


def test_delete_avatar_default_forbidden(monkeypatch, tmp_path):
    from core.config import settings
    from services.avatar_manager import AvatarManager
    from services import avatar_manager as am_module

    m = AvatarManager()
    m.assets_dir = tmp_path
    monkeypatch.setattr(am_module, "avatar_manager", m)

    with pytest.raises(ValidationError):
        m.delete_avatar(settings.DEFAULT_AVATAR)


def test_clear_cache(monkeypatch, tmp_path):
    from services.avatar_manager import AvatarManager
    from services import avatar_manager as am_module

    m = AvatarManager()
    m.assets_dir = tmp_path
    monkeypatch.setattr(am_module, "avatar_manager", m)

    m._cache["foo"] = np.zeros((10, 10, 3))
    assert len(m._cache) == 1
    m.clear_cache()
    assert len(m._cache) == 0
