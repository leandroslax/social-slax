"""Workspace-scoped orchestration. External writes and spending are never supported."""

import secrets
import time
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from sqlalchemy import select, update, func, delete
from sqlalchemy.exc import IntegrityError
from fastapi import HTTPException
from ..config import settings
from ..db import SessionLocal
from ..models import Audit, now, User
from .. import security
from ..intelligence.models import Article, Source, ResearchJob
from ..intelligence.service import utc
from .models import (
    Topic,
    Discovery,
    Observation,
    Job,
    BrandVersion,
    Transcript,
    Clip,
    Decision,
    Policy,
)
from .youtube import BoundaryError, YouTubeReader, credential
from . import scoring, media

AGENTS = [
    "Trend Research",
    "Content Verification",
    "Video Analysis",
    "Clip Director",
    "Brand Director",
    "Marketing Strategist",
    "Quality Assurance",
    "Publishing Coordinator",
]


def available():
    cfg = settings()
    return cfg.pro_evolution_enabled and (
        cfg.environment in ("test", "development")
        or (cfg.environment == "production" and cfg.pro_production_authorized)
    )


def require():
    if not available():
        raise HTTPException(409, "Evolução profissional desabilitada ou release não autorizado.")


def audit(db, user, action, target, details=None):
    db.add(
        Audit(
            actor_id=user.id,
            action="pro." + action,
            target_id=target,
            details=details or {},
        )
    )


def decision(db, job, agent, reason, evidence=None):
    db.add(Decision(job_id=job.id, agent=agent, reason=reason, evidence=evidence or {}))


def get(db, cls, identifier):
    row = db.get(cls, identifier)
    if not row:
        raise HTTPException(404, "Registro não encontrado neste ambiente.")
    return row


def enqueue(db, user, kind, key, payload):
    old = db.scalar(select(Job).where(Job.kind == kind, Job.key == key))
    if old:
        if old.payload != payload:
            raise HTTPException(409, "Chave já utilizada com outro conteúdo.")
        return old
    security.limited("pro-jobs:" + user.id, 20, 3600)
    row = Job(kind=kind, key=key, payload=payload, created_by=user.id)
    db.add(row)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        previous = db.scalar(select(Job).where(Job.kind == kind, Job.key == key))
        if previous and previous.payload == payload:
            return previous
        raise HTTPException(
            409, "Chave concorrente incompatível; nenhuma tarefa duplicada foi criada."
        ) from None
    audit(db, user, "job.queued", row.id, {"kind": kind})
    db.commit()
    return row


def observe(db, topic, provider, external, meta):
    row = db.scalar(
        select(Discovery).where(
            Discovery.topic_id == topic.id,
            Discovery.provider == provider,
            Discovery.external_id == external,
        )
    )
    if not row:
        row = Discovery(topic_id=topic.id, provider=provider, external_id=external)
        db.add(row)
        db.flush()
    row.metadata_json = meta
    row.observed_at = now()
    row.expires_at = now() + timedelta(days=29) if provider == "youtube" else None
    if provider == "youtube":
        db.add(Observation(discovery_id=row.id, metrics=meta["metrics"]))
    return row


