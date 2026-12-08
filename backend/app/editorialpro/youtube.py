"""Official read-only metadata. No audiovisual download, scraping or credentials in URLs."""

import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
import httpx
from ..config import settings


class BoundaryError(Exception):
    pass


def video_id(url):
    try:
        p = urlsplit(url)
        if (
            p.scheme != "https"
            or p.username
            or p.password
            or p.port not in (None, 443)
            or p.fragment
        ):
            raise ValueError()
        host = (p.hostname or "").lower()
        if host == "youtu.be":
            identifier = p.path.strip("/")
        elif host in ("youtube.com", "www.youtube.com", "m.youtube.com"):
            parts = p.path.strip("/").split("/")
            if parts == ["watch"]:
                ids = parse_qs(p.query).get("v", [])
                if len(ids) != 1:
                    raise ValueError()
                identifier = ids[0]
            elif len(parts) == 2 and parts[0] in ("live", "shorts", "embed"):
                identifier = parts[1]
            else:
                raise ValueError()
        else:
            raise ValueError()
        if not re.fullmatch(r"[A-Za-z0-9_-]{11}", identifier):
            raise ValueError()
        return identifier
    except (ValueError, TypeError):
        raise BoundaryError("invalid_youtube_url") from None


def credential():
    if not settings().pro_youtube_read_enabled:
        raise BoundaryError("youtube_read_not_authorized")
    path = Path(settings().pro_secret_dir) / "youtube_data_api_key"
    try:
        import os
        import stat

        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
        with os.fdopen(fd) as f:
            st = os.fstat(f.fileno())
            if (
                not stat.S_ISREG(st.st_mode)
                or st.st_mode & 0o077
                or not 10 <= st.st_size <= 512
            ):
                raise ValueError()
            key = f.read().strip()
            if not re.fullmatch(r"[A-Za-z0-9_-]{10,200}", key):
                raise ValueError()
            return key
    except (OSError, ValueError):
        raise BoundaryError("youtube_credential_missing_or_insecure") from None


def duration(value):
    m = re.fullmatch(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+(?:\.\d+)?)S)?", value or "")
    return (
        sum(float(v or 0) * factor for v, factor in zip(m.groups(), (3600, 60, 1)))
        if m
        else None
    )


def thumbnail(row):
    identifier = str(row.get("id", ""))
    if not re.fullmatch(r"[A-Za-z0-9_-]{11}", identifier):
        return None
    thumbs = row.get("snippet", {}).get("thumbnails", {})
    for size in ("high", "medium", "default"):
        value = thumbs.get(size, {}).get("url", "")
        try:
            p = urlsplit(value)
            if (p.scheme == "https" and p.hostname == "i.ytimg.com" and not p.username
                and not p.password and p.port is None and not p.query and not p.fragment
                and re.fullmatch(r"/vi/" + re.escape(identifier) + r"/[A-Za-z0-9_-]+\.jpg", p.path)):
                return value
        except (ValueError, TypeError):
            pass
    return None


def metadata(row):
    snippet = row.get("snippet", {})
    stats = row.get("statistics", {})
    live = row.get("liveStreamingDetails", {})
    details = row.get("contentDetails", {})
    state = snippet.get("liveBroadcastContent", "none")
    kind = (
        "live"
        if state == "live"
        else "upcoming"
        if state == "upcoming"
        else "archive"
        if live.get("actualEndTime")
        else "video"
    )

    def count(k):
        value = stats.get(k)
        return int(value) if str(value).isdigit() else None

    return {
        "id": row["id"],
        "url": "https://www.youtube.com/watch?v=" + row["id"],
        "title": str(snippet.get("title", ""))[:300],
        "thumbnail_url": thumbnail(row),
        "excerpt": str(snippet.get("description", ""))[:500],
        "author": str(snippet.get("channelTitle", ""))[:160],
        "publisher": snippet.get("channelId", ""),
        "published_at": snippet.get("publishedAt"),
        "kind": kind,
        "duration": duration(details.get("duration")),
        "language": snippet.get("defaultAudioLanguage")
        or snippet.get("defaultLanguage"),
        "metrics": {
            "views": count("viewCount"),
            "likes": count("likeCount"),
            "comments": count("commentCount"),
        },
        "reported_license": row.get("status", {}).get("license"),
        "embedding_allowed": row.get("status", {}).get("embeddable"),
        "visibility": row.get("status", {}).get("privacyStatus"),
        "rights": "not_granted",
        "media_access": "authorized_upload_required",
        "captions_available": details.get("caption") == "true",
        "origin": "youtube_api",
        "retrieved_at": datetime.now(timezone.utc).isoformat(),
    }


