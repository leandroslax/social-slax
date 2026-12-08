"""Durable lifecycle for external video generation. Simulation only in 3.9."""

import json
from pathlib import Path
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..config import settings
from ..db import SessionLocal
from ..models import Audit, now
from . import providers
from .errors import VideoAPIError
from .models import VideoAPIGeneration

TZ = ZoneInfo("America/Sao_Paulo")
TERMINAL = {"ready", "failed", "cancelled"}


def enabled():
    return (
        settings().environment in ("test", "development")
        and settings().videoapi_enabled
    )


def require():
    if not enabled():
        raise VideoAPIError("videoapi_disabled")


def _audit(db, user, action, target, details=None):
    db.add(
        Audit(
            actor_id=user.id if user else None,
            action=action,
            target_id=target,
            details=details or {},
        )
    )


def _today():
    return now().astimezone(TZ).date().isoformat()


def _store(row):
    """Persist the (simulated) result metadata. Real adapters would download media."""
    folder = Path(settings().videoapi_root) / "metadata"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{row.id}.json"
    path.write_text(
        json.dumps(
            {
                "id": row.id,
                "provider": row.provider,
                "simulated": row.provider.startswith("simulated-"),
                "external_id": row.external_id,
                "sha256": (row.result.get("asset") or {}).get("sha256"),
                "human_approval_required": True,
                "published": False,
            },
            ensure_ascii=False,
        )
    )
    return str(path)


def record_cost(db, user, row, actual_micro_usd, source):
    if row.status != "ready":
        raise VideoAPIError("generation_not_ready")
    if source not in ("provider_reported", "manual"):
        raise VideoAPIError("invalid_cost_source")
    if actual_micro_usd < 0 or actual_micro_usd > 100_000_000:
        raise VideoAPIError("invalid_actual_cost")
    row.actual_micro_usd = actual_micro_usd
    row.cost_source = source
    _audit(db, user, "videoapi.cost_recorded", row.id, {"source": source})
    db.commit()
    return row


def review(db, user, row, action, notes):
    if row.status != "ready":
        raise VideoAPIError("generation_not_ready")
    if action not in ("approve", "reject"):
        raise VideoAPIError("invalid_review_action")
    if len(notes) < 10:
        raise VideoAPIError("review_notes_required")
    row.review_state = "approved" if action == "approve" else "rejected"
    row.reviewed_by = user.id
    row.reviewed_at = now()
    row.review_notes = notes
    _audit(db, user, f"videoapi.review_{row.review_state}", row.id, {})
    db.commit()
    return row


def serialize(row):
    return {
        "id": row.id,
        "provider": row.provider,
        "status": row.status,
        "duration": row.duration,
        "aspect": row.aspect,
        "rights": row.rights,
        "script_id": row.script_id,
        "estimate_micro_usd": row.estimate_micro_usd,
        "external_id": row.external_id,
        "attempts": row.attempts,
        "polls": row.polls,
        "error": row.error,
        "result": row.result,
        "actual_micro_usd": row.actual_micro_usd,
        "cost_source": row.cost_source,
        "review_state": row.review_state,
        "publication_allowed": bool(
            row.status == "ready" and row.review_state == "approved"
        ),
        "day": row.day,
        "created_at": row.created_at.isoformat() if row.created_at else None,
        "paid_calls": 0,
        "simulated": row.provider.startswith("simulated-"),
        "human_approval_required": True,
        "publish_enabled": False,
    }


