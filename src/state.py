import json
from google.cloud import storage


def load_state(bucket_name, blob_name):
    """Returns the saved state dict, or None if this is the first run."""
    blob = storage.Client().bucket(bucket_name).blob(blob_name)
    if not blob.exists():
        return None
    return json.loads(blob.download_as_text())


def save_state(bucket_name, blob_name, state):
    blob = storage.Client().bucket(bucket_name).blob(blob_name)
    blob.upload_from_string(json.dumps(state, indent=2), content_type="application/json")
