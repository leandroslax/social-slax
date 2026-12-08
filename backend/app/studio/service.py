from pathlib import Path
from sqlalchemy import select
from ..config import settings
from ..models import Brief
from ..intelligence.models import Trend
from ..intelligence.service import article_dict, evidence, fingerprint, utc
from .models import Script, VideoJob, VideoDecision


def snapshot(db, trend_id):
    rows = evidence(db, trend_id)
    return [
        {
            **article_dict(a, s),
            "published_at": utc(a.published_at).isoformat() if a.published_at else None,
            "retrieved_at": utc(a.retrieved_at).isoformat(),
        }
        for a, s in rows
    ]


def source_verified(db, production):
    trend = db.get(Trend, production.trend_id)
    if (
        not trend
        or fingerprint(evidence(db, trend.id)) != production.source_fingerprint
    ):
        return False
    if trend.verification == "contradictory":
        return False
    if (
        trend.verification == "confirmed"
        and trend.reviewed_by
        and trend.review_fingerprint == production.source_fingerprint
    ):
        return True
    brief = db.get(Brief, trend.brief_id) if trend.brief_id else None
    latest_evidence = max(
        (utc(a.retrieved_at) for a, _ in evidence(db, trend.id)), default=None
    )
    return bool(
        brief
        and brief.status == "approved"
        and brief.verified_by
        and brief.reviewed_by
        and latest_evidence
        and utc(brief.updated_at) >= latest_evidence
        and set(brief.sources) >= {i["url"] for i in production.source_snapshot}
    )


def brief_draft(db, production):
    trend = db.get(Trend, production.trend_id)
    brief = db.get(Brief, trend.brief_id) if trend and trend.brief_id else None
    if not brief:
        raise LookupError("linked_brief_not_found")
    rows = evidence(db, trend.id)
    latest = max((utc(a.retrieved_at) for a, _ in rows), default=None)
    if not (
        brief.status == "approved" and brief.verified_by and brief.reviewed_by
        and source_verified(db, production)
        and fingerprint(rows) == production.source_fingerprint
        and latest and utc(brief.updated_at) >= latest
        and set(brief.sources) >= {s["url"] for s in production.source_snapshot}
    ):
        raise ValueError("brief_review_required")
    return {
        "brief_id": brief.id, "version": brief.version, "status": brief.status,
        "production_version": production.version,
        "title": brief.title, "narration": brief.summary,
    }


def safe_file(relative):
    root = Path(settings().media_root).resolve()
    candidate = (root / relative).resolve()
    if not candidate.is_relative_to(root / "artifacts") or not candidate.is_file():
        raise ValueError("file_unavailable")
    return candidate


def script_dict(script):
    return {
        "id": script.id,
        "origin": script.origin,
        "content": script.content,
        "duration_seconds": script.duration_seconds,
        "watermark": script.watermark,
        "music_enabled": script.music_enabled,
        "model": script.model,
        "prompt_tokens": script.prompt_tokens,
        "completion_tokens": script.completion_tokens,
        "inference_ms": script.inference_ms,
        "created_at": utc(script.created_at),
    }


def job_dict(job):
    return {
        "id": job.id,
        "kind": job.kind,
        "state": job.state,
        "attempts": job.attempts,
        "error": job.error,
        "metrics": job.metrics,
        "created_at": utc(job.created_at),
        "finished_at": utc(job.finished_at),
        "available_files": list(job.files),
        "script_id": job.script_id,
    }


def production_dict(db, production, detailed=False):
    trend = db.get(Trend, production.trend_id)
    script = db.get(Script, production.script_id) if production.script_id else None
    result = {
        "id": production.id,
        "trend_id": production.trend_id,
        "linked_brief_id": trend.brief_id if trend else None,
        "state": production.state,
        "version": production.version,
        "title": script.content["title"] if script else trend.title,
        "source_verified": source_verified(db, production),
        "source_fingerprint": production.source_fingerprint,
        "last_error": production.last_error,
        "script": script_dict(script) if script else None,
        "artifact_job_id": production.artifact_job_id,
        "created_at": utc(production.created_at),
    }
    if detailed:
        result["sources"] = production.source_snapshot
        result["scripts"] = [
            script_dict(s)
            for s in db.scalars(
                select(Script)
                .where(Script.production_id == production.id)
                .order_by(Script.created_at.desc())
            )
        ]
        result["jobs"] = [
            job_dict(j)
            for j in db.scalars(
                select(VideoJob)
                .where(VideoJob.production_id == production.id)
                .order_by(VideoJob.created_at.desc())
                .limit(30)
            )
        ]
        result["decisions"] = [
            {
                "action": d.action,
                "notes": d.notes,
                "created_at": utc(d.created_at),
                "script_id": d.script_id,
            }
            for d in db.scalars(
                select(VideoDecision)
                .where(VideoDecision.production_id == production.id)
                .order_by(VideoDecision.created_at.desc())
            )
        ]
    return result
