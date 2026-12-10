from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import database
from ..editorialpro.models import Job
from ..models import User
from ..publishing.common import gateway
from ..security import roles

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


@router.get("/summary")
def summary(user: User = Depends(roles("admin", "editor")), db: Session = Depends(database)):
    jobs = list(db.scalars(select(Job).where(Job.kind == "publish_chat").order_by(Job.created_at.desc()).limit(200)))
    counts = {"published": 0, "scheduled": 0, "failed": 0, "active": 0}
    videos = []
    for job in jobs:
        receipt = (job.result or {}).get("receipt") or {}
        if job.state == "succeeded" and receipt.get("published_confirmed"):
            counts["published"] += 1
            if receipt.get("video_id"):
                videos.append({"video_id": receipt["video_id"], "published_at": job.created_at.isoformat(),
                               "url": receipt.get("url", "")})
        elif job.state == "scheduled":
            counts["scheduled"] += 1
        elif job.state in ("failed", "cancelled"):
            counts["failed"] += 1
        elif job.state in ("queued", "running"):
            counts["active"] += 1

    stats = {}
    ids = [v["video_id"] for v in videos[:50]]
    if ids:
        try:
            data = gateway("POST", "/stats", {"ids": ids}, timeout=20)
            stats = {row["id"]: row for row in data.get("items", [])}
        except Exception:
            stats = {}

    for video in videos:
        row = stats.get(video["video_id"], {})
        video.update(views=row.get("views", 0), likes=row.get("likes", 0),
                     comments=row.get("comments", 0), title=row.get("title", ""),
                     unavailable=not bool(row))

    today = datetime.now(timezone.utc).date()
    days = []
    for offset in range(13, -1, -1):
        day = today - timedelta(days=offset)
        days.append({"date": day.isoformat(), "count": sum(
            1 for job in jobs if job.created_at.date() == day and job.state == "succeeded")})
    return {"counts": counts, "days": days, "videos": videos[:20]}
