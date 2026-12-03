#!/usr/bin/env bash
# Deploy MedVision AI Backend to Google Cloud Run
set -euo pipefail

PROJECT_ID="${GCP_PROJECT_ID:-medvision-ai-prod}"
REGION="${GCP_REGION:-us-central1}"
SERVICE_NAME="medvision-backend"
IMAGE_TAG="gcr.io/${PROJECT_ID}/${SERVICE_NAME}:latest"

echo "Building Backend Container Image for GCP Cloud Run..."
gcloud builds submit --tag "${IMAGE_TAG}" --project "${PROJECT_ID}" -f backend/Dockerfile .

echo "Deploying to Cloud Run..."
gcloud run deploy "${SERVICE_NAME}" \
    --image "${IMAGE_TAG}" \
    --platform managed \
    --region "${REGION}" \
    --project "${PROJECT_ID}" \
    --memory 4Gi \
    --cpu 2 \
    --min-instances 0 \
    --max-instances 10 \
    --timeout 300 \
    --set-env-vars "PROJECT_NAME=MedVision AI,DEVICE=cpu,AI_MODEL_WEIGHTS=densenet121-res224-all,USE_VERTEX_AI=true,GCP_PROJECT_ID=${PROJECT_ID},GCP_LOCATION=${REGION}" \
    --allow-unauthenticated

echo "Backend Deployment Completed Successfully."
