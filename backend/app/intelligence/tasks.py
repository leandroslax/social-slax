import secrets
import time
from datetime import timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import select

from .. import security
from ..config import settings
from ..db import SessionLocal
from ..models import Audit, now
from .feeds import parse_feed
from .fetch import FetchError, fetch, robots_policy
from .models import Analysis, ResearchJob, Source
from .qwen import QwenError, generate
from .service import evidence, fingerprint, ingest, utc


def unlock(key, token):
    # WATCH keeps release atomic without requiring Redis Lua support in unit tests.
    import redis

    try:
        with security.cache.pipeline() as pipe:
            pipe.watch(key)
            current = pipe.get(key)
            if current and current.decode() == token:
                pipe.multi()
                pipe.delete(key)
                pipe.execute()
    except redis.RedisError:
        pass


def collect(job_id, checkpoint=lambda: None):
    token = secrets.token_hex(16)
    if not security.cache.set("radar:collect-lock", token, nx=True, ex=600):
        finish(job_id, "failed", "collection_busy", only_queued=True)
        return
    try:
        with SessionLocal() as db:
            job = db.get(ResearchJob, job_id)
            if not job or job.state != "queued":
                return
            checkpoint()
            job.state = "running"
            if job.details.get("automation_run_id"):
                job.details = {**job.details, "collection_lock_token": token}
            db.commit()
            details = {
                "created": 0,
                "duplicates": 0,
                "updated": 0,
                "stale": 0,
                "sources_ok": 0,
                "sources_failed": 0,
                "sources_skipped": 0,
            }
            started = time.monotonic()
            for source in db.scalars(
                select(Source)
                .where(Source.enabled.is_(True))
                .order_by(Source.last_attempt.asc().nullsfirst(), Source.id)
                .limit(6)
            ):
                checkpoint()
                db.refresh(job)
                if job.state != "running":
                    return
                if time.monotonic() - started > 180:
                    details["sources_skipped"] += 1
                    break
                if source.next_allowed and utc(source.next_allowed) > now():
                    details["sources_skipped"] += 1
                    continue
                source.last_attempt = now()
                source.next_allowed = now() + timedelta(minutes=source.interval_minutes)
                db.commit()
                try:
                    delay = robots_policy(source.feed_url)
                    source.next_allowed = max(
                        utc(source.next_allowed), now() + timedelta(seconds=delay)
                    )
                    if delay > 30:
                        raise FetchError("crawl_delay_exceeds_budget")
                    if delay:
                        time.sleep(delay)
                    headers = {}
                    if source.etag:
                        headers["If-None-Match"] = source.etag
                    if source.modified:
                        headers["If-Modified-Since"] = source.modified
                    checkpoint()
                    document = fetch(source.feed_url, headers=headers)
                    checkpoint()
                    db.refresh(job)
                    if job.state != "running":
                        return
                    if document.status == 200:
                        result = ingest(
                            db, source, parse_feed(document.body, source.feed_url)
                        )
                        for key, value in result.items():
                            details[key] += value
                        source.etag = document.headers.get("etag", "")[:300] or None
                        source.modified = (
                            document.headers.get("last-modified", "")[:200] or None
                        )
                    elif document.status != 304:
                        raise FetchError("feed_not_found")
                    source.last_success, source.last_error = now(), None
                    details["sources_ok"] += 1
                    db.commit()
                except FetchError as error:
                    db.rollback()
                    source = db.get(Source, source.id)
                    source.last_error = error.code
                    if error.retry_seconds:
                        source.next_allowed = max(
                            utc(source.next_allowed),
                            now() + timedelta(seconds=error.retry_seconds),
                        )
                    details["sources_failed"] += 1
                    db.commit()
            checkpoint()
            db.refresh(job)
            if job.state != "running":
                return
            job.state = (
                "partial"
                if details["sources_failed"] and details["sources_ok"]
                else "failed"
                if details["sources_failed"]
                else "succeeded"
            )
            job.details, job.finished_at = details, now()
            db.add(
                Audit(
                    actor_id=job.actor_id,
                    action="radar.collected",
                    target_id=job.id,
                    details=details,
                )
            )
            db.commit()
    except Exception:
        finish(job_id, "failed", "collection_failed")
    finally:
        unlock("radar:collect-lock", token)


