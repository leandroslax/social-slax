"""Isolated durable coordinator. Clock injectable; publishes ONLY simulated outcomes.

Source verification and script approval are mandatory even after the deadline.
No silence is ever recorded as a human approval.
"""

from datetime import datetime, time
from zoneinfo import ZoneInfo
from sqlalchemy import select, func
from ..db import SessionLocal
from ..models import User, Audit, now
from ..professional.finance import digest
from ..production35 import service as av
from ..production35.models import ScriptVersion35, DemoJob35
from ..production35.contracts import ScriptRequest
from ..production35.errors import ProductionError
from ..studio.models import Production
from ..studio.service import source_verified
from ..intelligence.models import Trend, ResearchJob
from .models import Policy37, Run37, Decision37
from .gates import approved_script, binding, video_binding, latest, denial_binding

TZ = ZoneInfo("America/Sao_Paulo")
TERMINAL = {"cancelled", "rejected", "changes_requested", "simulated_published"}


def require():
    av.require_enabled()  # Fails closed in production, regardless of policy flags.


def policy(db):
    av.lock(db)
    item = db.get(Policy37, 1)
    if not item:
        item = Policy37(id=1)
        db.add(item)
        db.flush()
    return item


def actor(db, identifier, admin=False):
    user = db.get(User, identifier) if identifier else None
    if (
        not user
        or not user.active
        or user.role not in (("admin",) if admin else ("admin", "editor"))
    ):
        raise ProductionError("automation_actor_permission_revoked")
    return user


def event(db, run, state, details=None):
    if (
        run.events
        and run.state == state
        and {k: v for k, v in run.events[-1].items() if k not in ("at", "state")}
        == (details or {})
    ):
        return
    run.state = state
    run.events = [
        *run.events[-99:],
        {"state": state, "at": now().isoformat(), **(details or {})},
    ]
    db.add(
        Audit(
            actor_id=run.actor_id,
            action="automation37." + state,
            target_id=run.id,
            details=details or {"published": False},
        )
    )


def create(db, user, key, production_id=None, moment=None):
    require()
    p = policy(db)
    moment = moment or now()
    day = moment.astimezone(TZ).date().isoformat()
    h = digest([production_id])
    prior = db.scalar(
        select(Run37).where(Run37.actor_id == user.id, Run37.request_key == key)
    )
    if prior:
        if prior.request_hash != h:
            raise ProductionError("idempotency_key_conflict")
        return prior
    if production_id:
        production = db.get(Production, production_id)
        if not production or not source_verified(db, production):
            raise ProductionError("verified_pauta_required")
        active = db.scalar(
            select(Run37)
            .where(
                Run37.production_id == production_id,
                Run37.day == day,
                ~Run37.state.in_(TERMINAL),
            )
            .order_by(Run37.created_at)
            .limit(1)
        )
        if active:
            return active
    if (
        db.scalar(select(func.count()).select_from(Run37).where(Run37.day == day))
        >= p.daily_limit
    ):
        raise ProductionError("automation_daily_limit")
    item = Run37(
        actor_id=user.id,
        request_key=key,
        request_hash=h,
        day=day,
        production_id=production_id,
    )
    db.add(item)
    db.flush()
    event(db, item, "queued")
    db.commit()
    return item


def grounded_excerpt(text):
    """Keep a complete source span; never manufacture a cutoff in a long sentence."""
    import re

    text = text.strip()
    if 5 <= len(text) <= 180:
        return text
    for match in re.finditer(r"[.!?](?=\s|$)", text):
        span = text[: match.end()]
        if 5 <= len(span) <= 180 and len(span.split()) >= 5:
            return span
        if len(span) > 180:
            break
    raise ProductionError("complete_grounded_excerpt_required")


