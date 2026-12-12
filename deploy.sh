#!/usr/bin/env bash
# Deploys the Release Watch function and its daily Cloud Scheduler trigger.
set -euo pipefail
cd "$(dirname "$0")"

PROJECT=weekly-cool-stuff
REGION=europe-west1
FUNCTION=release-watch
JOB=release-watch-daily
SCHEDULE="7 8 * * *"          # every day at 08:07
TIMEZONE=Europe/Lisbon

echo "🚀 Deploying $FUNCTION..."
gcloud functions deploy "$FUNCTION" \
  --project="$PROJECT" \
  --gen2 \
  --region="$REGION" \
  --runtime=python312 \
  --source=./src \
  --entry-point=release_watch \
  --trigger-http \
  --no-allow-unauthenticated \
  --memory=512Mi \
  --timeout=540s \
  --env-vars-file=./src/.env.yaml

URL=$(gcloud functions describe "$FUNCTION" --project="$PROJECT" --region="$REGION" --gen2 \
  --format='value(serviceConfig.uri)')
PROJECT_NUMBER=$(gcloud projects describe "$PROJECT" --format='value(projectNumber)')
INVOKER="${PROJECT_NUMBER}-compute@developer.gserviceaccount.com"

echo "🔐 Allowing the scheduler identity to invoke the function..."
gcloud functions add-invoker-policy-binding "$FUNCTION" \
  --project="$PROJECT" --region="$REGION" \
  --member="serviceAccount:$INVOKER" >/dev/null

echo "⏰ Scheduling $JOB ($SCHEDULE $TIMEZONE)..."
ACTION=create
gcloud scheduler jobs describe "$JOB" --project="$PROJECT" --location="$REGION" >/dev/null 2>&1 && ACTION=update
gcloud scheduler jobs "$ACTION" http "$JOB" \
  --project="$PROJECT" \
  --location="$REGION" \
  --schedule="$SCHEDULE" \
  --time-zone="$TIMEZONE" \
  --uri="$URL" \
  --http-method=POST \
  --attempt-deadline=540s \
  --oidc-service-account-email="$INVOKER" \
  --oidc-token-audience="$URL"

echo "✅ Done. Trigger a run now with:"
echo "   gcloud scheduler jobs run $JOB --project=$PROJECT --location=$REGION"
