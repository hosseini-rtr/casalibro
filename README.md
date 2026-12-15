```
 ,-----.                       ,--.   ,--.,--.                       
'  .--./ ,--,--. ,---.  ,--,--.|  |   `--'|  |-. ,--.--. ,---.       
|  |    ' ,-.  |(  .-' ' ,-.  ||  |   ,--.| .-. '|  .--'| .-. |      
'  '--'\ '-'  |.-'  `)\ '-'  ||  '--.|  || `-' ||  |   ' '-' '      
 `-----' `--`--'`----'  `--`--'`-----'`--' `---' `--',--.`---'   ,--.
,--. ,--.,---. ,--.,--.,--.--.    ,---.  ,---.  ,---.`--' ,--,--.|  |
\  '  /| .-. ||  ||  ||  .--'   (  .-' | .-. || .--',--.' ,-.  ||  |
 \   ' ' '-' ''  ''  '|  |      .-'  `)' '-' '\ `--.|  |\ '-'  ||  |
.-'  /   `---'  `----' `--'      `----'  `---'  `---'`--' `--`--'`--'
`---'                                                                
,--.,--.,--.                                                         
|  |`--'|  |-. ,--.--. ,--,--.,--.--.,--. ,--.                       
|  |,--.| .-. '|  .--'' ,-.  ||  .--' \  '  /                        
|  ||  || `-' ||  |   \ '-'  ||  |     \   '                         
`--'`--' `---' `--'    `--`--'`--'   .-'  /                          
                                     `---'                           
```

# CasaLibro API

Personal library management API with **Google OAuth 2.0 / OpenID Connect** authentication.

## Features

- 🔐 **Dual Authentication**: Local (email/password) + Google OAuth 2.0/OIDC
- 🔑 **JWT Tokens**: RS256 (production) or HS256 (development) with access + refresh token rotation
- 🛡️ **Security Best Practices**: PKCE, secure cookies, bcrypt password hashing, refresh token hashing
- 📚 **Library Management**: Books, authors, publishers, personal collections
- 🐳 **Docker Ready**: Complete Docker Compose setup

## Quick Start

### Prerequisites

- Python 3.13+
- PostgreSQL 16+
- Google Cloud Project (for OAuth)

### 1. Clone and Setup

```bash
git clone <repository>
cd casalibro

# Copy environment template
cp .env.example .env

# Edit .env with your values
nano .env
```

### 2. Configure Google OAuth

