"""Scheduled ingestion + automatic publication."""
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from sqlalchemy import select

from ..db import SessionLocal
from ..editorialpro.models import Job
from ..models import now
from ..publishing import workflow
from ..reshare48 import linkdownload
from .models import Feed


def _due(feed, reference):
    if not feed.last_run_at:
        return True
    return feed.last_run_at <= reference - timedelta(minutes=feed.interval_minutes)


def run_feed(db, feed):
    url, platform = linkdownload.canonical(feed.url)
    fake = SimpleNamespace(id="feed-" + feed.id, payload={"url": url}, created_by=feed.created_by)
    result = linkdownload.execute(db, fake, lambda: None)
    source_id = result["source_id"]
    job = Job(kind="publish_chat", key="feed:" + feed.id + ":" + str(int(datetime.now(timezone.utc).timestamp())),
              state="queued", created_by=feed.created_by,
              payload={"text": feed.text or "Publique este vídeo.", "source_id": source_id, "publish": feed.publish,
                       "rights_confirmed": True, "rights_declared": True, "watermark": feed.watermark,
                       "captions": feed.captions, "orientation": feed.orientation, "fit": feed.fit,
                       "mode": "publish" if feed.publish else "prepare", "targets": ["youtube"]},
              result={"source_id": source_id, "stage": "queued"})
    db.add(job)
    db.flush()
    feed.job_id = job.id
    feed.last_run_at = now()
    feed.last_state = "queued" if feed.publish else "prepared"
    feed.last_error = ""
    db.commit()
    if feed.publish:
        from ..worker import celery
        celery.send_task("slax.publishing.execute", args=[job.id], queue="slax-video")
    else:
        workflow.execute(job.id)
    return {"feed": feed.id, "source_id": source_id, "job_id": job.id}


def tick():
    reference = datetime.now(timezone.utc)
    with SessionLocal() as db:
        ran = 0
        for feed in db.scalars(select(Feed).where(Feed.active.is_(True))):
            if not _due(feed, reference):
                continue
            try:
                run_feed(db, feed)
                ran += 1
            except Exception as exc:
                feed.last_run_at = now()
                feed.last_state = "failed"
                feed.last_error = str(exc)[:500]
                db.commit()
        return {"ran": ran}


def run_by_id(identifier):
    with SessionLocal() as db:
        feed = db.get(Feed, identifier)
        if not feed:
            return {"error": "not_found"}
        try:
            return run_feed(db, feed)
        except Exception as exc:
            feed.last_run_at = now()
            feed.last_state = "failed"
            feed.last_error = str(exc)[:500]
            db.commit()
            return {"error": str(exc)[:200]}
