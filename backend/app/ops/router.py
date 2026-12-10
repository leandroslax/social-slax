import shutil
import time
from pathlib import Path

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..db import database
from ..editorialpro.models import Job
from ..longcuts.models import LongVideo
from ..models import User
from ..security import roles

router = APIRouter(prefix="/api/ops", tags=["ops"])


@router.get("/status")
def status(user: User = Depends(roles("admin")), db: Session = Depends(database)):
    disk = shutil.disk_usage("/data/media")
    states = dict(db.execute(select(Job.state, func.count()).where(Job.kind == "publish_chat").group_by(Job.state)).all())
    lock = Path("/data/media/publisher.lock")
    return {
        "disk": {"total": disk.total, "free": disk.free, "used_pct": round(100 * disk.used / disk.total, 1)},
        "publish_chat": states,
        "scheduled": int(states.get("scheduled", 0)),
        "long_videos": {
            "total": db.scalar(select(func.count()).select_from(LongVideo)) or 0,
            "processing": db.scalar(select(func.count()).select_from(LongVideo).where(LongVideo.status == "processing")) or 0,
        },
        "publisher_lock_age": round(time.time() - lock.stat().st_mtime, 1) if lock.exists() else None,
    }