def advance(db, identifier, moment=None, lease=None):
    require()
    p = policy(db)
    item = db.get(Run37, identifier)
    if not item:
        raise ProductionError("automation_run_not_found")
    if item.state in TERMINAL:
        return item
    if lease is not None and item.coordinator_lease != lease:
        raise ProductionError("coordinator_cancelled_or_lease_lost")
    user = actor(db, item.actor_id)
    moment = moment or now()
    try:
        if moment.astimezone(TZ).date().isoformat() != item.day:
            raise ProductionError("review_window_expired_regenerate")
        if item.research_job_id:
            research = db.get(ResearchJob, item.research_job_id)
            if research.state not in ("succeeded", "partial"):
                raise ProductionError("collection_pending_or_failed")
        if not item.script_id:
            production = (
                db.get(Production, item.production_id) if item.production_id else None
            )
            if not item.production_id:
                # Reuse the radar's editorial score, top 1 intact, no invented engagement.
                from ..intelligence.service import trend_dict

                from ..studio.service import snapshot

                for trend in db.scalars(
                    select(Trend)
                    .where(
                        Trend.verification == "confirmed",
                        Trend.reviewed_by.is_not(None),
                    )
                    .order_by(Trend.last_seen.desc())
                    .limit(30)
                ):
                    candidate = db.scalar(
                        select(Production).where(Production.trend_id == trend.id)
                    )
                    if not candidate:
                        candidate = Production(
                            trend_id=trend.id,
                            created_by=user.id,
                            source_fingerprint=trend.review_fingerprint or "",
                            source_snapshot=snapshot(db, trend.id),
                        )
                        if source_verified(db, candidate):
                            db.add(candidate)
                db.flush()
                choices = list(
                    db.scalars(
                        select(Production)
                        .order_by(Production.created_at.desc())
                        .limit(100)
                    )
                )
                choices = [x for x in choices if source_verified(db, x)]
                choices.sort(
                    key=lambda x: (
                        -trend_dict(db, db.get(Trend, x.trend_id), national=True)[
                            "editorial_score"
                        ],
                        x.id,
                    )
                )
                used = set(
                    db.scalars(
                        select(Run37.production_id).where(
                            Run37.day == item.day, Run37.id != item.id
                        )
                    )
                )
                available = [x for x in choices if x.id not in used]
                categories = {
                    db.get(Trend, x.trend_id).category for x in choices if x.id in used
                }
                diverse = [
                    x
                    for x in available
                    if db.get(Trend, x.trend_id).category not in categories
                ]
                production = next(iter(diverse or available), None)
            if not production or not source_verified(db, production):
                raise ProductionError("verified_pauta_required")
            item.production_id = production.id
            source = next(
                (
                    s
                    for s in production.source_snapshot
                    if len(s.get("excerpt", "")) >= 5
                ),
                None,
            )
            if not source:
                raise ProductionError("source_excerpt_required")
            # Conservative attribution, never infer factual truth from an excerpt.
            data = ScriptRequest(
                production_id=production.id,
                duration=15,
                claims=[
                    dict(
                        id="source-span",
                        text=grounded_excerpt(source["excerpt"]),
                        kind="allegation",
                        evidence_id=source["id"],
                    )
                ],
            )
            # Script and run linkage are committed together (create_script supports caller transaction).
            script = av.create_script(db, user, data, commit=False)
            item.script_id = script.id
            event(db, item, "awaiting_script_review")
        script = db.get(ScriptVersion35, item.script_id)
        approved_script(db, script)
        if not item.job_id:
            if not p.tts_authorized:
                raise ProductionError("explicit_local_tts_authorization_required")
            job = av.enqueue(
                db, user, script, "automation37:" + item.id, True, False, commit=False
            )
            item.job_id = job.id
            event(db, item, "render_queued")
        job = db.get(DemoJob35, item.job_id)
        if job.state in ("cancelled", "failed", "rejected", "changes_requested"):
            event(db, item, job.state)
        elif job.state in ("awaiting_review", "demo_approved"):
            value = video_binding(db, script, job)
            decision = latest(db, script, "video", job.id)
            if decision and decision.action in ("reject", "request_changes"):
                event(
                    db,
                    item,
                    {"reject": "rejected", "request_changes": "changes_requested"}[
                        decision.action
                    ],
                )
            else:
                if decision and decision.binding != value:
                    raise ProductionError("video_approval_invalidated")
                human = bool(decision and decision.action == "approve")
                if human:
                    actor(db, decision.actor_id, admin=True)
                cutoff = datetime.combine(
                    datetime.fromisoformat(item.day).date(), time(7), TZ
                )
                deadline = moment >= cutoff
                if p.paused:
                    raise ProductionError("automatic_publication_paused")
                if not human:
                    # Phase 3.8: silence cannot release even a simulated delivery.
                    # Historical authorizations remain stored, but have no effect.
                    if deadline:
                        raise ProductionError(
                            "human_video_approval_required_after_deadline"
                        )
                    event(db, item, "awaiting_video_review")
                elif not deadline:
                    event(db, item, "scheduled")
                else:
                    event(
                        db,
                        item,
                        "simulated_published",
                        {
                            "decision_basis": "human_approval",
                            "human_approval": True,
                            "published": False,
                        },
                    )
        else:
            if item.state != "render_queued":
                event(db, item, "render_queued")
    except ProductionError as exc:
        # Keep linkage/job after commit. Fail closed; retry only explicit advance/tick.
        if not (
            str(exc) == "current_versioned_script_approval_required"
            and item.state == "awaiting_script_review"
        ):
            event(db, item, "blocked", {"code": str(exc)})
    db.commit()
    return item


