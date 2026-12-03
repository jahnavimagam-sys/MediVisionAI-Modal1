# MedVision AI — Deployment & Operations Guide

## Option A: Local Execution via Docker Compose

### Prerequisites
- Docker Engine 24+ and Docker Compose v2+
- 4GB+ RAM allocated to Docker

### 1. Configure Environment
```bash
cp .env.example .env
```
Edit `.env` if desired (e.g. provide `GEMINI_API_KEY` for live generative LLM reports, or leave blank to use the deterministic clinical engine).

### 2. Start Multi-Container Architecture
```bash
docker-compose up --build -d
```

### 3. Access Services
- **Web Application**: `http://localhost`
- **Backend Swagger API**: `http://localhost:8000/docs`
- **PostgreSQL Database**: `localhost:5432`

---

## Option B: Local Direct Execution (Without Docker)

### 1. Backend Setup
```bash
# Navigate to backend and create virtual environment
cd backend
python -m venv .venv
source .venv/bin/activate  # Or on Windows: .\.venv\Scripts\Activate.ps1

# Install requirements
pip install -r requirements.txt
pip install torch torchvision torchxrayvision opencv-python-headless

# Run database seeds & launch server
$env:PYTHONPATH="backend"
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

### 2. Frontend Setup
```bash
cd frontend
npm install
npm run dev
# Access frontend at http://localhost:5173
```

---

## Option C: Google Cloud Platform (GCP) Deployment

### 1. Cloud SQL PostgreSQL
Provision a Managed PostgreSQL 15 instance via GCP Cloud SQL with private service access to Cloud Run.

### 2. Google Cloud Storage (GCS)
Create a bucket for high-durability chest radiograph and report archiving:
```bash
gcloud storage buckets create gs://medvision-xrays-prod --location=us-central1
```

### 3. Deploy Backend to Cloud Run
```bash
chmod +x deployment/gcp/cloud_run_backend.sh
./deployment/gcp/cloud_run_backend.sh
```

### 4. Deploy Frontend to Cloud Run / Firebase
```bash
chmod +x deployment/gcp/cloud_run_frontend.sh
./deployment/gcp/cloud_run_frontend.sh
```
