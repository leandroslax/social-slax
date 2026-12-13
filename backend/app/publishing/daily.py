"""Daily republication of videos blocked by the YouTube quota, until 2028-01-01."""
from datetime import date, datetime, timezone

from sqlalchemy import or_, select

from ..db import SessionLocal
from ..editorialpro.models import Job

DAILY_LIMIT = 6
CUTOFF = date(2028, 1, 1)


def requeue_quota():
    now = datetime.now(timezone.utc)
    if now.date() >= CUTOFF:
        return {"stopped": True, "reason": "cutoff_2028"}
    due = []
    with SessionLocal() as db:
        rows = list(db.scalars(
            select(Job).where(
                Job.kind == "publish_chat",
                Job.state == "failed",
                or_(Job.error.ilike("%quota%"), Job.error == "publication_daily_limit", Job.error == "ambiguous_initialization_review_required", Job.error == "uploadLimitExceeded", Job.error.ilike("%uploadLimit%"), Job.error.ilike("upload_initialization_failed%")),
            ).order_by(Job.created_at).limit(DAILY_LIMIT)
        ))
        for job in rows:
            job.state = "queued"
            job.error = ""
            db.commit()
            due.append(job.id)
    if due:
        from ..worker import celery
        for identifier in due:
            celery.send_task("slax.publishing.execute", args=[identifier], queue="slax-video")
    return {"requeued": len(due)}


def publish_pool(limit=6):
    now = datetime.now(timezone.utc)
    if now.date() >= CUTOFF:
        return {"stopped": True}
    from ..localjobs.models import LocalJob
    from ..reshare48.models import ReshareSource
    from ..editorialpro.models import Job
    from ..longcuts.models import LongVideo
    with SessionLocal() as db:
        today = now.date()
        published_today = 0
        for job in db.scalars(select(Job).where(Job.kind == "publish_chat", Job.state == "succeeded")):
            receipt = (job.result or {}).get("receipt") or {}
            at = receipt.get("uploaded_at")
            if at and datetime.fromtimestamp(at, timezone.utc).date() == today:
                published_today += 1
        remaining = max(0, limit - published_today)
        pending = list(db.scalars(select(LocalJob).where(LocalJob.status == "uploaded", LocalJob.publish.is_(True)).order_by(LocalJob.created_at).limit(200)))
        due = []
        for item in pending:
            if len(due) >= remaining:
                break
            if db.scalar(select(Job).where(Job.key == "local:" + item.id)):
                continue
            video = db.get(LongVideo, item.video_id) if item.video_id else None
            if not video:
                continue
            source = ReshareSource(title=(video.title or "Vídeo")[:200], origin="local", path=video.path, author="R4DAR",
                                   rights_class="third_party_unauthorized", rights_status="confirmed", mode="real",
                                   duration=video.duration, width=video.width, height=video.height, bytes=video.size,
                                   created_by=item.created_by)
            db.add(source); db.commit()
            job = Job(kind="publish_chat", key="local:" + item.id, state="queued", created_by=item.created_by,
                      payload={"text": item.text, "source_id": source.id, "publish": True, "rights_confirmed": True,
                               "rights_declared": True, "watermark": item.watermark, "captions": item.captions,
                               "orientation": item.orientation, "fit": item.fit, "mode": "publish", "targets": ["youtube"],
                               "long_form": float(video.duration or 0) > 180.1},
                      result={"source_id": source.id, "stage": "queued"})
            db.add(job); db.commit()
            due.append(job.id)
        if due:
            from ..worker import celery
            for identifier in due:
                celery.send_task("slax.publishing.execute", args=[identifier], queue="slax-video")
        return {"published_today": published_today, "queued": len(due)}
