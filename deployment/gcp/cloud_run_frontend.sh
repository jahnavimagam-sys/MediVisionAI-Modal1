#!/usr/bin/env bash
# Deploy MedVision AI Frontend to Google Cloud Run
set -euo pipefail

PROJECT_ID="${GCP_PROJECT_ID:-medvision-ai-prod}"
REGION="${GCP_REGION:-us-central1}"
SERVICE_NAME="medvision-frontend"
IMAGE_TAG="gcr.io/${PROJECT_ID}/${SERVICE_NAME}:latest"

echo "Building Frontend Container Image..."
gcloud builds submit --tag "${IMAGE_TAG}" --project "${PROJECT_ID}" -f frontend/Dockerfile ./frontend

echo "Deploying Frontend to Cloud Run..."
gcloud run deploy "${SERVICE_NAME}" \
    --image "${IMAGE_TAG}" \
    --platform managed \
    --region "${REGION}" \
    --project "${PROJECT_ID}" \
    --memory 512Mi \
    --cpu 1 \
    --allow-unauthenticated

echo "Frontend Deployment Completed Successfully."
