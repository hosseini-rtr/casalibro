"""
Security utilities for password hashing and JWT token management.
"""
import os
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional

import bcrypt
from jose import jwt, JWTError
from pydantic import ValidationError

from app.core.config import settings
from app.users.schemas import TokenPayload


# Password hashing - use bcrypt directly (avoids passlib compatibility issues)
# bcrypt has a 72-byte limit on passwords
def _prepare_password(password: str) -> bytes:
    """Prepare password for bcrypt (encode and truncate to 72 bytes)."""
    return password.encode('utf-8')[:72]


def hash_password(password: str) -> str:
    """Hash a password using bcrypt."""
    password_bytes = _prepare_password(password)
    salt = bcrypt.gensalt(rounds=settings.BCRYPT_ROUNDS)
    hashed = bcrypt.hashpw(password_bytes, salt)
    return hashed.decode('utf-8')


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash."""
    try:
        password_bytes = _prepare_password(plain_password)
        hashed_bytes = hashed_password.encode('utf-8')
        return bcrypt.checkpw(password_bytes, hashed_bytes)
    except Exception:
        return False


# JWT Key Management
def _get_private_key() -> str:
    """Get RSA private key for signing JWT tokens."""
    if settings.JWT_PRIVATE_KEY:
        return settings.JWT_PRIVATE_KEY
    # Fallback to HS256 with secret key (less secure, for development only)
    return settings.JWT_SECRET_KEY


def _get_public_key() -> str:
    """Get RSA public key for verifying JWT tokens."""
    if settings.JWT_PUBLIC_KEY:
        return settings.JWT_PUBLIC_KEY
    # Fallback to HS256 with secret key
    return settings.JWT_SECRET_KEY


def _get_algorithm() -> str:
    """Determine algorithm based on key configuration."""
    if settings.JWT_PRIVATE_KEY and settings.JWT_PUBLIC_KEY:
        return "RS256"
    return "HS256"


# Token Creation
def create_access_token(
    user_id: str,
    username: str,
    email: str,
    auth_provider: str,
    expires_delta: Optional[timedelta] = None
) -> str:
    """Create a short-lived access token."""
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)

    payload = {
        "sub": user_id,
        "username": username,
        "email": email,
        "auth_provider": auth_provider,
        "exp": expire,
        "iat": datetime.now(timezone.utc),
        "type": "access"
    }

    private_key = _get_private_key()
    algorithm = _get_algorithm()
    return jwt.encode(payload, private_key, algorithm=algorithm)


def create_refresh_token(
    user_id: str,
    username: str,
    email: str,
    auth_provider: str,
    expires_delta: Optional[timedelta] = None
) -> str:
    """Create a long-lived refresh token."""
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)

    payload = {
        "sub": user_id,
        "username": username,
        "email": email,
        "auth_provider": auth_provider,
        "exp": expire,
        "iat": datetime.now(timezone.utc),
        "type": "refresh"
    }

    private_key = _get_private_key()
    algorithm = _get_algorithm()
    return jwt.encode(payload, private_key, algorithm=algorithm)


def create_token_pair(
    user_id: str,
    username: str,
    email: str,
    auth_provider: str
) -> tuple[str, str]:
    """Create both access and refresh tokens."""
    access_token = create_access_token(user_id, username, email, auth_provider)
    refresh_token = create_refresh_token(user_id, username, email, auth_provider)
    return access_token, refresh_token


# Token Verification
def verify_token(token: str, token_type: str = "access") -> TokenPayload:
    """
    Verify and decode a JWT token.
    Raises JWTError if token is invalid or expired.
    """
    public_key = _get_public_key()
    algorithm = _get_algorithm()

    try:
        payload = jwt.decode(token, public_key, algorithms=[algorithm])
        token_data = TokenPayload(**payload)

        if token_data.type != token_type:
            raise JWTError(f"Invalid token type: expected {token_type}, got {token_data.type}")

        return token_data
    except (JWTError, ValidationError) as e:
        raise JWTError(f"Could not validate credentials: {e}")


def decode_token_unsafe(token: str) -> Optional[dict]:
    """
    Decode token without verification (for debugging/logging only).
    Never use this for authentication decisions.
    """
    try:
        return jwt.get_unverified_claims(token)
    except JWTError:
        return None


# Refresh Token Hashing (for secure storage)
def hash_refresh_token(token: str) -> str:
    """Hash refresh token for secure storage in database."""
    return hash_password(token)


def verify_refresh_token(plain_token: str, hashed_token: str) -> bool:
    """Verify refresh token against stored hash."""
    return verify_password(plain_token, hashed_token)


# Token Utilities
def get_token_expiry_seconds(token_type: str = "access") -> int:
    """Get token expiry in seconds for response headers."""
    if token_type == "access":
        return settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
    return settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60


def generate_state_token() -> str:
    """Generate a secure random state token for OAuth."""
    return secrets.token_urlsafe(32)


def generate_pkce_verifier() -> str:
    """Generate PKCE code verifier."""
    return secrets.token_urlsafe(32)


def generate_pkce_challenge(verifier: str) -> str:
    """Generate PKCE code challenge from verifier (S256)."""
    import hashlib
    import base64
    digest = hashlib.sha256(verifier.encode()).digest()
    return base64.urlsafe_b64encode(digest).decode().rstrip("=")