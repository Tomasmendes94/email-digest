import os

# Google Cloud Settings
PROJECT_ID = "weekly-cool-stuff"
# Gemini 3.x models are served from the global endpoint only
AI_LOCATION = "global"

# Tried in order; preview models get retired, so keep a stable fallback last.
AI_MODELS = [m.strip() for m in os.environ.get(
    "AI_MODELS", "gemini-3.1-pro-preview,gemini-3.5-flash").split(",") if m.strip()]

# User Settings
USER_EMAIL = "tomasmendes94@gmail.com"

# Google Cloud Storage
GCS_BUCKET = "weekly-cool-stuff-snapshots"
STATE_BLOB = "release_watch_state.json"

# Sources
MXCLI_REPO = "mendixlabs/mxcli"
DOCS_REPO = "mendix/docs"
DOCS_BRANCH = "development"
STUDIO_PRO_NOTES_PATH = "content/en/docs/releasenotes/studio-pro"
DOCS_SITE = "https://docs.mendix.com"

# Safety net: never put more than this many releases in one email
MAX_RELEASES_PER_EMAIL = 8

# Secrets (Loaded from Env Vars)
GMAIL_TOKEN_JSON = os.environ.get('GMAIL_TOKEN_JSON')
# Optional: raises the GitHub API limit from 60/h (shared Cloud Run egress IPs) to 5000/h
GITHUB_TOKEN = os.environ.get('GITHUB_TOKEN')