def create(db, user, data):
    require()
    item = providers.spec(data.provider)
    if not item.available:
        raise VideoAPIError("provider_unavailable")
    if data.rights == "third_party":
        raise VideoAPIError("third_party_rights_blocked")
    if data.rights == "licensed" and len(data.rights_evidence) < 5:
        raise VideoAPIError("rights_evidence_required")
    if data.duration > item.max_seconds:
        raise VideoAPIError("duration_not_supported")
    if data.aspect not in item.aspects:
        raise VideoAPIError("aspect_not_supported")

    existing = db.scalar(
        select(VideoAPIGeneration).where(
            VideoAPIGeneration.actor_id == user.id,
            VideoAPIGeneration.key == data.key,
        )
    )
    if existing:
        return existing

    day = _today()
    total = db.scalar(
        select(func.count())
        .select_from(VideoAPIGeneration)
        .where(VideoAPIGeneration.day == day)
    )
    if total >= settings().videoapi_daily_limit:
        raise VideoAPIError("daily_limit_reached")

    estimate = item.estimate_micro_usd_per_second * data.duration
    if estimate > settings().videoapi_max_generation_micro_usd:
        raise VideoAPIError("generation_budget_exceeded")
    if item.billable:
        budget = settings().videoapi_monthly_budget_micro_usd
        if budget <= 0:
            raise VideoAPIError("provider_budget_not_authorized")
        spent = db.scalar(
            select(func.coalesce(func.sum(VideoAPIGeneration.estimate_micro_usd), 0))
            .where(VideoAPIGeneration.day.like(day[:7] + "%"))
        )
        if spent + estimate > budget:
            raise VideoAPIError("monthly_budget_exceeded")

    row = VideoAPIGeneration(
        actor_id=user.id,
        provider=data.provider,
        key=data.key,
        day=day,
        status="queued",
        prompt=data.prompt,
        duration=data.duration,
        aspect=data.aspect,
        rights=data.rights,
        rights_evidence=data.rights_evidence,
        script_id=data.script_id,
        request=data.model_dump(),
        estimate_micro_usd=estimate,
    )
    db.add(row)
    db.flush()
    _audit(
        db,
        user,
        "videoapi.generation_created",
        row.id,
        {"provider": row.provider, "duration": row.duration, "rights": row.rights},
    )
    db.commit()
    return submit(db, row)


def submit(db, row):
    if row.status != "queued":
        return row
    adapter = providers.provider(row.provider)
    row.external_id = adapter.submit(row.request)
    row.status = "submitted"
    _audit(db, None, "videoapi.generation_submitted", row.id, {"external_id": row.external_id})
    db.commit()
    return row


def poll(db, row):
    if row.status not in ("submitted", "processing"):
        raise VideoAPIError("generation_not_pollable")
    adapter = providers.provider(row.provider)
    row.polls += 1
    outcome = adapter.poll(row, settings().videoapi_simulate)
    if outcome["status"] == "ready":
        row.status = "ready"
        row.result = outcome | {"stored": _store(row)}
        _audit(db, None, "videoapi.generation_ready", row.id, {"polls": row.polls})
    elif outcome["status"] == "failed":
        row.status = "failed"
        row.error = outcome.get("code", "provider_failed")
        _audit(db, None, "videoapi.generation_failed", row.id, {"code": row.error})
    else:
        row.status = "processing"
    db.commit()
    return row


def cancel(db, user, row):
    if row.status in TERMINAL:
        raise VideoAPIError("generation_already_finished")
    item = providers.spec(row.provider)
    if not item.supports_cancel:
        raise VideoAPIError("cancel_not_supported")
    row.status = "cancelled"
    _audit(db, user, "videoapi.generation_cancelled", row.id, {})
    db.commit()
    return row


def retry(db, user, row):
    if row.status != "failed":
        raise VideoAPIError("retry_requires_failed_generation")
    item = providers.spec(row.provider)
    if not item.supports_retry:
        raise VideoAPIError("retry_not_supported")
    if row.attempts >= settings().videoapi_max_attempts:
        raise VideoAPIError("retry_limit_reached")
    row.attempts += 1
    row.status = "queued"
    row.error = None
    row.polls = 0
    row.result = {}
    row.external_id = None
    _audit(db, user, "videoapi.generation_retried", row.id, {"attempt": row.attempts})
    db.commit()
    return submit(db, row)


def tick(db):
    rows = list(
        db.scalars(
            select(VideoAPIGeneration)
            .where(VideoAPIGeneration.status.in_(("submitted", "processing")))
            .order_by(VideoAPIGeneration.created_at)
            .limit(50)
        )
    )
    done = failed = 0
    for row in rows:
        poll(db, row)
        if row.status == "ready":
            done += 1
        elif row.status == "failed":
            failed += 1
    return {"polled": len(rows), "ready": done, "failed": failed}


def tick_job():
    if not enabled():
        return {"polled": 0, "ready": 0, "failed": 0, "disabled": True}
    with SessionLocal() as db:
        return tick(db)