class YouTubeReader:
    def __init__(self, key, reserve, transport=None):
        self.key = key
        self.reserve = reserve
        self.transport = transport

    def get(self, resource, params):
        if resource not in ("search", "videos", "playlistItems"):
            raise BoundaryError("youtube_resource_not_allowed")
        self.reserve(resource)
        try:
            with httpx.Client(
                base_url="https://www.googleapis.com/youtube/v3/",
                timeout=httpx.Timeout(12, connect=3),
                follow_redirects=False,
                trust_env=False,
                transport=self.transport,
            ) as c:
                with c.stream(
                    "GET", resource, params=params, headers={"X-Goog-Api-Key": self.key}
                ) as r:
                    if r.status_code != 200:
                        raise BoundaryError(
                            "youtube_quota_or_permission"
                            if r.status_code in (401, 403, 429)
                            else "youtube_upstream_unavailable"
                        )
                    body = b""
                    for part in r.iter_bytes():
                        body += part
                        if len(body) > 1_000_000:
                            raise BoundaryError("youtube_response_too_large")
                    import json

                    data = json.loads(body)
                    if (
                        not isinstance(data.get("items"), list)
                        or len(data["items"]) > 50
                    ):
                        raise BoundaryError("youtube_invalid_response")
                    return data["items"]
        except (httpx.HTTPError, ValueError, KeyError):
            raise BoundaryError("youtube_upstream_unavailable") from None

    def search(self, query, options, language="pt", region="BR"):
        if options.get("url"):
            ids = [video_id(options["url"])]
        elif options.get("playlist_id"):
            items = self.get(
                "playlistItems",
                {
                    "part": "contentDetails",
                    "playlistId": options["playlist_id"],
                    "maxResults": 20,
                },
            )
            ids = [x.get("contentDetails", {}).get("videoId", "") for x in items]
        else:
            params = {
                "part": "snippet",
                "q": query,
                "type": "video",
                "maxResults": 20,
                "relevanceLanguage": language,
                "regionCode": region,
                "order": options.get("order", "relevance"),
            }
            if options.get("channel_id"):
                params["channelId"] = options["channel_id"]
            if options.get("published_after"):
                params["publishedAfter"] = options["published_after"]
            kind = options.get("kind", "all")
            if kind in ("live", "completed", "upcoming"):
                params["eventType"] = kind
            dur = "long" if kind == "long" else options.get("duration", "any")
            if dur != "any":
                params["videoDuration"] = dur
            ids = [
                x.get("id", {}).get("videoId", "") for x in self.get("search", params)
            ]
        ids = list(
            dict.fromkeys(x for x in ids if re.fullmatch(r"[A-Za-z0-9_-]{11}", x))
        )[:20]
        if not ids:
            return []
        return [
            metadata(row)
            for row in self.get(
                "videos",
                {
                    "part": "snippet,contentDetails,statistics,liveStreamingDetails,status",
                    "id": ",".join(ids),
                    "maxResults": 20,
                },
            )
            if re.fullmatch(r"[A-Za-z0-9_-]{11}", str(row.get("id", "")))
        ]
