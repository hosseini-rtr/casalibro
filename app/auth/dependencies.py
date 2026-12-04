"""
FastAPI authentication dependencies.
"""
from typing import Optional

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.auth.security import verify_token, decode_token_unsafe
from app.users.crud import get_user
from app.users.db_models import UserDB


# Security scheme
security = HTTPBearer(auto_error=False)


class AuthCredentials:
    """Container for authenticated user credentials."""

    def __init__(
        self,
        user_id: str,
        username: str,
        email: str,
        auth_provider: str,
        token: str,
        token_type: str = "access"
    ):
        self.user_id = user_id
        self.username = username
        self.email = email
        self.auth_provider = auth_provider
        self.token = token
        self.token_type = token_type


async def get_current_user_optional(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db: Session = Depends(get_db)
) -> Optional[UserDB]:
    """
    Get current user if authenticated, otherwise return None.
    Does not raise exception if no valid token.
    """
    if not credentials:
        return None

    try:
        token_data = verify_token(credentials.credentials, "access")
        user = get_user(db, token_data.sub)
        return user
    except (JWTError, ValueError):
        return None


async def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
) -> UserDB:
    """
    Get current authenticated user.
    Raises 401 if not authenticated or token invalid.
    """
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        token_data = verify_token(credentials.credentials, "access")
    except JWTError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid token: {str(e)}",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user = get_user(db, token_data.sub)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return user


async def get_current_active_user(
    current_user: UserDB = Depends(get_current_user)
) -> UserDB:
    """
    Get current active user.
    Extend this to check for user status (banned, deleted, etc.)
    """
    # Add additional checks here if needed (e.g., user.is_active)
    return current_user


async def get_current_verified_user(
    current_user: UserDB = Depends(get_current_active_user)
) -> UserDB:
    """
    Get current user with verified email.
    """
    if not current_user.is_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Email not verified"
        )
    return current_user


def require_auth_provider(*providers: str):
    """
    Dependency factory to require specific auth provider(s).
    Usage: Depends(require_auth_provider("google", "local"))
    """
    async def _check_provider(
        current_user: UserDB = Depends(get_current_active_user)
    ) -> UserDB:
        if current_user.auth_provider.value not in providers:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Authentication provider not allowed. Required: {', '.join(providers)}"
            )
        return current_user
    return _check_provider


# Token refresh dependency
async def get_refresh_token_data(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> dict:
    """
    Extract and verify refresh token from Authorization header.
    Returns the token payload if valid.
    """
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        token_data = verify_token(credentials.credentials, "refresh")
        return token_data.model_dump()
    except JWTError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid refresh token: {str(e)}",
            headers={"WWW-Authenticate": "Bearer"},
        )


# Utility to extract token from various sources
def extract_token_from_request(request: Request) -> Optional[str]:
    """
    Extract bearer token from request.
    Checks Authorization header, then query parameter, then cookie.
    """
    # Check Authorization header
    auth_header = request.headers.get("Authorization")
    if auth_header and auth_header.startswith("Bearer "):
        return auth_header[7:]

    # Check query parameter (for WebSocket connections)
    token = request.query_params.get("access_token")
    if token:
        return token

    # Check cookie
    token = request.cookies.get("access_token")
    if token:
        return token

    return None


# WebSocket authentication
async def get_websocket_user(
    token: str,
    db: Session
) -> Optional[UserDB]:
    """
    Authenticate WebSocket connection using token.
    Returns user if valid, None otherwise.
    """
    try:
        token_data = verify_token(token, "access")
        user = get_user(db, token_data.sub)
        return user
    except (JWTError, ValueError):
        return None