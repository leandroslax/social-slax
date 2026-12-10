"""Signed, expiring download links. Key derived from the app secret file."""
import base64
import hashlib
import hmac
import json
import time
from pathlib import Path

from .config import settings


def _key():
    path = Path(settings().postgres_password_file)
    try:
        raw = path.read_bytes()
    except OSError:
        raw = b"slax-download-fallback"
    return hashlib.sha256(raw + b"slax-download-v1").digest()


def _b64(raw):
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def _unb64(value):
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def make(kind, identifier, ttl=86400):
    payload = {"k": kind, "id": identifier, "exp": int(time.time()) + ttl}
    body = _b64(json.dumps(payload, separators=(",", ":")).encode())
    signature = _b64(hmac.new(_key(), body.encode(), hashlib.sha256).digest())
    return body + "." + signature, payload["exp"]


def verify(token):
    try:
        body, signature = token.split(".", 1)
        expected = _b64(hmac.new(_key(), body.encode(), hashlib.sha256).digest())
        if not hmac.compare_digest(signature, expected):
            return None
        payload = json.loads(_unb64(body))
        if payload.get("exp", 0) < time.time():
            return None
        return payload
    except Exception:
        return None
