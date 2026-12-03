import os
import sys
from pathlib import Path
import modal

APP_NAME = "medivision-ai"
app = modal.App(APP_NAME)

data_volume = modal.Volume.from_name("medivision-ai-data", create_if_missing=True)

image = (
    modal.Image.debian_slim(python_version="3.11")
    .apt_install("libgl1", "libglib2.0-0")
    .pip_install_from_requirements("backend/requirements.txt")
    .run_commands(
        "pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch torchvision",
        "pip install --no-cache-dir torchxrayvision opencv-python-headless",
        "python -c \"import torchxrayvision as xrv; xrv.models.DenseNet(weights='densenet121-res224-all'); print('DenseNet-121 weights cached successfully.')\"",
    )
    .add_local_dir("backend/app", remote_path="/app/backend/app")
    .add_local_dir("backend/samples", remote_path="/app/backend/samples")
    .add_local_dir("ml_models", remote_path="/app/ml_models")
    .add_local_dir("samples", remote_path="/app/samples")
    .add_local_dir("frontend/dist", remote_path="/app/frontend_dist")
)


@app.function(
    image=image,
    volumes={"/data": data_volume},
    memory=4096,
    cpu=2.0,
    timeout=300,
    scaledown_window=300,
    max_containers=1,
)
@modal.concurrent(max_inputs=50)
@modal.asgi_app(label="medivision-ai")
def web():
    # Configure persistent volume paths before importing app settings/database
    os.environ["DATABASE_URL"] = "sqlite:////data/medvision.db"
    os.environ["UPLOAD_DIR"] = "/data/uploads"
    os.environ["XRAY_UPLOAD_DIR"] = "/data/uploads/xrays"
    os.environ["GRADCAM_DIR"] = "/data/uploads/gradcam"
    os.environ["REPORTS_DIR"] = "/data/uploads/reports"
    os.environ["FRONTEND_DIST_DIR"] = "/app/frontend_dist"
    os.environ["CORS_ORIGINS"] = "*"
    os.environ["DEVICE"] = "cpu"
    os.environ["AI_MODEL_WEIGHTS"] = "densenet121-res224-all"

    for d in ("/data/uploads/xrays", "/data/uploads/gradcam", "/data/uploads/reports"):
        Path(d).mkdir(parents=True, exist_ok=True)

    for p in ("/app/backend", "/app"):
        if p not in sys.path:
            sys.path.insert(0, p)

    from app.main import app as fastapi_app

    @fastapi_app.middleware("http")
    async def commit_volume_on_write(request, call_next):
        response = await call_next(request)
        if request.method in ("POST", "PUT", "PATCH", "DELETE") and response.status_code < 500:
            try:
                data_volume.commit()
            except Exception:
                pass
        return response

    return fastapi_app
