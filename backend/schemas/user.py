"""User schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import EmailStr, Field

from db.models.user import UserRole
from schemas.base import BaseSchema, TimestampSchema


class UserBase(BaseSchema):
    """Base user schema."""

    email: EmailStr | None = None
    full_name: str | None = Field(None, max_length=255)
    phone: str | None = Field(None, max_length=50)
    role: UserRole = UserRole.GUEST
    language: str = "uk"


class UserCreate(UserBase):
    """Create user."""

    password: str | None = Field(None, min_length=8, max_length=128)


class UserUpdate(BaseSchema):
    """Update user."""

    full_name: str | None = None
    phone: str | None = None
    language: str | None = None
    avatar_url: str | None = None


class UserResponse(UserBase, TimestampSchema):
    """User response."""

    id: UUID
    avatar_url: str | None = None
    is_active: bool
    last_seen_at: datetime | None = None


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
