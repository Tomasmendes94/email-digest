import os

# Google Cloud Settings
PROJECT_ID = "weekly-cool-stuff"
LOCATION = "europe-west1"

# User Settings
USER_EMAIL = "tomasmendes94@gmail.com"
HERMES_RECIPIENTS = "tomasmendes94@gmail.com,anacspereira98@gmail.com"

# Google Cloud Storage
GCS_BUCKET = "weekly-cool-stuff-snapshots"
HERMES_SNAPSHOT_BLOB = "hermes_snapshot.json"

# Secrets (Loaded from Env Vars)
GMAIL_TOKEN_JSON = os.environ.get('GMAIL_TOKEN_JSON')