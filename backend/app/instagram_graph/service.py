"""Official Instagram Graph connector. Disabled unless explicitly configured."""
import json
from pathlib import Path

import httpx

from ..config import settings

GRAPH = "https://graph.facebook.com/v21.0"


def _read(path):
    try:
        return Path(path).read_text().strip() if path else ""
    except OSError:
        return ""


def status():
    cfg = settings()
    token = _read(cfg.instagram_token_file)
    configured = bool(cfg.instagram_graph_enabled and cfg.instagram_app_id and cfg.instagram_business_id and token)
    return {
        "enabled": cfg.instagram_graph_enabled,
        "configured": configured,
        "app_id_set": bool(cfg.instagram_app_id),
        "business_id_set": bool(cfg.instagram_business_id),
        "token_set": bool(token),
        "note": "Exige conta profissional, página vinculada, app Meta aprovado e permissões revisadas.",
    }


def _token():
    token = _read(settings().instagram_token_file)
    if not token:
        raise RuntimeError("instagram_token_missing")
    return token


def hashtag_search(theme, limit=20):
    cfg = settings()
    if not status()["configured"]:
        raise RuntimeError("instagram_not_configured")
    token = _token()
    with httpx.Client(timeout=httpx.Timeout(20, connect=10), trust_env=False) as client:
        found = client.get(
            GRAPH + "/ig_hashtag_search",
            params={"user_id": cfg.instagram_business_id, "q": theme, "access_token": token},
        )
        found.raise_for_status()
        hashtags = found.json().get("data", [])
        if not hashtags:
            return []
        hashtag_id = hashtags[0]["id"]
        media = client.get(
            GRAPH + "/" + hashtag_id + "/top_media",
            params={
                "user_id": cfg.instagram_business_id,
                "fields": "id,caption,media_type,media_url,permalink,like_count,comments_count,timestamp,username",
                "limit": limit,
                "access_token": token,
            },
        )
        media.raise_for_status()
    return [
        {
            "platform": "instagram",
            "url": row.get("permalink", ""),
            "author": row.get("username", ""),
            "caption": (row.get("caption") or "")[:2200],
            "likes": row.get("like_count"),
            "comments": row.get("comments_count"),
            "published_at": row.get("timestamp"),
            "media_type": row.get("media_type"),
        }
        for row in media.json().get("data", [])
        if row.get("permalink")
    ]
