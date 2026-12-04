from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    # Database
    DATABASE_URL: str = "postgresql+psycopg://casalibro:casalibro_secret@localhost:5432/casalibro"

    # Application
    APP_NAME: str = "CasaLibro"
    APP_VERSION: str = "0.1.0"

    # Google OAuth (OpenID Connect)
    GOOGLE_CLIENT_ID: str = Field(default="", description="Google OAuth Client ID")
    GOOGLE_CLIENT_SECRET: str = Field(default="", description="Google OAuth Client Secret")
    GOOGLE_REDIRECT_URI: str = Field(
        default="http://localhost:8000/auth/google/callback",
        description="Google OAuth Redirect URI"
    )
    GOOGLE_DISCOVERY_URL: str = "https://accounts.google.com/.well-known/openid-configuration"

    # JWT Configuration
    JWT_SECRET_KEY: str = Field(
        default="your-super-secret-key-change-in-production",
        description="Secret key for signing JWT tokens"
    )
    JWT_ALGORITHM: str = "RS256"
    JWT_PRIVATE_KEY: str = Field(default="", description="RSA private key for signing JWT (PEM format)")
    JWT_PUBLIC_KEY: str = Field(default="", description="RSA public key for verifying JWT (PEM format)")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Security
    BCRYPT_ROUNDS: int = 12

    # Frontend URL (for CORS and redirect after OAuth)
    FRONTEND_URL: str = "http://localhost:3000"

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()