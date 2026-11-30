from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles

from app.core.config import settings
from app.core.exceptions import GigGuardException
from app.database.base import init_models
from app.api.v1.router import api_v1_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize DB models on startup (creates tables if not exist)
    await init_models()
    yield

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description=(
        "GIGGUARD 2.0: Multi-Tenant Gig Workforce Identity & Fraud Prevention Platform. "
        "Continuous Voice Biometrics (DetectifAI Eidos) and Deepfake Voice Authenticity (DetectifAI Aletheia) "
        "integrated with dynamic workforce integrity checks."
    ),
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Custom exception handler for domain errors
@app.exception_handler(GigGuardException)
async def gigguard_exception_handler(request: Request, exc: GigGuardException):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "error_code": exc.__class__.__name__,
            "message": exc.detail
        },
        headers=exc.headers
    )

# Routers
app.include_router(api_v1_router)

STATIC_DIR = Path(__file__).resolve().parent / "static"
INDEX_HTML = STATIC_DIR / "index.html"

if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

@app.get("/", include_in_schema=False)
@app.get("/tester", include_in_schema=False)
async def serve_tester():
    if INDEX_HTML.exists():
        return FileResponse(INDEX_HTML)
    return {
        "project": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "status": "operational",
        "documentation": "/docs"
    }

@app.get("/health", tags=["Health"])
async def health():
    return {
        "status": "healthy",
        "database": "connected",
        "detectifai_mock_mode": settings.MOCK_DETECTIFAI
    }
