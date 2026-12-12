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
                or_(Job.error.ilike("%quota%"), Job.error == "publication_daily_limit"),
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
