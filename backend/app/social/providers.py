"""Per-network capability matrix and deterministic mock adapters.

No official API endpoint is called or invented. Every entry is marked
`official: False` until documentation, credentials and homologation exist.
"""

from dataclasses import dataclass
from hashlib import sha256
import json

from .errors import SocialError


@dataclass(frozen=True)
class Network:
    name: str
    label: str
    max_caption: int
    max_title: int
    media: str
    scopes: tuple[str, ...]
    official: bool
    reason: str

    def public(self):
        return {
            "platform": self.name,
            "label": self.label,
            "max_caption": self.max_caption,
            "max_title": self.max_title,
            "media": self.media,
            "scopes": list(self.scopes),
            "official": self.official,
            "reason": self.reason,
            "real_publish_enabled": False,
        }


_PENDING = "official_api_documentation_credentials_and_homologation_pending"

NETWORKS = {
    "instagram": Network(
        "instagram", "Instagram", 2200, 100, "video",
        ("instagram_business_basic", "instagram_business_content_publish"),
        False, _PENDING,
    ),
    "facebook": Network(
        "facebook", "Facebook", 63206, 200, "text_or_video",
        ("pages_manage_posts", "pages_read_engagement"),
        False, _PENDING,
    ),
    "tiktok": Network(
        "tiktok", "TikTok", 2200, 150, "video",
        ("video.publish", "video.upload"),
        False, _PENDING,
    ),
    "youtube": Network(
        "youtube", "YouTube Shorts", 5000, 100, "video",
        ("https://www.googleapis.com/auth/youtube.upload",),
        False, _PENDING,
    ),
    "x": Network(
        "x", "X", 280, 280, "text_or_video",
        ("tweet.write", "tweet.read"),
        False, _PENDING,
    ),
}


def network(platform):
    try:
        return NETWORKS[platform]
    except KeyError:
        raise SocialError("unknown_platform") from None


def catalog():
    return [item.public() for item in NETWORKS.values()]


class MockAdapter:
    """Deterministic adapter: no socket, no token, no publication."""

    def __init__(self, item):
        self.network = item

    def publish(self, publication):
        body = json.dumps(
            {
                "platform": self.network.name,
                "title": publication.title,
                "caption": publication.caption,
                "media": publication.media_ref,
            },
            sort_keys=True,
            ensure_ascii=False,
        )
        digest = sha256(body.encode("utf-8")).hexdigest()
        return {
            "state": "simulated_published",
            "receipt": {
                "provider": self.network.name,
                "external_id": "mock-" + digest[:16],
                "fingerprint": digest,
                "mode": "mock",
                "real": False,
            },
            "published": False,
            "real": False,
        }


def adapter(platform):
    return MockAdapter(network(platform))


def authorize_url(platform, state):
    item = network(platform)
    return (
        f"https://mock.invalid/oauth/{item.name}"
        f"?response_type=code&state={state}"
        f"&scope={','.join(item.scopes)}"
    )
