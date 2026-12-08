"""Publish scheduled chat jobs when their time arrives."""
from datetime import datetime, timezone

from sqlalchemy import select

from ..db import SessionLocal
from ..editorialpro.models import Job


def run_scheduled():
    now = datetime.now(timezone.utc)
    due = []
    with SessionLocal() as db:
        for job in db.scalars(select(Job).where(Job.kind == "publish_chat", Job.state == "scheduled")):
            raw = (job.payload or {}).get("scheduled_at")
            if not raw:
                continue
            try:
                when = datetime.fromisoformat(raw.replace("Z", "+00:00"))
            except ValueError:
                continue
            if when.tzinfo is None:
                when = when.replace(tzinfo=timezone.utc)
            if when <= now:
                job.payload = {**job.payload, "mode": "publish", "publish": True}
                job.state = "queued"
                db.commit()
                due.append(job.id)
    if due:
        from ..worker import celery
        for identifier in due:
            celery.send_task("slax.publishing.execute", args=[identifier], queue="slax-video")
    return {"dispatched": len(due)}
