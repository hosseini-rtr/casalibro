from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.database import Base, engine
from app import models  # noqa: F401  (registers every model on Base.metadata)
from app.auth.router import router as auth_router
from app.users.router import router as users_router
from app.books.router import router as books_router
from app.library.router import router as library_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_URL] if settings.FRONTEND_URL else ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth_router)
app.include_router(users_router)
app.include_router(books_router)
app.include_router(library_router)


@app.get("/")
async def root():
    return {"message": "Welcome to CasaLibro API", "version": settings.APP_VERSION}


@app.get("/health")
async def health():
    return {"status": "healthy"}