"""API dependencies (auth, current user, etc)."""
from typing import Optional
from uuid import UUID

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core.config import settings
from core.exceptions import AuthenticationError
from core.security import decode_token
from db.database import get_db
from db.models.user import User

security = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db),
) -> Optional[User]:
    """Get current user from JWT token (optional)."""
    if not credentials:
        return None

    token = credentials.credentials
    payload = decode_token(token)

    if not payload:
        raise AuthenticationError("Invalid or expired token")

    user_id = payload.get("sub")
    if not user_id:
        raise AuthenticationError("Invalid token payload")

    try:
        user_uuid = UUID(user_id)
    except ValueError:
        raise AuthenticationError("Invalid user ID in token")

    result = await db.execute(select(User).where(User.id == user_uuid))
    user = result.scalar_one_or_none()

    if not user:
        raise AuthenticationError("User not found")

    if not user.is_active:
        raise AuthenticationError("User is inactive")

    return user


async def get_required_user(
    user: Optional[User] = Depends(get_current_user),
) -> User:
    """Get required authenticated user (raises 401 if not)."""
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


async def get_admin_user(
    user: User = Depends(get_required_user),
) -> User:
    """Get required admin user (raises 403 if not admin)."""
    from db.models.user import UserRole

    if user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required",
        )
    return user


async def get_session_token(request: Request) -> str:
    """Get session token from header or query parameter."""
    # Try header
    session_token = request.headers.get("X-Session-Token")
    if session_token:
        return session_token

    # Try query param
    session_token = request.query_params.get("session_token")
    if session_token:
        return session_token

    # Try cookie
    session_token = request.cookies.get("session_token")
    if session_token:
        return session_token

    raise AuthenticationError("Session token required")


def get_rate_limit_key(request: Request) -> str:
    """Get rate limit key based on IP + user."""
    client_ip = request.client.host if request.client else "unknown"
    user_id = "anonymous"

    auth = request.headers.get("Authorization")
    if auth and auth.startswith("Bearer "):
        token = auth[7:]
        payload = decode_token(token)
        if payload and "sub" in payload:
            user_id = payload["sub"]

    return f"{client_ip}:{user_id}"
