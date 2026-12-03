import hashlib
import io
import uuid
from pathlib import Path
from typing import Optional, Tuple
from fastapi import HTTPException, UploadFile, status
from PIL import Image
from app.core.config import settings

ALLOWED_EXTENSIONS = {".png", ".jpg", ".jpeg"}
ALLOWED_CONTENT_TYPES = {"image/png", "image/jpeg", "image/jpg"}
MAX_FILE_SIZE_BYTES = 15 * 1024 * 1024  # 15 MB


def validate_and_save_xray(
    file: UploadFile, patient_uid: str
) -> Tuple[str, str, int, int, int, str, str, Optional[str]]:
    """
    Validate uploaded chest X-ray image (PNG/JPG/JPEG), verify image integrity via Pillow,
    and persist to local storage (plus optional Google Cloud Storage).

    Returns:
        (safe_filename, local_file_path, file_size_bytes, width, height, sha256_hex, storage_backend, gcs_uri)
    """
    if not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file must include a filename.",
        )

    ext = Path(file.filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported file extension. Only PNG, JPG, and JPEG chest X-ray images are accepted.",
        )

    if file.content_type and file.content_type.lower() not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported MIME type '{file.content_type}'. Allowed types: image/png, image/jpeg.",
        )

    raw_bytes = file.file.read()
    file_size = len(raw_bytes)
    if file_size == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded image file is empty.",
        )
    if file_size > MAX_FILE_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="File size exceeds the 15 MB upload limit.",
        )

    try:
        with Image.open(io.BytesIO(raw_bytes)) as img:
            img.verify()
        with Image.open(io.BytesIO(raw_bytes)) as img:
            width, height = img.size
            fmt = (img.format or "").upper()
            if fmt not in {"PNG", "JPEG", "JPG"}:
                raise ValueError(f"Unexpected image format: {fmt}")
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid or corrupted image file: {exc}",
        )

    sha256_hex = hashlib.sha256(raw_bytes).hexdigest()
    unique_name = f"{patient_uid}_{uuid.uuid4().hex[:12]}{ext}"
    dest_path = settings.XRAY_UPLOAD_DIR / unique_name
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    dest_path.write_bytes(raw_bytes)

    storage_backend = "local"
    gcs_uri: Optional[str] = None
    if settings.GCS_BUCKET_NAME:
        try:
            from google.cloud import storage  # type: ignore

            client = storage.Client(project=settings.GCP_PROJECT_ID or None)
            bucket = client.bucket(settings.GCS_BUCKET_NAME)
            blob = bucket.blob(f"xrays/{unique_name}")
            blob.upload_from_filename(str(dest_path))
            gcs_uri = f"gs://{settings.GCS_BUCKET_NAME}/xrays/{unique_name}"
            storage_backend = "gcs+local_cache"
        except Exception:
            # Keep local storage operational if GCS credentials are unavailable in dev
            storage_backend = "local"
            gcs_uri = None

    return (
        unique_name,
        str(dest_path),
        file_size,
        width,
        height,
        sha256_hex,
        storage_backend,
        gcs_uri,
    )
