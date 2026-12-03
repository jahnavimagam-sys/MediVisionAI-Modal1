import os
from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings

BASE_DIR = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    PROJECT_NAME: str = "MedVision AI"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api"

    # Security & JWT
    SECRET_KEY: str = os.getenv(
        "SECRET_KEY", "medvision-local-dev-jwt-secret-key-change-in-prod-32chars"
    )
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours

    # Database (SQLite local default, PostgreSQL for Cloud SQL / production)
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL", f"sqlite:///{BASE_DIR / 'medvision.db'}"
    )

    # Google Cloud Platform, Vertex AI & Gemini Configuration
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    USE_VERTEX_AI: bool = os.getenv("USE_VERTEX_AI", "false").lower() == "true"
    GCP_PROJECT_ID: str = os.getenv("GCP_PROJECT_ID", "")
    GCP_LOCATION: str = os.getenv("GCP_LOCATION", "us-central1")
    GCS_BUCKET_NAME: str = os.getenv("GCS_BUCKET_NAME", "")

    # AI Inference Configuration
    DEVICE: str = os.getenv("DEVICE", "cpu")
    AI_MODEL_WEIGHTS: str = os.getenv("AI_MODEL_WEIGHTS", "densenet121-res224-all")
    ALLOW_DEMO_FALLBACK: bool = (
        os.getenv("ALLOW_DEMO_FALLBACK", "true").lower() == "true"
    )

    # CORS
    CORS_ORIGINS: str = os.getenv(
        "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
    )

    # Storage Paths
    BASE_DIR: Path = BASE_DIR
    UPLOAD_DIR: Path = BASE_DIR / "uploads"
    XRAY_UPLOAD_DIR: Path = BASE_DIR / "uploads" / "xrays"
    GRADCAM_DIR: Path = BASE_DIR / "uploads" / "gradcam"
    REPORTS_DIR: Path = BASE_DIR / "uploads" / "reports"
    SAMPLES_DIR: Path = BASE_DIR / "samples"

    @property
    def cors_origins_list(self) -> List[str]:
        origins = [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]
        return origins or ["*"]

    class Config:
        case_sensitive = True
        env_file = str(BASE_DIR / ".env")
        extra = "ignore"


settings = Settings()

for directory in [
    settings.UPLOAD_DIR,
    settings.XRAY_UPLOAD_DIR,
    settings.GRADCAM_DIR,
    settings.REPORTS_DIR,
    settings.SAMPLES_DIR,
]:
    directory.mkdir(parents=True, exist_ok=True)
