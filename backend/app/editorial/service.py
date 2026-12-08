"""Transactional planner. One durable lease, daily reservations, no provider calls."""

import secrets
from datetime import timedelta
from zoneinfo import ZoneInfo
from sqlalchemy import select, func
from ..config import settings
from ..models import now, Audit, EditorialSettings
from ..platform.models import QueueControl, QueueItem
from ..platform.service import utc
from ..intelligence.models import Trend
from ..intelligence.service import trend_dict
from ..instagram.provider import InstagramError
from .models import EditorialDispatch


def enabled():
    return (
        settings().environment in ("test", "development")
        and settings().editorial_planner_enabled
    )


def event(db, actor, action, target=None, details=None):
    db.add(
        Audit(
            actor_id=actor,
            action="editorial." + action,
            target_id=target,
            details=details or {},
        )
    )


def control_lock(db):
    # PostgreSQL serializes all admissions/transitions, including first singleton creation.
    db.scalar(
        select(EditorialSettings).where(EditorialSettings.id == 1).with_for_update()
    )
    item = db.get(QueueControl, 1)
    if not item:
        item = QueueControl(id=1)
        db.add(item)
        db.flush()
    return item


def prioritize(db, actor, count=3):
    control_lock(db)
    trends = list(db.scalars(select(Trend).order_by(Trend.last_seen.desc()).limit(100)))
    ranked = sorted(
        [(trend_dict(db, t, national=True)["editorial_score"], t) for t in trends],
        key=lambda pair: (-pair[0], pair[1].id),
    )
    selected, categories = [], set()
    for score, trend in ranked:
        if not selected or trend.category not in categories:
            selected.append((score, trend))
            categories.add(trend.category)
        if len(selected) == count:
            break
    if len(selected) < count:
        chosen = {t.id for _, t in selected}
        selected += [(s, t) for s, t in ranked if t.id not in chosen][
            : count - len(selected)
        ]
    added = []
    for score, trend in selected:
        if db.scalar(select(QueueItem).where(QueueItem.trend_id == trend.id)):
            continue
        item = QueueItem(
            trend_id=trend.id,
            created_by=actor,
            priority=score,
            state="ready",
            estimate=0,
            rationale={
                "editorial_score": score,
                "category": trend.category,
                "verification": trend.verification,
                "engagement_measured": None,
                "human_final_decision": True,
                "automatic_selection": True,
                "production_authorized": False,
                "cost_estimate_micro_usd": None,
            },
        )
        db.add(item)
        db.flush()
        added.append(item.id)
        event(
            db,
            actor,
            "auto_selected",
            item.id,
            {"score": score, "category": trend.category},
        )
    db.commit()
    return added


def claim(db, actor=None):
    if not enabled():
        raise InstagramError("isolated_planner_disabled")
    control = control_lock(db)
    moment = now()
    active = list(
        db.scalars(select(EditorialDispatch).where(EditorialDispatch.state == "leased"))
    )
    for dispatch in active:
        if utc(dispatch.lease_until) > moment:
            db.commit()
            return None
        dispatch.state = "recoverable"
        event(db, actor, "lease_expired", dispatch.queue_id)
    if control.paused or control.daily_limit <= 0:
        db.commit()
        return None
    day = moment.astimezone(ZoneInfo("America/Sao_Paulo")).date().isoformat()
    used = db.scalar(
        select(func.count())
        .select_from(EditorialDispatch)
        .where(EditorialDispatch.day == day)
    )
    items = db.scalars(
        select(QueueItem)
        .where(QueueItem.state == "ready")
        .order_by(QueueItem.priority.desc(), QueueItem.created_at)
        .limit(100)
    )
    for item in items:
        if item.scheduled_at and utc(item.scheduled_at) > moment:
            continue
        dispatch = db.scalar(
            select(EditorialDispatch).where(EditorialDispatch.queue_id == item.id)
        )
        if dispatch and dispatch.state != "recoverable":
            continue
        if not dispatch and used >= control.daily_limit:
            continue
        if not dispatch:
            dispatch = EditorialDispatch(queue_id=item.id, day=day)
            db.add(dispatch)
        dispatch.state, dispatch.lease, dispatch.lease_until = (
            "leased",
            secrets.token_hex(24),
            moment + timedelta(seconds=60),
        )
        db.flush()
        event(db, actor, "reserved", item.id, {"day": dispatch.day, "paid_calls": 0})
        result = {"id": dispatch.id, "lease": dispatch.lease, "queue_id": item.id}
        db.commit()
        return result
    db.commit()
    return None


def complete(db, identifier, lease, actor=None):
    control = control_lock(db)
    dispatch = db.get(EditorialDispatch, identifier)
    if (
        not dispatch
        or dispatch.state != "leased"
        or not secrets.compare_digest(dispatch.lease, lease)
        or utc(dispatch.lease_until) <= now()
    ):
        raise InstagramError("invalid_or_expired_editorial_lease")
    item = db.get(QueueItem, dispatch.queue_id)
    if control.paused or item.state != "ready":
        dispatch.state = "recoverable" if item.state != "cancelled" else "cancelled"
        db.commit()
        return {"state": dispatch.state, "paid_calls": 0}
    trend = db.get(Trend, item.trend_id)
    dispatch.result = {
        "kind": "editorial_plan_only",
        "trend_id": trend.id,
        "title": trend.title,
        "category": trend.category,
        "verification": trend.verification,
        "human_review_required": True,
        "production_completed": False,
        "paid_calls": 0,
        "published": False,
    }
    dispatch.state, item.state = "planned", "completed"
    event(
        db, actor, "planned", item.id, {"production_completed": False, "paid_calls": 0}
    )
    db.commit()
    return dispatch.result


def tick(db, actor=None):
    lease = claim(db, actor)
    return (
        complete(db, lease["id"], lease["lease"], actor)
        if lease
        else {"state": "idle", "paid_calls": 0}
    )


def edit(db, item, actor, state, priority, scheduled_at=None):
    control_lock(db)
    db.refresh(item)
    dispatch = db.scalar(
        select(EditorialDispatch).where(EditorialDispatch.queue_id == item.id)
    )
    if dispatch and dispatch.state == "planned" and state != "cancelled":
        raise InstagramError("planned_item_is_immutable")
    if dispatch and dispatch.state == "cancelled" and state != "cancelled":
        raise InstagramError("cancelled_dispatch_cannot_restart")
    item.state, item.priority, item.scheduled_at = state, priority, scheduled_at
    if dispatch and state in ("paused", "cancelled"):
        dispatch.state = "cancelled" if state == "cancelled" else "recoverable"
        dispatch.lease = secrets.token_hex(
            24
        )  # stale worker cannot complete after pause/cancel
    event(db, actor, "queue_changed", item.id, {"state": state, "priority": priority})
    db.commit()