def finish(job_id, state, error=None, only_queued=False):
    with SessionLocal() as db:
        job = db.get(ResearchJob, job_id)
        if job and job.state in (("queued",) if only_queued else ("queued", "running")):
            job.state, job.error, job.finished_at = state, error, now()
            db.commit()


def analyze(job_id):
    token = secrets.token_hex(16)
    if not security.cache.set("radar:qwen-lock", token, nx=True, ex=150):
        finish(job_id, "failed", "qwen_busy")
        return
    started = time.monotonic()
    try:
        with SessionLocal() as db:
            job = db.get(ResearchJob, job_id)
            if not job or job.state != "queued":
                return
            job.state = "running"
            db.commit()
            rows = evidence(db, job.trend_id)
            if not rows:
                finish(job_id, "failed", "evidence_missing")
                return
            fp = fingerprint(rows)
            cached = db.scalar(
                select(Analysis)
                .where(
                    Analysis.trend_id == job.trend_id,
                    Analysis.state == "succeeded",
                    Analysis.evidence_fingerprint == fp,
                )
                .order_by(Analysis.created_at.desc())
            )
            if cached:
                job.state, job.finished_at, job.details = (
                    "succeeded",
                    now(),
                    {"analysis_id": cached.id, "cached": True},
                )
                db.commit()
                return
            analysis = Analysis(
                trend_id=job.trend_id,
                job_id=job.id,
                state="running",
                evidence_ids=[a.id for a, _ in rows[:5]],
                evidence_fingerprint=fp,
            )
            db.add(analysis)
            db.commit()
            try:
                day = (
                    now().astimezone(ZoneInfo("America/Sao_Paulo")).strftime("%Y-%m-%d")
                )
                security.limited(
                    "qwen-daily:" + day, settings().qwen_daily_calls, 86400
                )
                security.limited("qwen-hourly", 8, 3600)
                result, model, usage, duration = generate(rows)
                (
                    analysis.state,
                    analysis.result,
                    analysis.model,
                    analysis.duration_ms,
                ) = "succeeded", result, model, duration
                analysis.prompt_tokens, analysis.completion_tokens = (
                    usage["prompt_tokens"],
                    usage["completion_tokens"],
                )
                job.state, job.details = (
                    "succeeded",
                    {"analysis_id": analysis.id, "cached": False},
                )
            except QwenError as error:
                analysis.state, analysis.error, job.state, job.error = (
                    "failed",
                    str(error),
                    "failed",
                    str(error),
                )
            except Exception:
                analysis.state, analysis.error, job.state, job.error = (
                    "failed",
                    "qwen_limit_or_failure",
                    "failed",
                    "qwen_limit_or_failure",
                )
            analysis.duration_ms = round((time.monotonic() - started) * 1000)
            job.finished_at = now()
            db.add(
                Audit(
                    actor_id=job.actor_id,
                    action="radar.analyzed",
                    target_id=job.trend_id,
                    details={
                        "analysis_id": analysis.id,
                        "state": analysis.state,
                        "duration_ms": analysis.duration_ms,
                    },
                )
            )
            db.commit()
    except Exception:
        finish(job_id, "failed", "analysis_failed")
    finally:
        unlock("radar:qwen-lock", token)


def scheduled_collection():
    with SessionLocal() as db:
        # Redis serializes work; stale broker jobs get an explicit terminal state.
        for job in db.scalars(
            select(ResearchJob).where(
                ResearchJob.state.in_(["queued", "running"]),
                ResearchJob.created_at < now() - timedelta(minutes=15),
            )
        ):
            job.state, job.error, job.finished_at = "failed", "job_expired", now()
        job = ResearchJob(kind="collect")
        db.add(job)
        db.commit()
        job_id = job.id
    collect(job_id)
