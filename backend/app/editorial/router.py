from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session
from ..db import database
from ..models import User
from ..security import roles, current_user, limited
from .models import EditorialDispatch
from . import service

router = APIRouter(prefix="/api/editorial", tags=["editorial-planner"])


@router.get("/status")
def status(user: User = Depends(current_user), db: Session = Depends(database)):
    return {
        "planning_enabled": service.enabled(),
        "production_enabled": False,
        "paid_calls_enabled": False,
        "concurrency": 1,
        "daily_unit": "planning_reservations_America_Sao_Paulo",
        "history": [
            {
                k: getattr(d, k)
                for k in ("id", "queue_id", "state", "day", "result", "created_at")
            }
            for d in db.scalars(
                select(EditorialDispatch)
                .order_by(EditorialDispatch.created_at.desc())
                .limit(100)
            )
        ],
    }


@router.post("/prioritize")
def prioritize(
    user: User = Depends(roles("admin", "editor")), db: Session = Depends(database)
):
    limited("editorial-prioritize:" + user.id, 10, 900)
    return {"added": service.prioritize(db, user.id), "paid_calls": 0}


@router.post("/tick")
def tick(user: User = Depends(roles("admin")), db: Session = Depends(database)):
    limited("editorial-tick:" + user.id, 20, 900)
    return service.tick(db, user.id)
