"""
Authentication module for CasaLibro.
"""
from app.auth.router import router as auth_router
from app.auth.dependencies import (
    get_current_user,
    get_current_active_user,
    get_current_verified_user,
    get_current_user_optional,
)
from app.auth.security import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    create_token_pair,
    verify_token,
)

__all__ = [
    "auth_router",
    "get_current_user",
    "get_current_active_user",
    "get_current_verified_user",
    "get_current_user_optional",
    "hash_password",
    "verify_password",
    "create_access_token",
    "create_refresh_token",
    "create_token_pair",
    "verify_token",
]