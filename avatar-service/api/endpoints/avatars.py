"""Avatar CRUD endpoints."""

from core.exceptions import AvatarNotFoundError, ValidationError
from core.logging import get_logger
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from schemas import (
    AvatarInfo,
    AvatarList,
    VRMAvatarInfo,
    VRMAvatarList,
    VRMUploadResponse,
)
from services.avatar_manager import AvatarManager
from services.vrm_manager import VRMManager

from api.dependencies import get_avatar_manager, get_vrm_manager, verify_internal_token

router = APIRouter()
logger = get_logger(__name__)


@router.get("/", response_model=AvatarList)
async def list_avatars(manager: AvatarManager = Depends(get_avatar_manager)):
    """List all available avatars."""
    avatars = manager.list_avatars()
    return AvatarList(
        avatars=[AvatarInfo(**a) for a in avatars],
        total=len(avatars),
    )


@router.get("/{avatar_id}", response_model=AvatarInfo)
async def get_avatar(avatar_id: str, manager: AvatarManager = Depends(get_avatar_manager)):
    """Get avatar info by ID."""
    try:
        info = manager.get_avatar_info(avatar_id)
        return AvatarInfo(**info)
    except AvatarNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e


@router.get("/default/info", response_model=AvatarInfo)
async def get_default_avatar(manager: AvatarManager = Depends(get_avatar_manager)):
    """Get default avatar info."""
    from core.config import settings

    info = manager.get_avatar_info(settings.DEFAULT_AVATAR)
    return AvatarInfo(**info)


@router.post(
    "/",
    response_model=AvatarInfo,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(verify_internal_token)],
)
async def upload_avatar(
    name: str = Form(..., min_length=1, max_length=100),
    description: str = Form(None, max_length=500),
    gender: str = Form(None),
    age_range: str = Form(None),
    style: str = Form(None),
    image: UploadFile = File(...),
    manager: AvatarManager = Depends(get_avatar_manager),
):
    """Upload a new avatar image (PNG/JPG/WebP)."""
    if image.content_type not in ("image/png", "image/jpeg", "image/webp"):
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"Unsupported image type: {image.content_type}",
        )

    image_data = await image.read()
    if len(image_data) > 20 * 1024 * 1024:  # 20MB
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Image too large (max 20MB)",
        )

    try:
        result = manager.upload_avatar(
            name=name,
            image_data=image_data,
            description=description,
            gender=gender,
            age_range=age_range,
            style=style,
        )
        return AvatarInfo(**result)
    except ValidationError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e


@router.delete(
    "/{avatar_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(verify_internal_token)],
)
async def delete_avatar(avatar_id: str, manager: AvatarManager = Depends(get_avatar_manager)):
    """Delete an avatar (cannot delete default)."""
    try:
        manager.delete_avatar(avatar_id)
        return None
    except AvatarNotFoundError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Avatar not found") from None
    except ValidationError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e


@router.get("/{avatar_id}/image")
async def get_avatar_image(
    avatar_id: str,
    manager: AvatarManager = Depends(get_avatar_manager),
):
    """Get raw avatar image bytes."""
    try:
        path = manager.get_avatar_path(avatar_id)
        return FileResponse(path)
    except AvatarNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e


# ──────────────────────────────────────────────
# VRM 3D Avatar endpoints
# ──────────────────────────────────────────────


@router.get("/vrm/list", response_model=VRMAvatarList)
async def list_vrm_avatars(manager: VRMManager = Depends(get_vrm_manager)):
    """List all VRM 3D avatars."""
    vrms = manager.list_vrms()
    return VRMAvatarList(
        avatars=[VRMAvatarInfo(**v) for v in vrms],
        total=len(vrms),
    )


@router.get("/vrm/{vrm_id}", response_model=VRMAvatarInfo)
async def get_vrm_avatar(
    vrm_id: str,
    manager: VRMManager = Depends(get_vrm_manager),
):
    """Get VRM avatar info."""
    try:
        info = manager.get_vrm_info(vrm_id)
        return VRMAvatarInfo(**info)
    except AvatarNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e


@router.get("/vrm/{vrm_id}/file")
async def get_vrm_file(
    vrm_id: str,
    manager: VRMManager = Depends(get_vrm_manager),
):
    """Download VRM/GLB file."""
    try:
        path = manager.get_vrm_path(vrm_id)
        return FileResponse(
            path,
            media_type="model/gltf-binary",
            filename=path.name,
        )
    except AvatarNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e


@router.post(
    "/vrm/upload",
    response_model=VRMUploadResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(verify_internal_token)],
)
async def upload_vrm_avatar(
    name: str = Form(..., min_length=1, max_length=100),
    description: str = Form(None, max_length=500),
    file: UploadFile = File(...),
    manager: VRMManager = Depends(get_vrm_manager),
):
    """Upload a new VRM 3D avatar."""
    if not file.filename or not file.filename.lower().endswith(".vrm"):
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="File must have .vrm extension",
        )

    vrm_data = await file.read()
    if len(vrm_data) > 100 * 1024 * 1024:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="VRM file too large (max 100MB)",
        )

    try:
        result = manager.upload_vrm(
            name=name,
            vrm_data=vrm_data,
            description=description,
        )
        return VRMUploadResponse(**result)
    except ValidationError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e)) from e


@router.delete(
    "/vrm/{vrm_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(verify_internal_token)],
)
async def delete_vrm_avatar(
    vrm_id: str,
    manager: VRMManager = Depends(get_vrm_manager),
):
    """Delete a VRM 3D avatar."""
    try:
        manager.delete_vrm(vrm_id)
        return None
    except AvatarNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e)) from e
