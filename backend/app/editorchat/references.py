"""User requested reference consultation, never video download or site execution."""

import hashlib
import re
from html.parser import HTMLParser
from urllib.parse import parse_qsl
from ..intelligence.fetch import FetchError, fetch, robots_policy, validate_url

PLATFORMS = (
    "youtube.com",
    "youtu.be",
    "instagram.com",
    "facebook.com",
    "tiktok.com",
    "x.com",
    "twitter.com",
)


def checked_url(value):
    parsed, host = validate_url(value)
    if any(
        re.search(
            r"(?:token|secret|password|api.?key|signature|authorization)", k, re.I
        )
        for k, _ in parse_qsl(parsed.query)
    ):
        raise FetchError("sensitive_query_blocked")
    return host


class Text(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.skip = 0
        self.title = False
        self.titles = []
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag in (
            "script",
            "style",
            "noscript",
            "svg",
            "template",
            "nav",
            "footer",
            "header",
            "form",
        ):
            self.skip += 1
        if tag == "title":
            self.title = True

    def handle_endtag(self, tag):
        if tag in (
            "script",
            "style",
            "noscript",
            "svg",
            "template",
            "nav",
            "footer",
            "header",
            "form",
        ):
            self.skip = max(0, self.skip - 1)
        if tag == "title":
            self.title = False

    def handle_data(self, data):
        if not self.skip:
            (self.titles if self.title else self.parts).append(data)


def consult(url):
    host = checked_url(url)
    if any(host == p or host.endswith("." + p) for p in PLATFORMS):
        raise FetchError("official_connector_or_authorized_transcript_required")
    delay = robots_policy(url)
    if delay > 0:
        # Avoid scheduling hidden repeat requests or ignoring crawl policies.
        raise FetchError("source_requires_scheduled_access")
    document = fetch(url, max_bytes=262144, expected_host=host)
    if document.status != 200:
        raise FetchError("source_unavailable")
    mime = document.headers.get("content-type", "").split(";", 1)[0].strip().lower()
    if mime not in ("text/html", "text/plain", "application/xhtml+xml"):
        raise FetchError("unsupported_document_type")
    raw = document.body.decode("utf-8", errors="replace")
    parser = Text()
    if mime == "text/plain":
        title, text = host, raw
    else:
        parser.feed(raw)
        title, text = " ".join(parser.titles), " ".join(parser.parts)
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) < 40:
        raise FetchError("insufficient_public_text")
    return {
        "title": re.sub(r"\s+", " ", title).strip()[:180] or host,
        "excerpt": text[:1200],
        "sha256": hashlib.sha256(document.body).hexdigest(),
        "truncated": len(text) > 1200,
        "bytes_received": len(document.body),
    }
