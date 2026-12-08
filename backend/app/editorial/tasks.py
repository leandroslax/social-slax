from sqlalchemy import select
from ..db import SessionLocal
from ..models import User
from ..platform.models import QueueControl
from .service import tick, enabled, prioritize


def plan_due():
    if not enabled():
        return {"state": "disabled", "paid_calls": 0}
    with SessionLocal() as db:
        control = db.get(QueueControl, 1)
        actor = db.scalar(
            select(User)
            .where(User.role == "admin", User.active.is_(True))
            .order_by(User.id)
        )
        if control and control.mode == "assisted" and not control.paused and actor:
            prioritize(db, actor.id)
        return tick(db)
