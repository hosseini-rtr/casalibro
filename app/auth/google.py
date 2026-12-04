"""
Google OAuth 2.0 / OpenID Connect client implementation.
"""
import json
from dataclasses import dataclass
from typing import Optional
from urllib.parse import urlencode

import httpx
from authlib.integrations.httpx_client import AsyncOAuth2Client
from authlib.oauth2.rfc7636 import create_s256_code_challenge

from app.core.config import settings
from app.auth.security import generate_pkce_verifier, generate_pkce_challenge, generate_state_token


@dataclass
class GoogleUserInfo:
    """User information returned from Google."""
    google_id: str
    email: str
    verified_email: bool
    name: str
    given_name: str
    family_name: str
    picture: str | None = None
    locale: str | None = None


@dataclass
class OAuthState:
    """OAuth state data for CSRF protection and PKCE."""
    state: str
    code_verifier: str
    code_challenge: str
    redirect_url: str | None = None


class GoogleOAuthClient:
    """Google OAuth 2.0 / OIDC client using authlib."""

    def __init__(self):
        self.client_id = settings.GOOGLE_CLIENT_ID
        self.client_secret = settings.GOOGLE_CLIENT_SECRET
        self.redirect_uri = settings.GOOGLE_REDIRECT_URI
        self.discovery_url = settings.GOOGLE_DISCOVERY_URL
        self._discovery_doc: dict | None = None
        self._client: AsyncOAuth2Client | None = None

    async def _get_discovery_doc(self) -> dict:
        """Fetch and cache Google's OpenID Connect discovery document."""
        if self._discovery_doc is None:
            async with httpx.AsyncClient() as client:
                response = await client.get(self.discovery_url)
                response.raise_for_status()
                self._discovery_doc = response.json()
        return self._discovery_doc

    async def _get_client(self) -> AsyncOAuth2Client:
        """Get or create the OAuth2 client."""
        if self._client is None:
            discovery = await self._get_discovery_doc()
            self._client = AsyncOAuth2Client(
                client_id=self.client_id,
                client_secret=self.client_secret,
                redirect_uri=self.redirect_uri,
                scope="openid email profile",
                authorization_endpoint=discovery["authorization_endpoint"],
                token_endpoint=discovery["token_endpoint"],
                userinfo_endpoint=discovery.get("userinfo_endpoint"),
                jwks_uri=discovery.get("jwks_uri"),
            )
        return self._client

    def create_authorization_url(
        self,
        redirect_url: str | None = None,
        prompt: str = "consent"
    ) -> tuple[str, OAuthState]:
        """
        Create the Google authorization URL with PKCE and state.

        Returns:
            Tuple of (authorization_url, oauth_state)
        """
        state = generate_state_token()
        code_verifier = generate_pkce_verifier()
        code_challenge = generate_pkce_challenge(code_verifier)

        oauth_state = OAuthState(
            state=state,
            code_verifier=code_verifier,
            code_challenge=code_challenge,
            redirect_url=redirect_url
        )

        # Build authorization URL manually for PKCE support
        params = {
            "client_id": self.client_id,
            "redirect_uri": self.redirect_uri,
            "response_type": "code",
            "scope": "openid email profile",
            "state": state,
            "code_challenge": code_challenge,
            "code_challenge_method": "S256",
            "access_type": "offline",
            "prompt": prompt,
        }

        auth_url = f"https://accounts.google.com/o/oauth2/v2/auth?{urlencode(params)}"
        return auth_url, oauth_state

    async def exchange_code_for_tokens(
        self,
        code: str,
        code_verifier: str
    ) -> dict:
        """
        Exchange authorization code for access/refresh tokens.

        Returns token response dict with access_token, refresh_token, id_token, etc.
        """
        client = await self._get_client()

        # Use authlib's fetch_token with PKCE verifier
        token = await client.fetch_token(
            code=code,
            code_verifier=code_verifier,
            grant_type="authorization_code"
        )
        return token

    async def get_user_info(self, access_token: str) -> GoogleUserInfo:
        """
        Fetch user info from Google using access token.
        """
        client = await self._get_client()

        # Use the userinfo endpoint
        resp = await client.get(
            "https://www.googleapis.com/oauth2/v3/userinfo",
            token={"access_token": access_token, "token_type": "Bearer"}
        )
        resp.raise_for_status()
        data = resp.json()

        return GoogleUserInfo(
            google_id=data["sub"],
            email=data["email"],
            verified_email=data.get("email_verified", False),
            name=data.get("name", ""),
            given_name=data.get("given_name", ""),
            family_name=data.get("family_name", ""),
            picture=data.get("picture"),
            locale=data.get("locale"),
        )

    async def get_user_info_from_id_token(self, id_token: str) -> GoogleUserInfo:
        """
        Parse user info from ID token (JWT) without additional API call.
        Note: This doesn't verify the signature - use for trusted tokens only.
        """
        import base64
        # ID token is a JWT, decode the payload (middle part)
        parts = id_token.split(".")
        if len(parts) != 3:
            raise ValueError("Invalid ID token format")

        # Decode payload (add padding if needed)
        payload = parts[1]
        payload += "=" * (-len(payload) % 4)
        decoded = base64.urlsafe_b64decode(payload)
        data = json.loads(decoded)

        return GoogleUserInfo(
            google_id=data["sub"],
            email=data["email"],
            verified_email=data.get("email_verified", False),
            name=data.get("name", ""),
            given_name=data.get("given_name", ""),
            family_name=data.get("family_name", ""),
            picture=data.get("picture"),
            locale=data.get("locale"),
        )

    async def revoke_token(self, token: str) -> bool:
        """Revoke an access or refresh token."""
        discovery = await self._get_discovery_doc()
        revocation_endpoint = discovery.get("revocation_endpoint")

        if not revocation_endpoint:
            return False

        async with httpx.AsyncClient() as client:
            resp = await client.post(
                revocation_endpoint,
                data={
                    "client_id": self.client_id,
                    "client_secret": self.client_secret,
                    "token": token,
                },
                headers={"Content-Type": "application/x-www-form-urlencoded"}
            )
            return resp.status_code == 200


# Singleton instance
google_oauth = GoogleOAuthClient()