"""YouTube Data API v3 boundary: mock only, no network, no real endpoint call.

The real OAuth/upload endpoints and quota rules must be confirmed in the Google
Cloud Console and official docs before enabling a live adapter.
"""

from hashlib import sha256

SCOPES = ("https://www.googleapis.com/auth/youtube.upload",)
UPLOAD_QUOTA_UNITS = 1600
DAILY_QUOTA_UNITS = 10_000


def authorize_url(state):
    # Deliberately mock; the official consent URL is documented in phase46 docs.
    return f"https://mock.invalid/oauth/youtube?state={state}&scope={','.join(SCOPES)}"


def upload(upload):
    body = f"{upload.id}|{upload.video_ref}|{upload.title}"
    digest = sha256(body.encode()).hexdigest()
    return {
        "state": "simulated_published",
        "receipt": {
            "provider": "youtube",
            "external_id": "mock-yt-" + digest[:16],
            "fingerprint": digest,
            "mode": "mock",
            "real": False,
            "visibility": "private",
        },
        "published": False,
        "real": False,
        "quota_units": UPLOAD_QUOTA_UNITS,
    }