1. Go to [Google Cloud Console](https://console.cloud.google.com/apis/credentials)
2. Create a new project or select existing
3. Enable **Google OAuth2 API** and **Google People API**
4. Create **OAuth 2.0 Client ID** (Web application)
5. Add authorized redirect URIs:
   - `http://localhost:8000/auth/google/callback` (development)
   - `https://yourdomain.com/auth/google/callback` (production)
6. Copy **Client ID** and **Client Secret** to `.env`

```env
GOOGLE_CLIENT_ID=your-client-id.apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=your-client-secret
GOOGLE_REDIRECT_URI=http://localhost:8000/auth/google/callback
```

### 3. Generate JWT Keys (Production)

```bash
# Generate RSA keys for RS256 signing
python -m app.auth.generate_keys --print-env --output-dir ./keys

# Add to .env:
# JWT_PRIVATE_KEY="-----BEGIN PRIVATE KEY-----\n...\n-----END PRIVATE KEY-----"
# JWT_PUBLIC_KEY="-----BEGIN PUBLIC KEY-----\n...\n-----END PUBLIC KEY-----"
# JWT_ALGORITHM=RS256
```

For development, you can use HS256 with a secret key:

```env
JWT_SECRET_KEY=your-super-secret-key-min-32-characters-long
JWT_ALGORITHM=HS256
```

### 4. Run with Docker (Recommended)

```bash
# Start database and API
docker-compose up -d

# View logs
docker-compose logs -f api
```

### 5. Run Locally (Development)

```bash
# Install dependencies
pip install uv
uv pip install -r pyproject.toml

# Start PostgreSQL (using docker)
docker-compose up -d db

# Run migrations (auto-creates tables on startup)
uvicorn app.main:app --reload --port 8000
```

## API Documentation

Once running, visit:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## Frontend

The frontend lives in `frontend/` as a separate Vite + React + TypeScript app.
It talks to the API at `http://localhost:8000` and runs on `http://localhost:3000`
(the backend's default `FRONTEND_URL`, so CORS works out of the box).

```bash
cd frontend
npm install
npm run dev        # http://localhost:3000
```

Configuration is read from `frontend/.env`:

```env
VITE_API_URL=http://localhost:8000
```

Run both apps for the full experience:

```bash
# terminal 1 - API
make dev

# terminal 2 - frontend
make frontend-dev
```

The frontend includes local sign-in/registration, Google sign-in, the book
catalog (with authors and publishers), your personal library with reading
status/ratings/notes, and profile management.

## Authentication Flow

### Local Authentication

```bash
# Register
curl -X POST http://localhost:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "username": "johndoe",
    "email": "john@example.com",
    "password": "securepassword123",
    "first_name": "John",
    "last_name": "Doe"
  }'

# Login
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "johndoe", "password": "securepassword123"}'

# Response:
# {
#   "access_token": "eyJ...",
#   "refresh_token": "eyJ...",
#   "token_type": "bearer",
#   "expires_in": 900
# }
```

### Google OAuth (Server-Side)

```bash
# 1. Get authorization URL
curl http://localhost:8000/auth/google/login

# Response:
# {
#   "authorization_url": "https://accounts.google.com/o/oauth2/v2/auth?...",
#   "state": "random-state-token"
# }

# 2. Redirect user to authorization_url
# 3. User consents on Google
# 4. Google redirects to /auth/google/callback?code=...&state=...
# 5. Server exchanges code for tokens and returns JWT
```

### Google OAuth (SPA / Mobile)

```bash
# 1. Get authorization URL from backend
curl http://localhost:8000/auth/google/login

# 2. Redirect user to authorization_url in browser
# 3. Handle callback on frontend (extract code from URL)
# 4. Send code to backend:
curl -X GET "http://localhost:8000/auth/google/callback?code=AUTH_CODE&state=STATE"

# Returns JWT tokens (or redirects to frontend with tokens)
```

### Using Access Token

```bash
# Get current user profile
curl -X GET http://localhost:8000/users/me \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"

# Refresh access token
curl -X POST http://localhost:8000/auth/refresh \
  -H "Authorization: Bearer YOUR_REFRESH_TOKEN"

# Logout
curl -X POST http://localhost:8000/auth/logout \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

## Token Management

### Access Token
- **Lifetime**: 15 minutes (configurable)
- **Usage**: `Authorization: Bearer <token>` header
- **Storage**: Memory only (never localStorage)

### Refresh Token
- **Lifetime**: 7 days (configurable)
- **Rotation**: New refresh token issued on each refresh
- **Storage**: HTTP-only cookie (secure, same-site=lax)
- **Revocation**: Stored as bcrypt hash in database

### Cookie Configuration

Tokens are also set as secure cookies for browser clients:

```python
# Access token cookie
access_token: httponly, secure, samesite=lax, max-age=900

# Refresh token cookie  
refresh_token: httponly, secure, samesite=lax, max-age=604800, path=/auth/refresh
```

## Security Features

| Feature | Implementation |
|---------|----------------|
| Password Hashing | bcrypt (configurable rounds, default 12) |
| JWT Signing | RS256 (RSA) or HS256 (HMAC) |
| PKCE | S256 code challenge for OAuth |
| CSRF Protection | State parameter in OAuth flow |
| Refresh Token Rotation | New token on each refresh |
| Token Revocation | Database-stored hash invalidation |
| Secure Cookies | HttpOnly, Secure, SameSite=Lax |
| CORS | Configurable origins with credentials |

## Project Structure

```
casalibro/
├── app/
│   ├── auth/                 # Authentication module
│   │   ├── router.py         # Auth endpoints (/auth/*)
│   │   ├── dependencies.py   # FastAPI auth dependencies
│   │   ├── security.py       # JWT, password hashing, tokens
│   │   ├── google.py         # Google OAuth/OIDC client
│   │   └── generate_keys.py  # RSA key generator
│   ├── users/                # User management
│   │   ├── router.py         # User endpoints (/users/*)
│   │   ├── crud.py           # Database operations
│   │   ├── schemas.py        # Pydantic models
│   │   └── db_models.py      # SQLAlchemy models
│   ├── books/                # Book management
│   ├── library/              # User library/collection
│   ├── core/
│   │   ├── config.py         # Settings (pydantic-settings)
│   │   └── database.py       # SQLAlchemy setup
│   └── main.py               # FastAPI app entry
├── docker-compose.yml        # Docker services
├── Dockerfile                # API container
├── frontend/                 # Separate Vite + React frontend
│   ├── src/
│   │   ├── api/              # Typed API client
│   │   ├── auth/             # Auth context
│   │   ├── components/       # Layout, modal, guards
│   │   └── pages/            # Login, register, catalog, library, profile
│   └── vite.config.ts
├── pyproject.toml            # Dependencies
├── .env.example              # Environment template
└── README.md
```

## Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `DATABASE_URL` | Yes | - | PostgreSQL connection string |
| `GOOGLE_CLIENT_ID` | Yes* | - | Google OAuth Client ID |
| `GOOGLE_CLIENT_SECRET` | Yes* | - | Google OAuth Client Secret |
| `GOOGLE_REDIRECT_URI` | No | `http://localhost:8000/auth/google/callback` | OAuth redirect URI |
| `JWT_SECRET_KEY` | Yes** | - | HS256 secret (dev only) |
| `JWT_PRIVATE_KEY` | No | - | RSA private key (PEM) for RS256 |
| `JWT_PUBLIC_KEY` | No | - | RSA public key (PEM) for RS256 |
| `JWT_ALGORITHM` | No | `HS256` | `RS256` or `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | No | `15` | Access token lifetime |
| `REFRESH_TOKEN_EXPIRE_DAYS` | No | `7` | Refresh token lifetime |
| `BCRYPT_ROUNDS` | No | `12` | Password hashing cost |
| `FRONTEND_URL` | No | `http://localhost:3000` | Frontend origin for CORS |

*Required for Google OAuth  
**Required for HS256; use RSA keys for RS256

## Development

### Running Tests

```bash
# Install test dependencies
uv pip install pytest pytest-asyncio httpx

# Run tests
pytest
```

### Database Migrations

Tables are auto-created on startup via `Base.metadata.create_all()`. For production, use Alembic (already configured):

```bash
# Create migration (Alembic reads DATABASE_URL from your .env)
alembic revision --autogenerate -m "Initial migration"

# Apply
alembic upgrade head
```

`alembic/env.py` imports `app.models`, which registers **every** model on
`Base.metadata`, and `target_metadata = Base.metadata`. Always import
`app.models` before calling `create_all()` or running autogenerate — importing
a single `app/<domain>/db_models.py` module is not enough because relationships
reference classes from other modules by string name.

### Code Quality

```bash
# Format
uv pip install ruff
ruff format .

# Lint
ruff check .
```

## Production Deployment

1. **Use RS256** with RSA keys (generate with `generate_keys.py`)
2. **Set secure environment variables** (never commit `.env`)
3. **Use HTTPS** everywhere (set `secure=True` on cookies)
4. **Configure CORS** for your frontend domain only
5. **Use a reverse proxy** (nginx, Traefik) for TLS termination
6. **Store refresh tokens in Redis** for horizontal scaling
7. **Enable rate limiting** on auth endpoints
8. **Monitor** with structured logging and metrics

## License

MIT License - see LICENSE file for details.
