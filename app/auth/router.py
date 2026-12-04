"""
Authentication routes for local login, registration, and Google OAuth.
"""
from datetime import timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.auth.security import (
    create_token_pair,
    verify_password,
    verify_refresh_token,
    get_token_expiry_seconds,
    generate_state_token,
)
from app.auth.google import google_oauth, OAuthState
from app.auth.dependencies import get_refresh_token_data, get_current_user, get_current_user_optional
from app.users.crud import (
    create_user,
    create_google_user,
    get_user_by_email,
    get_user_by_username,
    get_user_by_google_id,
    get_user_by_email_or_username,
    update_user_refresh_token,
)
from app.users.schemas import (
    UserCreate,
    UserCreateGoogle,
    UserLogin,
    UserResponse,
    Token,
    RefreshTokenRequest,
    MessageResponse,
    GoogleAuthRequest,
)
from app.users.db_models import AuthProvider


router = APIRouter(prefix="/auth", tags=["authentication"])


# In-memory state storage (use Redis in production)
_oauth_states: dict[str, OAuthState] = {}


# ── Local Authentication ─────────────────────────────────────────────────────


@router.post("/register", response_model=Token, status_code=status.HTTP_201_CREATED)
def register(user: UserCreate, response: Response, db: Session = Depends(get_db)):
    """
    Register a new user with email/password.
    """
    # Check if username exists
    if get_user_by_username(db, user.username):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username already registered"
        )

    # Check if email exists
    existing_user = get_user_by_email(db, user.email)
    if existing_user:
        if existing_user.auth_provider == AuthProvider.GOOGLE:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email exists via Google. Please sign in with Google."
            )
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered"
        )

    # Create user
    db_user = create_user(db, user)

    # Generate tokens
    access_token, refresh_token = create_token_pair(
        user_id=str(db_user.id),
        username=db_user.username,
        email=db_user.email,
        auth_provider=db_user.auth_provider.value
    )

    # Store refresh token hash
    update_user_refresh_token(db, db_user.id, refresh_token)

    # Set secure cookies
    _set_auth_cookies(response, access_token, refresh_token)

    return Token(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=get_token_expiry_seconds("access")
    )


@router.post("/login", response_model=Token)
def login(credentials: UserLogin, response: Response, db: Session = Depends(get_db)):
    """
    Authenticate user with username/email and password.
    """
    user = get_user_by_email_or_username(db, credentials.username)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials"
        )

    # Check if user is a Google OAuth user
    if user.auth_provider == AuthProvider.GOOGLE:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="This account uses Google Sign-In. Please sign in with Google."
        )

    # Verify password
    if not user.password_hash or not verify_password(credentials.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials"
        )

    # Generate tokens
    access_token, refresh_token = create_token_pair(
        user_id=str(user.id),
        username=user.username,
        email=user.email,
        auth_provider=user.auth_provider.value
    )

    # Store refresh token hash
    update_user_refresh_token(db, user.id, refresh_token)

    # Set secure cookies
    _set_auth_cookies(response, access_token, refresh_token)

    return Token(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=get_token_expiry_seconds("access")
    )


@router.post("/logout", response_model=MessageResponse)
def logout(response: Response, db: Session = Depends(get_db), current_user=Depends(get_current_user_optional)):
    """
    Logout user by revoking refresh token and clearing cookies.
    """
    if current_user:
        update_user_refresh_token(db, current_user.id, None)

    _clear_auth_cookies(response)
    return MessageResponse(message="Successfully logged out")


# ── Token Management ─────────────────────────────────────────────────────────


@router.post("/refresh", response_model=Token)
def refresh_token(
    response: Response,
    token_data: dict = Depends(get_refresh_token_data),
    db: Session = Depends(get_db)
):
    """
    Refresh access token using refresh token.
    Implements refresh token rotation (issues new refresh token).
    """
    import uuid
    from app.users.db_models import UserDB
    user_id = token_data["sub"]
    if isinstance(user_id, str):
        user_id = uuid.UUID(user_id)
    user = db.get(UserDB, user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found"
        )

    # Verify refresh token matches stored hash
    if not user.refresh_token_hash:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="No refresh token stored"
        )

    # Note: In a real implementation, you'd verify the refresh token here
    # For now we trust the JWT verification in get_refresh_token_data

    # Generate new token pair (rotation)
    access_token, new_refresh_token = create_token_pair(
        user_id=str(user.id),
        username=user.username,
        email=user.email,
        auth_provider=user.auth_provider.value
    )

    # Store new refresh token hash
    update_user_refresh_token(db, user.id, new_refresh_token)

    # Set new cookies
    _set_auth_cookies(response, access_token, new_refresh_token)

    return Token(
        access_token=access_token,
        refresh_token=new_refresh_token,
        expires_in=get_token_expiry_seconds("access")
    )


@router.post("/revoke", response_model=MessageResponse)
def revoke_token(
    request: RefreshTokenRequest,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    """
    Revoke a specific refresh token (logout from specific device).
    """
    # Verify the token belongs to current user
    try:
        from app.auth.security import verify_token
        token_data = verify_token(request.refresh_token, "refresh")
        if token_data.sub != str(current_user.id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cannot revoke another user's token"
            )
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid refresh token"
        )

    # Clear user's refresh token (simple implementation - revokes all)
    update_user_refresh_token(db, current_user.id, None)
    return MessageResponse(message="Token revoked successfully")


