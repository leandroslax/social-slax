"""YouTube connection and upload lifecycle. Simulation only until credentials exist."""

from datetime import datetime, timedelta, timezone
from hashlib import sha256
from secrets import token_urlsafe

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..config import settings
from ..models import Audit, now
from ..instagram.vault import TokenVault
from . import provider
from .errors import YouTubeError
from .models import YouTubeConnection, YouTubeOAuthAttempt, YouTubeUpload

SCOPES = list(provider.SCOPES)


def enabled():
    return settings().environment in ("test", "development") and settings().youtube_enabled


def require():
    if not enabled():
        raise YouTubeError("youtube_disabled")


def _audit(db, user, action, target=None, details=None):
    db.add(Audit(actor_id=user.id if user else None, action=action, target_id=target, details=details or {}))


def _vault():
    try:
        return TokenVault.from_file(settings().youtube_vault_key_file)
    except Exception:
        raise YouTubeError("vault_key_missing_or_insecure") from None


def _connection(db):
    return db.scalar(select(YouTubeConnection))


def serialize_connection(row):
    return {
        "status": row.status if row else "not_configured",
        "channel": row.channel_name if row else "",
        "handle": row.channel_handle if row else "",
        "scopes": list(row.scopes) if row else [],
        "expires_at": row.expires_at.isoformat() if row and row.expires_at else None,
        "mode": "mock",
        "official_api": False,
        "real": False,
        "publish_enabled": False,
    }


def status(db):
    row = _connection(db)
    uploads = db.scalar(select(func.count()).select_from(YouTubeUpload)) or 0
    return {
        "enabled": enabled(),
        "connection": serialize_connection(row),
        "channel_expected": {"name": "R4DAR", "handle": "@r4darbrasil"},
        "uploads": uploads,
        "quota": {
            "daily_units": settings().youtube_daily_quota,
            "upload_units": provider.UPLOAD_QUOTA_UNITS,
            "used_today": _used_today(db),
        },
        "real_publish_enabled": False,
    }


def _used_today(db):
    day = now().date()
    rows = db.scalars(select(YouTubeUpload).where(YouTubeUpload.state == "simulated_published"))
    return sum(provider.UPLOAD_QUOTA_UNITS for row in rows if row.updated_at.date() == day)


def begin(db, user):
    require()
    state = token_urlsafe(32)
    db.add(
        YouTubeOAuthAttempt(
            state_hash=sha256(state.encode()).hexdigest(),
            actor_id=user.id,
            expires_at=now() + timedelta(minutes=settings().youtube_oauth_minutes),
        )
    )
    _audit(db, user, "youtube.connection_started")
    db.commit()
    return {
        "state": state,
        "authorize_url": provider.authorize_url(state),
        "mode": "mock",
        "real": False,
        "expires_in_minutes": settings().youtube_oauth_minutes,
    }


def callback(db, user, state, code, channel_name="R4DAR", channel_handle="@r4darbrasil"):
    require()
    attempt = db.get(YouTubeOAuthAttempt, sha256(state.encode()).hexdigest())
    if not attempt or attempt.consumed or attempt.actor_id != user.id:
        raise YouTubeError("oauth_state_invalid")
    expires = attempt.expires_at
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)
    if expires <= now():
        raise YouTubeError("oauth_state_expired")
    attempt.consumed = True
    row = _connection(db)
    if not row:
        row = YouTubeConnection()
        db.add(row)
        db.flush()
    row.channel_name = channel_name
    row.channel_handle = channel_handle
    row.status = "connected"
    row.scopes = SCOPES
    row.expires_at = now() + timedelta(days=settings().youtube_token_days)
    row.updated_by = user.id
    row.token_ciphertext = _vault().seal(
        "mock-youtube-token-" + sha256((code + state).encode()).hexdigest()[:20],
        row.id,
        row.generation,
    )
    _audit(db, user, "youtube.connected", row.id, {"mode": "mock"})
    db.commit()
    return serialize_connection(row)


def disconnect(db, user):
    require()
    row = _connection(db)
    if not row:
        raise YouTubeError("connection_not_found")
    row.generation += 1
    row.status = "not_configured"
    row.token_ciphertext = None
    row.scopes = []
    row.channel_name = ""
    row.channel_handle = ""
    row.expires_at = None
    row.updated_by = user.id
    _audit(db, user, "youtube.disconnected", row.id)
    db.commit()
    return serialize_connection(row)


def _connected(db):
    row = _connection(db)
    if not row or row.status != "connected":
        raise YouTubeError("connection_required")
    return row


def prepare_upload(db, user, data):
    require()
    connection = _connected(db)
    if len(data.title) > 100:
        raise YouTubeError("title_exceeds_youtube_limit")
    if len(data.description) > 5000:
        raise YouTubeError("description_exceeds_youtube_limit")
    if _used_today(db) + provider.UPLOAD_QUOTA_UNITS > settings().youtube_daily_quota:
        raise YouTubeError("daily_quota_exceeded")
    existing = db.scalar(
        select(YouTubeUpload).where(
            YouTubeUpload.actor_id == user.id, YouTubeUpload.key == data.key
        )
    )
    if existing:
        return existing
    row = YouTubeUpload(
        actor_id=user.id,
        connection_id=connection.id,
        key=data.key,
        title=data.title,
        description=data.description,
        tags=data.tags,
        video_ref=data.video_ref,
        state="prepared",
    )
    db.add(row)
    db.flush()
    _audit(db, user, "youtube.upload_prepared", row.id, {"video_ref": row.video_ref})
    db.commit()
    return row


def _get(db, identifier):
    row = db.get(YouTubeUpload, identifier)
    if not row:
        raise YouTubeError("upload_not_found")
    return row


def dispatch(db, user, identifier):
    row = _get(db, identifier)
    if row.state != "prepared":
        raise YouTubeError("upload_not_prepared")
    outcome = provider.upload(row)
    row.state = outcome["state"]
    row.receipt = outcome["receipt"]
    row.attempts += 1
    _audit(db, user, "youtube.upload_simulated", row.id, {"quota_units": outcome["quota_units"]})
    db.commit()
    return row


def cancel(db, user, identifier):
    row = _get(db, identifier)
    if row.state != "prepared":
        raise YouTubeError("upload_not_prepared")
    row.state = "cancelled"
    _audit(db, user, "youtube.upload_cancelled", row.id)
    db.commit()
    return row


def serialize_upload(row):
    return {
        "id": row.id,
        "title": row.title,
        "description": row.description,
        "tags": row.tags,
        "video_ref": row.video_ref,
        "state": row.state,
        "attempts": row.attempts,
        "receipt": row.receipt,
        "published": False,
        "real": False,
        "private_until_audit": True,
        "quota_units": provider.UPLOAD_QUOTA_UNITS,
    }
