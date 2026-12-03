from contextlib import asynccontextmanager
import logging
import os
from pathlib import Path
from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api.admin import router as admin_router
from app.api.analysis import router as analysis_router
from app.api.analytics import router as analytics_router
from app.api.auth import router as auth_router
from app.api.chat import router as chat_router
from app.api.comparison import router as comparison_router
from app.api.examinations import router as examinations_router
from app.api.patients import router as patients_router
from app.api.reports import router as reports_router
from app.api.triage import router as triage_router
from app.core.config import settings
from app.core.database import Base, SessionLocal, engine
import app.models.models  # Ensure models are registered on Base.metadata
from app.database.seed import seed_database

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("medvision")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Initializing MedVision AI database tables...")
    Base.metadata.create_all(bind=engine)
    logger.info("Seeding default roles, demonstration users, triage rules, and synthetic patients...")
    db = SessionLocal()
    try:
        seed_database(db)
        logger.info("Database seeding completed.")
    finally:
        db.close()
    yield
    logger.info("Shutting down MedVision AI backend.")


app = FastAPI(
    title="MedVision AI Backend API",
    description="Intelligent Chest X-Ray Analysis and Clinical Reporting System REST API",
    version=settings.VERSION,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS Middleware
cors_origins = settings.cors_origins_list
app.add_middleware(
    CORSMiddleware,
    allow_origins=[] if cors_origins == ["*"] else cors_origins,
    allow_origin_regex=".*" if cors_origins == ["*"] else None,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount Routers
api_v1 = settings.API_V1_STR
app.include_router(auth_router, prefix=api_v1)
app.include_router(patients_router, prefix=api_v1)
app.include_router(examinations_router, prefix=api_v1)
app.include_router(analysis_router, prefix=api_v1)
app.include_router(reports_router, prefix=api_v1)
app.include_router(triage_router, prefix=api_v1)
app.include_router(chat_router, prefix=api_v1)
app.include_router(comparison_router, prefix=api_v1)
app.include_router(analytics_router, prefix=api_v1)
app.include_router(admin_router, prefix=api_v1)


@app.get("/health", status_code=status.HTTP_200_OK, tags=["Health"])
def health_check():
    return {
        "status": "healthy",
        "service": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "model": settings.AI_MODEL_WEIGHTS,
        "device": settings.DEVICE,
    }


FRONTEND_DIST_DIR = Path(os.getenv("FRONTEND_DIST_DIR", "")).resolve() if os.getenv("FRONTEND_DIST_DIR") else None
HAS_FRONTEND_DIST = bool(FRONTEND_DIST_DIR and (FRONTEND_DIST_DIR / "index.html").is_file())

if HAS_FRONTEND_DIST and (FRONTEND_DIST_DIR / "assets").is_dir():
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIST_DIR / "assets")), name="frontend_assets")


@app.get("/", tags=["Root"])
def root():
    if HAS_FRONTEND_DIST:
        return FileResponse(str(FRONTEND_DIST_DIR / "index.html"))
    return {
        "message": "Welcome to MedVision AI: Intelligent Chest X-Ray Analysis & Clinical Reporting System",
        "docs": "/docs",
        "health": "/health",
        "api_v1": settings.API_V1_STR,
    }


if HAS_FRONTEND_DIST:
    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_frontend_spa(full_path: str):
        if full_path.startswith("api/") or full_path == "api":
            raise HTTPException(status_code=404, detail="API endpoint not found.")
        candidate = (FRONTEND_DIST_DIR / full_path).resolve()
        if candidate.is_file() and str(candidate).startswith(str(FRONTEND_DIST_DIR)):
            return FileResponse(str(candidate))
        return FileResponse(str(FRONTEND_DIST_DIR / "index.html"))
