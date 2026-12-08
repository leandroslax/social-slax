"""Durable coordinator lease. Only isolated Social jobs; no inference or publication.

Hard task timeout270s < lease300s. Every collection checkpoint checks its fencing
version; recovery creates a new research job and never revives the old one.
"""

from datetime import timedelta
from ..db import SessionLocal
from ..models import now
from ..platform.service import utc
from ..production35.errors import ProductionError
from ..production35.models import DemoJob35
from ..intelligence.models import ResearchJob

TTL = 300


def release_collection(token):
    if token:
        from ..intelligence.tasks import unlock

        unlock("radar:collect-lock", token)


def fence_run(db, run):
    token = None
    run.coordinator_lease += 1
    run.coordinator_lease_until = None
    if run.research_job_id:
        job = db.get(ResearchJob, run.research_job_id)
        if job and job.state in ("queued", "running"):
            job.state, job.error, job.finished_at = (
                "cancelled",
                "owner_run_fenced",
                now(),
            )
            if job.details.get("automation_run_id") == run.id:
                token = job.details.get("collection_lock_token")
    if run.job_id:
        job = db.get(DemoJob35, run.job_id)
        if job and job.state in ("queued", "running"):
            job.state = "cancelled"
            job.lease += 1
    return token


def checkpoint(identifier, lease):
    from . import service as flow

    with SessionLocal() as db:
        flow.policy(db)
        item = db.get(flow.Run37, identifier)
        if not item or item.coordinator_lease != lease or item.state in flow.TERMINAL:
            raise ProductionError("coordinator_cancelled_or_lease_lost")
        if (
            not item.coordinator_lease_until
            or utc(item.coordinator_lease_until) <= now()
        ):
            raise ProductionError("coordinator_lease_expired")
        flow.actor(db, item.actor_id)
        item.coordinator_lease_until = now() + timedelta(seconds=TTL)
        db.commit()


def execute(identifier):
    from . import service as flow

    if not flow.av.enabled():
        return {"state": "disabled", "published": False}
    collect_id = None
    old_token = None
    with SessionLocal() as db:
        p = flow.policy(db)
        item = db.get(flow.Run37, identifier)
        if not item or item.state in flow.TERMINAL:
            return flow.serialize(item) if item else {"state": "not_found"}
        if item.coordinator_lease_until and utc(item.coordinator_lease_until) > now():
            return flow.serialize(item) | {"dispatch": "coordinator_already_leased"}
        try:
            flow.actor(db, item.actor_id)
        except ProductionError:
            flow.event(
                db, item, "blocked", {"code": "automation_actor_permission_revoked"}
            )
            db.commit()
            return flow.serialize(item)
        item.coordinator_lease += 1
        lease = item.coordinator_lease
        item.coordinator_lease_until = now() + timedelta(seconds=TTL)
        if p.collect_enabled and not item.script_id:
            old = (
                db.get(ResearchJob, item.research_job_id)
                if item.research_job_id
                else None
            )
            if not old or old.state not in ("succeeded", "partial"):
                if item.collection_attempts >= 3:
                    item.coordinator_lease_until = None
                    flow.event(
                        db, item, "blocked", {"code": "collection_recovery_limit"}
                    )
                    db.commit()
                    return flow.serialize(item)
                if old:
                    if old.state in ("queued", "running"):
                        old.state, old.error, old.finished_at = (
                            "cancelled",
                            "superseded_collection_lease",
                            now(),
                        )
                    if old.details.get("automation_run_id") == item.id:
                        old_token = old.details.get("collection_lock_token")
                new = ResearchJob(
                    kind="collect",
                    actor_id=item.actor_id,
                    details={"automation_run_id": item.id, "coordinator_lease": lease},
                )
                db.add(new)
                db.flush()
                item.research_job_id = new.id
                item.collection_attempts += 1
                collect_id = new.id
                flow.event(
                    db,
                    item,
                    "collecting",
                    {
                        "research_job_id": new.id,
                        "attempt": item.collection_attempts,
                        "replaces": old.id if old else None,
                    },
                )
        db.commit()
    release_collection(old_token)
    try:
        checkpoint(identifier, lease)
        if collect_id:
            from ..intelligence.tasks import collect

            collect(collect_id, checkpoint=lambda: checkpoint(identifier, lease))
        checkpoint(identifier, lease)
        with SessionLocal() as db:
            item = flow.advance(db, identifier, lease=lease)
            job_id = item.job_id
            result = flow.serialize(item)
        if job_id:
            with SessionLocal() as db:
                queued = db.get(DemoJob35, job_id).state == "queued"
            if queued:
                try:
                    flow.av.dispatch_recovery(job_id)
                except Exception:
                    result = result | {"dispatch": "broker_unavailable_render_durable"}
        return result
    except Exception as exc:
        code = (
            str(exc)
            if isinstance(exc, ProductionError)
            else "coordinator_processing_failed"
        )
        with SessionLocal() as db:
            flow.policy(db)
            item = db.get(flow.Run37, identifier)
            if (
                item
                and item.coordinator_lease == lease
                and item.state not in flow.TERMINAL
            ):
                flow.event(db, item, "blocked", {"code": code})
                db.commit()
            return flow.serialize(item) if item else {"state": "not_found"}
    finally:
        with SessionLocal() as db:
            flow.policy(db)
            item = db.get(flow.Run37, identifier)
            if item and item.coordinator_lease == lease:
                item.coordinator_lease_until = None
                db.commit()
