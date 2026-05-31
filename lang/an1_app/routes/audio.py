import os
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import JSONResponse
from ..settings import settings

router = APIRouter()

@router.get("/audio_url")
def api_audio_url(file: str = Query(..., min_length=1)):
    """Generates a signed URL for GCS audio assets."""
    # This logic is heavy on GCP deps, so we'll wrap it in a try-block
    try:
        import google.auth
        from google.cloud import storage
        from datetime import timedelta

        bucket_name = os.environ.get("DAMA_AUDIO_GCS_BUCKET")
        if not bucket_name:
            raise HTTPException(status_code=400, detail="DAMA_AUDIO_GCS_BUCKET not set")

        # Simplified version of the signed URL logic
        credentials, project = google.auth.default()
        client = storage.Client(credentials=credentials)
        bucket = client.bucket(bucket_name)
        blob = bucket.blob(f"aud/{file}")

        url = blob.generate_signed_url(
            version="v4",
            expiration=timedelta(minutes=15),
            method="GET"
        )
        return {"url": url, "expires_in": 900}
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"GCS Signing failed: {e}")
