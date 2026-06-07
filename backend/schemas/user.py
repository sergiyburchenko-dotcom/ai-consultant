"""User schemas."""
from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import EmailStr, Field

from db.models.user import UserRole
from schemas.base import BaseSchema, TimestampSchema


class UserBase(BaseSchema):
    """Base user schema."""

    email: Optional[EmailStr] = None
    full_name: Optional[str] = Field(None, max_length=255)
    phone: Optional[str] = Field(None, max_length=50)
    role: UserRole = UserRole.GUEST
    language: str = "uk"


class UserCreate(UserBase):
    """Create user."""

    password: Optional[str] = Field(None, min_length=8, max_length=128)


class UserUpdate(BaseSchema):
    """Update user."""

    full_name: Optional[str] = None
    phone: Optional[str] = None
    language: Optional[str] = None
    avatar_url: Optional[str] = None


class UserResponse(UserBase, TimestampSchema):
    """User response."""

    id: UUID
    avatar_url: Optional[str] = None
    is_active: bool
    last_seen_at: Optional[datetime] = None


class UserLoginRequest(BaseSchema):
    """Login request."""

    email: EmailStr
    password: str


class UserRegisterRequest(UserBase):
    """Register request."""

    password: str = Field(..., min_length=8, max_length=128)


class TokenResponse(BaseSchema):
    """Token response."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserResponse
