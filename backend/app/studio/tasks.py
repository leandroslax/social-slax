import secrets
from datetime import timedelta
from pathlib import Path
import shutil
from zoneinfo import ZoneInfo

from sqlalchemy import select
from .. import security
from ..config import settings
from ..db import SessionLocal
from ..models import Audit, EditorialSettings, now
from ..intelligence.qwen import QwenError, guard_resources
from ..intelligence.service import utc
from ..intelligence.tasks import unlock
from .ai import generate_script
from .models import Production, Script, VideoJob
from .render import RenderError, render
from .service import source_verified


def failed(job_id, code, metrics=None):
    with SessionLocal() as db:
        job = db.get(VideoJob, job_id)
        if job:
            job.state, job.error, job.finished_at = "failed", code, now()
            if metrics:
                job.metrics = metrics
            production = db.get(Production, job.production_id)
            production.state, production.last_error = "ERRO", code
            production.version += 1
            db.add(
                Audit(
                    actor_id=job.actor_id,
                    action="studio.failed",
                    target_id=production.id,
                    details={"job_id": job.id, "error": code},
                )
            )
            db.commit()


def defer(task, job_id, code):
    with SessionLocal() as db:
        job = db.get(VideoJob, job_id)
        if job:
            job.state, job.error, job.heartbeat_at = "queued", code, now()
            db.commit()
    if task.request.retries >= 30:
        failed(job_id, "capacity_wait_expired")
        return
    raise task.retry(countdown=60, max_retries=30)


def produce(task, job_id):
    token = secrets.token_hex(16)
    # Shared with radar inference: rendering and Social inference never overlap.
    if not security.cache.set("radar:qwen-lock", token, nx=True, ex=900):
        return defer(task, job_id, "waiting_capacity")
    try:
        try:
            guard_resources()
        except QwenError:
            return defer(task, job_id, "waiting_capacity")
        with SessionLocal() as db:
            job = db.scalar(
                select(VideoJob).where(VideoJob.id == job_id).with_for_update()
            )
            if not job or job.state not in ("queued", "running"):
                return
            if job.state == "running" and utc(job.heartbeat_at) > now() - timedelta(
                minutes=15
            ):
                db.rollback()
                return defer(task, job_id, "waiting_recovery")
            production = db.get(Production, job.production_id)
            job.state, job.error, job.heartbeat_at = "running", None, now()
            job.attempts += 1
            db.commit()
            try:
                if job.kind == "script":
                    day = (
                        now()
                        .astimezone(ZoneInfo("America/Sao_Paulo"))
                        .strftime("%Y-%m-%d")
                    )
                    security.limited(
                        "qwen-daily:" + day, settings().qwen_daily_calls, 86400
                    )
                    security.limited("qwen-hourly", 8, 3600)
                    content, model, tokens, duration = generate_script(
                        production.source_snapshot
                    )
                    script = Script(
                        production_id=production.id,
                        author_id=job.actor_id,
                        origin="qwen",
                        content=content,
                        duration_seconds=45,
                        watermark=db.get(EditorialSettings, 1).brand_name,
                        source_fingerprint=production.source_fingerprint,
                        source_snapshot=production.source_snapshot,
                        model=model,
                        prompt_tokens=tokens["prompt_tokens"],
                        completion_tokens=tokens["completion_tokens"],
                        inference_ms=duration,
                    )
                    db.add(script)
                    db.flush()
                    job.script_id, production.script_id, production.state = (
                        script.id,
                        script.id,
                        "ROTEIRO",
                    )
                    job.metrics = {"model": model, **tokens, "inference_ms": duration}
                else:
                    script = db.get(Script, job.script_id)
                    if not script or production.script_id != script.id:
                        raise RenderError("script_stale")
                    files, metrics = render(
                        production.id,
                        script.id,
                        job.id,
                        script.content,
                        script.duration_seconds,
                        script.watermark,
                        source_verified(db, production),
                        script.music_enabled,
                        db.get(EditorialSettings, 1).brand_name,
                        script.source_snapshot,
                        audio_only=job.kind == "audio",
                    )
                    job.files, job.metrics = files, metrics
                    production.artifact_job_id = job.id
                    production.state = "REVISAO" if job.kind == "render" else "ROTEIRO"
                production.version += 1
                production.last_error = None
                job.state, job.finished_at, job.heartbeat_at = "succeeded", now(), now()
                db.add(
                    Audit(
                        actor_id=job.actor_id,
                        action="studio." + job.kind + "_completed",
                        target_id=production.id,
                        details={"job_id": job.id, "script_id": job.script_id},
                    )
                )
                db.commit()
            except (QwenError, RenderError) as error:
                db.rollback()
                if (
                    str(error) in ("qwen_timeout", "qwen_unavailable")
                    and task.request.retries < 1
                ):
                    return defer(task, job_id, "qwen_retry")
                if str(error) == "storage_busy":
                    return defer(task, job_id, "waiting_storage")
                if str(error) == "host_busy":
                    return defer(task, job_id, "waiting_capacity")
                failed(job_id, str(error), getattr(error, "metrics", None))
            except Exception:
                db.rollback()
                failed(job_id, "production_failed")
    finally:
        unlock("radar:qwen-lock", token)


def maintenance():
    with SessionLocal() as db:
        active_ids = set()
        for job in db.scalars(
            select(VideoJob).where(VideoJob.state.in_(["running", "queued"]))
        ):
            if job.state == "running" and utc(job.heartbeat_at) < now() - timedelta(
                minutes=20
            ):
                failed(job.id, "worker_interrupted")
            else:
                active_ids.add(job.id)
    root = Path(settings().media_root) / "tmp"
    cutoff = now().timestamp() - settings().media_temp_hours * 3600
    if root.exists():
        for directory in root.iterdir():
            if (
                directory.is_dir()
                and not directory.is_symlink()
                and directory.name not in active_ids
                and directory.stat().st_mtime < cutoff
            ):
                shutil.rmtree(directory)  # Only expired temporary intermediates
                # artifacts/ is never touched.
