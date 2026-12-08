"""Connections, OAuth mock, publication lifecycle and reconciliation.

Everything here is simulated: the token is a mock value sealed in the vault and
no network request is made. Real publication stays disabled by construction.
"""

from datetime import datetime, timedelta, timezone
from hashlib import sha256
from secrets import token_urlsafe
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import settings
from ..db import SessionLocal
from ..models import Audit, now
from ..instagram.vault import TokenVault
from . import providers
from .errors import SocialError
from .models import SocialConnection, SocialOAuthAttempt, SocialPublication

TZ = ZoneInfo("America/Sao_Paulo")
TERMINAL = {"simulated_published", "cancelled", "failed"}


def enabled():
    return settings().environment in ("test", "development") and settings().social_enabled


def require():
    if not enabled():
        raise SocialError("social_disabled")


def _audit(db, user, action, target, details=None):
    db.add(
        Audit(
            actor_id=user.id if user else None,
            action=action,
            target_id=target,
            details=details or {},
        )
    )


def _vault():
    try:
        return TokenVault.from_file(settings().social_vault_key_file)
    except Exception:
        raise SocialError("vault_key_missing_or_insecure") from None


def _pending(db, platform):
    return db.scalar(
        select(SocialConnection).where(SocialConnection.platform == platform)
    )


def display_status(row):
    if not row:
        return "not_configured"
    if row.status == "connected" and row.expires_at:
        expires = row.expires_at
        if expires.tzinfo is None:
            expires = expires.replace(tzinfo=timezone.utc)
        if expires <= now():
            return "expired"
    return row.status


def connection_dict(platform, row):
    item = providers.network(platform)
    return {
        "platform": platform,
        "label": item.label,
        "status": display_status(row),
        "account": row.account_label if row else "",
        "scopes": list(row.scopes) if row else [],
        "expires_at": row.expires_at.isoformat() if row and row.expires_at else None,
        "last_error": row.last_error if row else None,
        "capabilities": item.public(),
        "real_publish_enabled": False,
        "official_api": False,
        "limitations": [
            "OAuth, permissões e publicação simulados",
            "API oficial não homologada",
            "Nenhum token real armazenado",
        ],
    }


def list_connections(db):
    rows = {row.platform: row for row in db.scalars(select(SocialConnection))}
    return [connection_dict(name, rows.get(name)) for name in providers.NETWORKS]


def begin(db, user, platform, redirect_uri):
    require()
    providers.network(platform)
    state = token_urlsafe(32)
    db.add(
        SocialOAuthAttempt(
            state_hash=sha256(state.encode()).hexdigest(),
            actor_id=user.id,
            platform=platform,
            expires_at=now()
            + timedelta(minutes=settings().social_oauth_minutes),
        )
    )
    _audit(db, user, "social.connection_started", None, {"platform": platform})
    db.commit()
    return {
        "platform": platform,
        "state": state,
        "authorize_url": providers.authorize_url(platform, state),
        "expires_in_minutes": settings().social_oauth_minutes,
        "mode": "mock",
        "real": False,
    }


def callback(db, user, platform, state, code, account_label):
    require()
    attempt = db.get(SocialOAuthAttempt, sha256(state.encode()).hexdigest())
    if not attempt or attempt.consumed or attempt.platform != platform:
        raise SocialError("oauth_state_invalid")
    expires = attempt.expires_at
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)
    if expires <= now() or attempt.actor_id != user.id:
        raise SocialError("oauth_state_expired")
    attempt.consumed = True

    row = _pending(db, platform) or SocialConnection(platform=platform, generation=1)
    if row.id is None:
        db.add(row)
        db.flush()
    item = providers.network(platform)
    row.account_label = account_label
    row.status = "connected"
    row.scopes = list(item.scopes)
    row.expires_at = now() + timedelta(days=settings().social_token_days)
    row.last_error = None
    row.updated_by = user.id
    row.token_ciphertext = _vault().seal(
        "mock-token-" + sha256((code + state).encode()).hexdigest()[:24],
        row.id,
        row.generation,
    )
    _audit(db, user, "social.connected", row.id, {"platform": platform, "mock": True})
    db.commit()
    return connection_dict(platform, row)


def disconnect(db, user, platform):
    require()
    row = _pending(db, platform)
    if not row:
        raise SocialError("connection_not_found")
    row.generation += 1
    row.status = "not_configured"
    row.token_ciphertext = None
    row.scopes = []
    row.account_label = ""
    row.expires_at = None
    row.last_error = None
    row.updated_by = user.id
    _audit(db, user, "social.disconnected", row.id, {"platform": platform})
    db.commit()
    return connection_dict(platform, row)


