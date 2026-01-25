echo "🚀 Deploying Weekly Digest..."

gcloud functions deploy weekly-digest-function \
  --gen2 \
  --region=europe-west1 \
  --runtime=python311 \
  --source=./src \
  --entry-point=router_digest \
  --trigger-http \
  --env-vars-file ./src/.env.yaml \
  --allow-unauthenticated

echo "✅ Deployment Complete!"