def decide(db, user, script, stage, action, expected, notes, job=None):
    require()
    policy(db)
    actor(db, user.id, admin=True)
    if stage == "script" and job:
        raise ProductionError("script_decision_cannot_include_job")
    if stage == "video" and (not job or job.script_id != script.id):
        raise ProductionError("job_script_mismatch")
    if action in ("reject", "request_changes"):
        value = denial_binding(script, job)
    elif stage == "script":
        value = binding(db, script)
    else:
        if (
            not job
            or job.script_id != script.id
            or job.state not in ("awaiting_review", "demo_approved")
        ):
            raise ProductionError("video_not_awaiting_review")
        value = video_binding(db, script, job)
    if value != expected:
        raise ProductionError("review_binding_changed")
    record = Decision37(
        script_id=script.id,
        job_id=job.id if job else None,
        stage=stage,
        action=action,
        binding=value,
        actor_id=user.id,
        notes=notes,
    )
    db.add(record)
    if stage == "video":
        job.state = {
            "approve": "demo_approved",
            "reject": "rejected",
            "request_changes": "changes_requested",
        }[action]
    db.add(
        Audit(
            actor_id=user.id,
            action="automation37." + stage + "_" + action,
            target_id=script.id,
            details={"binding": value, "published": False},
        )
    )
    tokens = []
    if action in ("reject", "request_changes"):
        from .execution38 import fence_run, release_collection

        for run in db.scalars(select(Run37).where(Run37.script_id == script.id)):
            if run.state != "simulated_published":
                tokens.append(fence_run(db, run))
                event(
                    db, run, "rejected" if action == "reject" else "changes_requested"
                )
    db.commit()
    for token in tokens:
        release_collection(token)
    return record


def serialize(item):
    return {
        k: getattr(item, k)
        for k in (
            "id",
            "day",
            "state",
            "production_id",
            "research_job_id",
            "script_id",
            "job_id",
            "events",
            "collection_attempts",
        )
    } | {"published": False, "mode": "simulation", "paid_calls": 0}


def dispatch(identifier):
    from ..worker import celery

    celery.send_task(
        "slax.automation37.advance", args=[identifier], queue="slax-social"
    )


def execute(identifier):
    from .execution38 import execute as leased_execute

    return leased_execute(identifier)


def tick(moment=None):
    if not av.enabled():
        return {"state": "disabled", "published": False}
    injected = moment is not None
    moment = moment or now()
    with SessionLocal() as db:
        p = policy(db)
        local = moment.astimezone(TZ)
        user = db.get(User, p.configured_by) if p.configured_by else None
        if (
            p.enabled
            and user
            and user.active
            and user.role == "admin"
            and (p.hour, p.minute) <= (local.hour, local.minute)
        ):
            # Unique key persisted atomically; no second daily admission on Beat retry.
            scheduled_key = "scheduled37:" + local.date().isoformat()
            existing = db.scalar(
                select(Run37).where(Run37.request_key == scheduled_key)
            )
            if not existing:
                try:
                    create(db, user, scheduled_key, moment=moment)
                except ProductionError as exc:
                    if str(exc) != "automation_daily_limit":
                        raise
        ids = list(
            db.scalars(
                select(Run37.id)
                .where(~Run37.state.in_(TERMINAL))
                .order_by(Run37.created_at)
                .limit(20)
            )
        )
        db.commit()
    errors = 0
    for identifier in ids:
        try:
            dispatch(identifier) if not injected else None
            # Use injected clock for deterministic validation without dispatch/network.
            if injected:
                with SessionLocal() as db:
                    advance(db, identifier, moment)
        except Exception as exc:
            from kombu.exceptions import OperationalError
            import redis

            if not isinstance(
                exc, (ProductionError, OperationalError, redis.RedisError, OSError)
            ):
                raise
            errors += 1
    return {"processed": len(ids), "errors": errors, "published": False}