def _connected(db, platform):
    row = _pending(db, platform)
    if not row or display_status(row) != "connected":
        raise SocialError("connection_required")
    item = providers.network(platform)
    if not set(item.scopes) <= set(row.scopes or []):
        raise SocialError("insufficient_permission")
    return row


def _parse(moment):
    if not moment:
        return None
    value = datetime.fromisoformat(moment.replace("Z", "+00:00"))
    if value.tzinfo is None:
        value = value.replace(tzinfo=TZ)
    return value.astimezone(timezone.utc)


def serialize(row):
    return {
        "id": row.id,
        "platform": row.platform,
        "title": row.title,
        "caption": row.caption,
        "media_ref": row.media_ref,
        "rights": row.rights,
        "state": row.state,
        "scheduled_at": row.scheduled_at.isoformat() if row.scheduled_at else None,
        "attempts": row.attempts,
        "receipt": row.receipt,
        "error": row.error,
        "paid_calls": 0,
        "published": False,
        "real": False,
        "human_approval_required": True,
        "created_at": row.created_at.isoformat() if row.created_at else None,
    }


def create_publication(db, user, data):
    require()
    item = providers.network(data.platform)
    connection = _connected(db, data.platform)
    if data.rights == "third_party":
        raise SocialError("third_party_rights_blocked")
    if data.rights == "licensed" and len(data.rights_evidence) < 5:
        raise SocialError("rights_evidence_required")
    if len(data.caption) > item.max_caption:
        raise SocialError("caption_exceeds_platform_limit")
    if len(data.title) > item.max_title:
        raise SocialError("title_exceeds_platform_limit")
    if item.media == "video" and not data.media_ref.lower().endswith(
        (".mp4", ".mov")
    ):
        raise SocialError("video_media_required")

    existing = db.scalar(
        select(SocialPublication).where(
            SocialPublication.actor_id == user.id,
            SocialPublication.key == data.key,
        )
    )
    if existing:
        return existing

    scheduled = _parse(data.scheduled_at)
    if scheduled and scheduled <= now():
        raise SocialError("schedule_must_be_future")

    row = SocialPublication(
        actor_id=user.id,
        connection_id=connection.id,
        platform=data.platform,
        key=data.key,
        title=data.title,
        caption=data.caption,
        media_ref=data.media_ref,
        rights=data.rights,
        rights_evidence=data.rights_evidence,
        state="scheduled" if scheduled else "ready",
        scheduled_at=scheduled,
    )
    db.add(row)
    db.flush()
    _audit(
        db,
        user,
        "social.publication_created",
        row.id,
        {"platform": row.platform, "state": row.state, "mock": True},
    )
    db.commit()
    return row


def _get(db, identifier):
    row = db.get(SocialPublication, identifier)
    if not row:
        raise SocialError("publication_not_found")
    return row


def dispatch(db, user, identifier):
    row = _get(db, identifier)
    if row.state in TERMINAL:
        raise SocialError("publication_already_finished")
    if row.scheduled_at:
        due = row.scheduled_at
        if due.tzinfo is None:
            due = due.replace(tzinfo=timezone.utc)
        if due > now():
            raise SocialError("publication_not_due")
    outcome = providers.adapter(row.platform).publish(row)
    row.state = outcome["state"]
    row.receipt = outcome["receipt"]
    row.attempts += 1
    _audit(
        db,
        user,
        "social.publication_dispatched",
        row.id,
        {"platform": row.platform, "mock": True, "published": False},
    )
    db.commit()
    return row


def cancel(db, user, identifier):
    row = _get(db, identifier)
    if row.state in TERMINAL:
        raise SocialError("publication_already_finished")
    row.state = "cancelled"
    _audit(db, user, "social.publication_cancelled", row.id, {})
    db.commit()
    return row


def reconcile(db, user, identifier):
    row = _get(db, identifier)
    confirmed = row.state == "simulated_published" and bool(row.receipt)
    return {
        "id": row.id,
        "state": row.state,
        "confirmed_mock": confirmed,
        "receipt": row.receipt,
        "resend_allowed": False,
        "real": False,
        "note": (
            "Recibo simulado; não há confirmação remota real."
            if confirmed
            else "Sem recibo confirmado: não reenviar automaticamente."
        ),
    }


def tick(db):
    rows = list(
        db.scalars(
            select(SocialPublication).where(
                SocialPublication.state == "scheduled",
                SocialPublication.scheduled_at.is_not(None),
                SocialPublication.scheduled_at <= now(),
            )
        )
    )
    for row in rows:
        outcome = providers.adapter(row.platform).publish(row)
        row.state = outcome["state"]
        row.receipt = outcome["receipt"]
        row.attempts += 1
    if rows:
        db.commit()
    return {"dispatched": len(rows)}


def tick_job():
    if not enabled():
        return {"dispatched": 0, "disabled": True}
    with SessionLocal() as db:
        return tick(db)
