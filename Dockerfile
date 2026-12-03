# Stage 1: Build React + Vite Frontend
FROM node:20-slim AS frontend-builder
WORKDIR /build/frontend
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# Stage 2: Full-Stack FastAPI + TorchXRayVision DenseNet-121 + Built Frontend
FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PORT=7860 \
    HOME=/home/user \
    PYTHONPATH=/app/backend:/app \
    FRONTEND_DIST_DIR=/app/frontend_dist \
    DEVICE=cpu \
    AI_MODEL_WEIGHTS=densenet121-res224-all \
    CORS_ORIGINS=*

RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1 \
    libglib2.0-0 \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user (UID 1000 required by Hugging Face Spaces and secure cloud runtimes)
RUN useradd -m -u 1000 user

WORKDIR /app

COPY backend/requirements.txt /app/backend/requirements.txt
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r /app/backend/requirements.txt && \
    pip install --no-cache-dir --extra-index-url https://download.pytorch.org/whl/cpu torch torchvision && \
    pip install --no-cache-dir torchxrayvision opencv-python-headless

COPY backend/app /app/backend/app
COPY backend/samples /app/backend/samples
COPY ml_models /app/ml_models
COPY samples /app/samples
COPY --from=frontend-builder /build/frontend/dist /app/frontend_dist

RUN mkdir -p /app/backend/uploads/xrays /app/backend/uploads/gradcam /app/backend/uploads/reports /home/user/.torchxrayvision && \
    chown -R user:user /app /home/user

USER user

# Pre-download pretrained DenseNet-121 weights during image build for fast runtime inference
RUN python -c "import torchxrayvision as xrv; xrv.models.DenseNet(weights='densenet121-res224-all'); print('DenseNet-121 weights cached successfully.')"

EXPOSE 7860

CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-7860}"]