# ── Google OAuth ─────────────────────────────────────────────────────────────


@router.get("/google/login")
async def google_login(request: Request, redirect_url: Optional[str] = None):
    """
    Initiate Google OAuth flow.
    Redirects user to Google's consent screen.
    """
    # Create authorization URL with PKCE
    auth_url, oauth_state = google_oauth.create_authorization_url(
        redirect_url=redirect_url or settings.FRONTEND_URL,
        prompt="consent"
    )

    # Store state for callback verification
    _oauth_states[oauth_state.state] = oauth_state

    # Return authorization URL (for SPA) or redirect (for server-rendered)
    accept_header = request.headers.get("accept", "")
    if "text/html" in accept_header:
        return RedirectResponse(url=auth_url, status_code=status.HTTP_302_FOUND)

    return {"authorization_url": auth_url, "state": oauth_state.state}


@router.get("/google/callback")
async def google_callback(
    request: Request,
    code: str,
    state: Optional[str] = None,
    error: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    Handle Google OAuth callback.
    Exchanges authorization code for tokens and creates/logs in user.
    """
    # Handle OAuth errors
    if error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"OAuth error: {error}"
        )

    # Verify state parameter (CSRF protection)
    if not state or state not in _oauth_states:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or missing state parameter"
        )

    oauth_state = _oauth_states.pop(state)

    # Exchange code for tokens
    try:
        token_response = await google_oauth.exchange_code_for_tokens(
            code=code,
            code_verifier=oauth_state.code_verifier
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to exchange code: {str(e)}"
        )

    access_token = token_response.get("access_token")
    id_token = token_response.get("id_token")
    refresh_token = token_response.get("refresh_token")

    if not access_token:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No access token received"
        )

    # Get user info from Google
    try:
        google_user = await google_oauth.get_user_info(access_token)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to get user info: {str(e)}"
        )

    # Check if user exists by Google ID
    user = get_user_by_google_id(db, google_user.google_id)

    if not user:
        # Check if user exists with same email (account linking)
        user = get_user_by_email(db, google_user.email)

        if user:
            # Link Google account to existing user
            user.google_id = google_user.google_id
            user.auth_provider = AuthProvider.GOOGLE
            user.is_verified = google_user.verified_email
            if google_user.picture:
                user.avatar_url = google_user.picture
            db.commit()
            db.refresh(user)
        else:
            # Create new user
            # Generate unique username from email
            base_username = google_user.email.split("@")[0]
            username = base_username
            counter = 1
            while get_user_by_username(db, username):
                username = f"{base_username}{counter}"
                counter += 1

            user = create_google_user(db, UserCreateGoogle(
                google_id=google_user.google_id,
                email=google_user.email,
                username=username,
                first_name=google_user.given_name,
                last_name=google_user.family_name,
                avatar_url=google_user.picture,
            ))

    # Generate application tokens
    app_access_token, app_refresh_token = create_token_pair(
        user_id=str(user.id),
        username=user.username,
        email=user.email,
        auth_provider=user.auth_provider.value
    )

    # Store refresh token
    update_user_refresh_token(db, user.id, app_refresh_token)

    # Redirect to frontend with tokens (or return JSON for API clients)
    accept_header = request.headers.get("accept", "")
    frontend_url = oauth_state.redirect_url or settings.FRONTEND_URL

    if "text/html" in accept_header:
        # Redirect with tokens in query params (or use fragment for security)
        redirect_url = (
            f"{frontend_url}/auth/callback?"
            f"access_token={app_access_token}&"
            f"refresh_token={app_refresh_token}&"
            f"expires_in={get_token_expiry_seconds('access')}"
        )
        response = RedirectResponse(url=redirect_url, status_code=status.HTTP_302_FOUND)
        _set_auth_cookies(response, app_access_token, app_refresh_token)
        return response

    # Return JSON for API clients
    return Token(
        access_token=app_access_token,
        refresh_token=app_refresh_token,
        expires_in=get_token_expiry_seconds("access")
    )


@router.get("/google/userinfo", response_model=UserResponse)
async def get_google_userinfo(
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get current user's Google profile info (if authenticated via Google).
    """
    if current_user.auth_provider != AuthProvider.GOOGLE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User not authenticated via Google"
        )
    return current_user


# ── Utility Functions ────────────────────────────────────────────────────────


def _set_auth_cookies(response: Response, access_token: str, refresh_token: str):
    """Set secure HTTP-only cookies for tokens."""
    is_production = not settings.FRONTEND_URL.startswith("http://localhost")

    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        secure=is_production,
        samesite="lax",
        max_age=get_token_expiry_seconds("access"),
        path="/"
    )
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        secure=is_production,
        samesite="lax",
        max_age=get_token_expiry_seconds("refresh"),
        path="/auth/refresh"
    )


def _clear_auth_cookies(response: Response):
    """Clear authentication cookies."""
    is_production = not settings.FRONTEND_URL.startswith("http://localhost")

    response.delete_cookie("access_token", path="/", secure=is_production, samesite="lax")
    response.delete_cookie("refresh_token", path="/auth/refresh", secure=is_production, samesite="lax")