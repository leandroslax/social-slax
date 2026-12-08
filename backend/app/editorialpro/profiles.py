"""Versioned export constraints. Unknown platform limits block automatic selection."""

from datetime import datetime, timezone
from .youtube import BoundaryError

SHORTS = {
    "platform": "shorts",
    "max_seconds": 180,
    "width": 1080,
    "height": 1920,
    "video_codec": "h264",
    "audio_codec": "aac",
    "verified_on": "2026-11-18",
    "recheck_after": "2027-02-16",
    "source": "https://support.google.com/youtube/answer/15424877",
}


def automatic_profile(platform):
    if platform != "shorts":
        raise BoundaryError("automatic_platform_limits_not_homologated")
    if datetime.now(timezone.utc).date().isoformat() > SHORTS["recheck_after"]:
        raise BoundaryError("platform_profile_needs_revalidation")
    return {**SHORTS, "local_clip_cap_seconds": 60, "publication_enabled": False}