def research(db, job, checkpoint):
    topic = get(db, Topic, job.payload["topic_id"])
    cfg = topic.config
    options = job.payload["search"]
    provider = options["provider"]
    rows = []
    if not topic.enabled:
        raise BoundaryError("topic_paused")
    if provider == "rss":
        if options.get("refresh_feeds"):
            from ..intelligence.tasks import collect

            legacy = ResearchJob(kind="collect", actor_id=job.created_by)
            db.add(legacy)
            db.commit()
            collect(legacy.id, checkpoint)
        stmt = (
            select(Article, Source)
            .join(Source, Source.id == Article.source_id)
            .order_by(Article.retrieved_at.desc())
            .limit(600)
        )
        if cfg["source_ids"]:
            stmt = stmt.where(Source.id.in_(cfg["source_ids"]))
        for article, source in db.execute(stmt):
            checkpoint()
            if (
                cfg["regions"]
                and source.region not in cfg["regions"]
                and "BR" not in cfg["regions"]
            ):
                continue
            if scoring.matches(
                article.title + " " + article.excerpt, cfg, options.get("query", "")
            ):
                meta = {
                    "id": article.id,
                    "title": article.title,
                    "excerpt": article.excerpt,
                    "url": article.url,
                    "author": source.name,
                    "publisher": source.publisher_group,
                    "published_at": article.published_at.isoformat()
                    if article.published_at
                    else None,
                    "origin": "rss",
                    "rights": "not_granted",
                    "media_access": "authorized_upload_required",
                    "metrics": {"views": None, "likes": None, "comments": None},
                    "article_id": article.id,
                    "source_id": source.id,
                    "verification": "unverified",
                }
                rows.append(observe(db, topic, "rss", article.url, meta).id)
    else:
        key = credential()  # Fail before reserving or performing any external call.

        def reserve(resource):
            checkpoint()
            midnight = (
                now()
                .astimezone(ZoneInfo("America/Los_Angeles"))
                .replace(hour=0, minute=0, second=0, microsecond=0)
                .astimezone(timezone.utc)
            )
            search = int(
                db.scalar(
                    select(func.coalesce(func.sum(Job.search_calls), 0)).where(
                        Job.created_at >= midnight
                    )
                )
                or 0
            )
            units = int(
                db.scalar(
                    select(func.coalesce(func.sum(Job.api_units), 0)).where(
                        Job.created_at >= midnight
                    )
                )
                or 0
            )
            if resource == "search":
                if search >= settings().pro_youtube_search_daily:
                    raise BoundaryError("youtube_search_quota_limit")
                job.search_calls += 1
            else:
                if units >= settings().pro_youtube_read_daily:
                    raise BoundaryError("youtube_read_quota_limit")
                job.api_units += 1
            db.commit()  # Reservation survives upstream errors. Current official quota uses distinct buckets.

        reader = YouTubeReader(key, reserve)
        result = reader.search(
            options.get("query") or topic.name,
            options,
            cfg["languages"][0],
            cfg["regions"][0],
        )
        min_views = int(options.get("min_views") or 0)
        min_likes = int(options.get("min_likes") or 0)
        result = sorted(
            [
                m for m in result
                if (m["metrics"].get("views") or 0) >= min_views
                and (m["metrics"].get("likes") or 0) >= min_likes
            ],
            key=lambda m: -(m["metrics"].get("views") or 0),
        )
        for meta in result:
            checkpoint()
            if options.get("url") or scoring.matches(
                meta["title"] + " " + meta["excerpt"], cfg, options.get("query", "")
            ):
                rows.append(observe(db, topic, "youtube", meta["id"], meta).id)
    decision(
        db,
        job,
        "Trend Research",
        "metadata_only_no_media_permission",
        {"provider": provider, "items": len(rows)},
    )
    decision(
        db,
        job,
        "Content Verification",
        "human_verification_required",
        {"source_ids": cfg["source_ids"]},
    )
    return {
        "discovery_ids": rows,
        "provider": provider,
        "paid_calls": 0,
        "media_downloads": 0,
        "verified": False,
    }


def candidates(db, transcript, targets):
    source, _ = media.source_guard(db, transcript.source_id)
    media.authorized_transcript(transcript, source)
    segments = transcript.segments
    result = []
    for target in sorted(set(targets)):
        proposals = []
        for i, first in enumerate(segments):
            if i and not __import__("re").search(
                r'[.!?…]["\x27”’]?$', segments[i - 1]["text"].strip()
            ):
                continue
            window = []
            for s in segments[i:]:
                if s["end"] - first["start"] > target + 0.05:
                    break
                window.append(s)
                if s["end"] - first["start"] >= target * 0.7 and __import__(
                    "re"
                ).search(r'[.!?…]["\x27”’]?$', s["text"].strip()):
                    proposals.append(
                        (
                            scoring.clip_score(window, target),
                            first["start"],
                            s["end"],
                            " ".join(x["text"] for x in window),
                        )
                    )
        for score, start, end, text in sorted(
            proposals, key=lambda x: x[0]["score"], reverse=True
        ):
            if any(
                max(0, min(end, c.end) - max(start, c.start))
                / max(end - start, c.end - c.start)
                > 0.7
                for c in result
            ):
                continue
            row = db.scalar(
                select(Clip).where(
                    Clip.transcript_id == transcript.id,
                    Clip.start == start,
                    Clip.end == end,
                )
            )
            if not row:
                row = Clip(
                    transcript_id=transcript.id,
                    start=start,
                    end=end,
                    text=text,
                    score=score,
                )
                db.add(row)
                db.flush()
            result.append(row)
            break
    db.add(
        Decision(
            agent="Clip Director",
            reason="sentence_boundaries_and_nonoverlap_heuristic",
            evidence={"transcript_id": transcript.id, "clips": [c.id for c in result]},
        )
    )
    db.commit()
    return result


def _unlock(key, token):
    from ..intelligence.tasks import unlock

    unlock(key, token)


def run_job(identifier):
    with SessionLocal() as inspect_db:
        inspected=inspect_db.get(Job,identifier)
        if inspected and inspected.kind=='publish_chat':
            from ..publishing.workflow import execute
            return execute(identifier)
    require()
    token = secrets.token_hex(24)
    lock = "pro:single-worker"
    if not security.cache.set(lock, token, nx=True, ex=90):
        return {"deferred": True}
    started = time.monotonic()
    try:
        with SessionLocal() as db:
            row = db.get(Job, identifier)
            if not row or row.state != "queued":
                return {"ignored": True}
            updated = db.execute(
                update(Job)
                .where(Job.id == identifier, Job.state == "queued", Job.attempts < 3)
                .values(
                    state="running",
                    attempts=Job.attempts + 1,
                    lease=now() + timedelta(seconds=90),
                )
            )
            db.commit()
            if not updated.rowcount:
                return {"ignored": True}
            db.refresh(row)
            attempt = row.attempts

            def checkpoint():
                db.commit()  # Release short writes before the independent lease/cancel check.
                with SessionLocal() as control:
                    fresh = control.get(Job, identifier)
                    if (
                        not fresh
                        or fresh.state != "running"
                        or fresh.attempts != attempt
                    ):
                        raise BoundaryError("job_cancelled_or_superseded")
                    user = control.get(User, fresh.created_by)
                    if (
                        not user
                        or not user.active
                        or user.role not in ("admin", "editor")
                    ):
                        raise BoundaryError("job_actor_revoked")
                    grant = fresh.payload.get("authorization")
                    if grant:
                        policy = control.get(Policy, grant["brand_id"])
                        if (
                            not policy
                            or policy.paused
                            or policy.mode == "manual"
                            or policy.version != grant["version"]
                            or not policy.authorization.get("expires_at")
                            or datetime.fromisoformat(
                                policy.authorization["expires_at"]
                            )
                            <= now()
                        ):
                            raise BoundaryError("automation_authorization_revoked")
                    if fresh.kind == "render" and user.role != "admin":
                        raise BoundaryError("render_permission_revoked")
                    if fresh.kind in ("analyze", "render"):
                        from ..reshare48.models import ReshareSource
                        from ..reshare48.service import rights_ok

                        current_source = control.get(
                            ReshareSource, fresh.payload["source_id"]
                        )
                        if (
                            not current_source
                            or current_source.rights_status != "confirmed"
                            or not rights_ok(current_source)[0]
                        ):
                            raise BoundaryError("media_authorization_revoked")
                        if fresh.kind == "render":
                            current_transcript = control.get(
                                Transcript, fresh.payload["transcript_id"]
                            )
                            if not current_transcript:
                                raise BoundaryError("transcript_unavailable")
                            media.authorized_transcript(
                                current_transcript,
                                current_source,
                                fresh.payload["platform"],
                            )
                    fresh.lease = now() + timedelta(seconds=90)
                    control.commit()
                with security.cache.pipeline() as pipe:
                    pipe.watch(lock)
                    if pipe.get(lock) != (token.encode()):
                        raise BoundaryError("job_lease_lost")
                    pipe.multi()
                    pipe.expire(lock, 90)
                    pipe.execute()
                if time.monotonic() - started > 540:
                    raise BoundaryError("job_timeout")

            try:
                checkpoint()
                if row.kind == "research":
                    result = research(db, row, checkpoint)
                elif row.kind == "link_import":
                    from ..reshare48.linkdownload import execute
                    result = execute(db, row, checkpoint)
                elif row.kind in ("analyze", "render"):
                    source, path = media.source_guard(db, row.payload["source_id"])
                    folder = media.root() / row.id
                    folder.mkdir(mode=0o700, exist_ok=True)
                    usage = sum(
                        p.stat().st_size for p in media.root().rglob("*") if p.is_file()
                    )
                    if usage + 96 * 1024 * 1024 > 512 * 1024 * 1024:
                        raise BoundaryError("workspace_media_quota")
                    with (media.root() / ".render.lock").open("a") as f:
                        try:
                            __import__("fcntl").flock(
                                f,
                                __import__("fcntl").LOCK_EX
                                | __import__("fcntl").LOCK_NB,
                            )
                        except BlockingIOError:
                            raise BoundaryError("render_busy") from None
                        if row.kind == "analyze":
                            result = media.signals(path, folder, checkpoint)
                            decision(
                                db,
                                row,
                                "Video Analysis",
                                "technical_signals_not_multimodal_semantics",
                                {"hash": source.sha256, "partial": result["partial"]},
                            )
                        else:
                            transcript = get(
                                db, Transcript, row.payload["transcript_id"]
                            )
                            media.authorized_transcript(
                                transcript, source, row.payload["platform"]
                            )
                            version = db.scalar(
                                select(BrandVersion).where(
                                    BrandVersion.brand_id == row.payload["brand_id"],
                                    BrandVersion.revision
                                    == row.payload["brand_revision"],
                                )
                            )
                            if not version:
                                raise BoundaryError("brand_version_not_found")
                            result = media.render(
                                path,
                                transcript,
                                {**version.config, "_brand_id": version.brand_id},
                                row.payload["start"],
                                row.payload["end"],
                                folder,
                                row.payload["preview"],
                                checkpoint,
                            )
                            db.expire_all()
                            media.source_guard(db, source.id)
                            media.authorized_transcript(
                                transcript, source, row.payload["platform"]
                            )
                            decision(
                                db,
                                row,
                                "Brand Director",
                                "immutable_brand_revision_applied",
                                {"revision": version.revision},
                            )
                            decision(
                                db,
                                row,
                                "Quality Assurance",
                                "decode_codec_dimensions_duration_checked",
                                result,
                            )
                            decision(
                                db,
                                row,
                                "Publishing Coordinator",
                                "human_review_required_no_publication",
                                {"published": False},
                            )
                else:
                    raise BoundaryError("unsupported_job_kind")
                checkpoint()
                db.refresh(row)
                if row.state == "running" and row.attempts == attempt:
                    row.result = {
                        **result,
                        "execution_ms": round((time.monotonic() - started) * 1000),
                        "paid_calls": 0,
                    }
                    row.state = "succeeded"
                    row.error = ""
                    row.lease = None
                db.commit()
            except Exception as exc:
                db.rollback()
                db.refresh(row)
                if row.state == "running" and row.attempts == attempt:
                    row.error = (
                        str(exc)
                        if isinstance(exc, BoundaryError)
                        else "local_processing_failed"
                    )
                    row.state = (
                        "blocked"
                        if row.error
                        in (
                            "youtube_read_not_authorized",
                            "youtube_credential_missing_or_insecure",
                            "asr_not_authorized",
                            "asr_not_installed",
                            "asr_model_unavailable",
                        )
                        else "failed"
                    )
                    row.lease = None
                    decision(
                        db,
                        row,
                        "Quality Assurance",
                        row.error,
                        {"exception_type": type(exc).__name__},
                    )
                    db.commit()
            return {"job_id": identifier, "state": row.state}
    finally:
        _unlock(lock, token)


