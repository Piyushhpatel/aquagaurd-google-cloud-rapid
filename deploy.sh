#!/usr/bin/env bash
# Deploy AquaGuard Streamlit UI to Google Cloud Run.
# Prerequisites: gcloud auth login, APIs enabled, secrets created (see README).
set -euo pipefail

PROJECT_ID="${GOOGLE_CLOUD_PROJECT:-$(gcloud config get-value project 2>/dev/null)}"
REGION="${GOOGLE_CLOUD_LOCATION:-us-central1}"
SERVICE_NAME="${SERVICE_NAME:-aquaguard}"
AGENT_DIR="$(cd "$(dirname "$0")" && pwd)"

if [[ -z "${PROJECT_ID}" || "${PROJECT_ID}" == "(unset)" ]]; then
  echo "Set GOOGLE_CLOUD_PROJECT or run: gcloud config set project YOUR_PROJECT_ID"
  exit 1
fi

echo "Project:  ${PROJECT_ID}"
echo "Region:   ${REGION}"
echo "Service:  ${SERVICE_NAME}"
echo "Source:   ${AGENT_DIR}"
echo ""

cd "${AGENT_DIR}"

gcloud run deploy "${SERVICE_NAME}" \
  --source . \
  --project="${PROJECT_ID}" \
  --region="${REGION}" \
  --allow-unauthenticated \
  --memory=2Gi \
  --cpu=2 \
  --timeout=300 \
  --min-instances=0 \
  --max-instances=5 \
  --port=8080 \
  --set-env-vars="GOOGLE_CLOUD_PROJECT=${PROJECT_ID},BIGQUERY_DATASET=google_sheets,ENABLE_FIVETRAN_MCP=true,FIVETRAN_ALLOW_WRITES=true,GOOGLE_GENAI_USE_VERTEXAI=0" \
  --set-secrets="GOOGLE_API_KEY=GOOGLE_API_KEY:latest,FIVETRAN_API_KEY=FIVETRAN_API_KEY:latest,FIVETRAN_API_SECRET=FIVETRAN_API_SECRET:latest"

echo ""
echo "Deployed. Public URL:"
gcloud run services describe "${SERVICE_NAME}" \
  --region="${REGION}" \
  --project="${PROJECT_ID}" \
  --format='value(status.url)'