def tick():
    if not available():
        return {"disabled": True}
    with SessionLocal() as db:
        expired = list(
            db.scalars(
                select(Discovery.id)
                .where(Discovery.provider == "youtube", Discovery.expires_at < now())
                .limit(100)
            )
        )
        if expired:
            db.execute(delete(Observation).where(Observation.discovery_id.in_(expired)))
            db.execute(delete(Discovery).where(Discovery.id.in_(expired)))
            db.commit()
        for job in db.scalars(
            select(Job).where(Job.state == "running", Job.lease < now()).limit(20)
        ):
            job.state = "queued" if job.attempts < 3 else "failed"
            job.error = "interrupted_job_recovered"
            job.lease = None
        # Policy permits discovery only. No autonomous media processing/publication/generation/spending.
        for topic in db.scalars(
            select(Topic)
            .where(Topic.enabled.is_(True))
            .order_by(Topic.created_at)
            .limit(20)
        ):
            if topic.next_run and utc(topic.next_run) > now():
                continue
            brand_id = topic.config.get("brand_id")
            policy = db.get(Policy, brand_id) if brand_id else None
            if (
                not policy
                or policy.paused
                or policy.mode == "manual"
                or "research" not in policy.authorization.get("steps", [])
            ):
                continue
            expiry = policy.authorization.get("expires_at")
            if not expiry or datetime.fromisoformat(expiry) <= now():
                continue
            user = db.get(User, policy.authorization.get("actor_id"))
            if not user or not user.active or user.role != "admin":
                continue
            key = (
                "auto:"
                + topic.id
                + ":"
                + str(
                    int(now().timestamp()) // (topic.config["frequency_minutes"] * 60)
                )
            )
            topic.next_run = now() + timedelta(
                minutes=topic.config["frequency_minutes"]
            )
            db.commit()
            from .contracts import Search

            enqueue(
                db,
                user,
                "research",
                key,
                {
                    "topic_id": topic.id,
                    "search": Search(key=key).model_dump(),
                    "authorization": {"brand_id": brand_id, "version": policy.version},
                },
            )
        db.commit()
        jobs = [
            j.id
            for j in db.scalars(
                select(Job)
                .where(Job.state == "queued")
                .order_by(Job.created_at)
                .limit(10)
            )
        ]
    from ..worker import celery

    for identifier in jobs:
        celery.send_task("slax.pro.execute", args=[identifier], queue="slax-video")
    return {"queued": len(jobs)}
