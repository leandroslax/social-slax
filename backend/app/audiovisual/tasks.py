from datetime import timedelta
import time
from sqlalchemy import select, update
from ..db import SessionLocal
from ..models import Audit, now
from ..intelligence.service import evidence, fingerprint, utc
from ..studio.models import Production, Script
from .models import AudiovisualPlan, AudiovisualRun, ProviderUsage
from .orchestrator import prepare, Cancelled
from .budget import reconcile

TERMINAL = ("simulated", "failed", "cancelled")


def execute(task, run_id):
    with SessionLocal() as db:
        run = db.scalar(
            select(AudiovisualRun).where(AudiovisualRun.id == run_id).with_for_update()
        )
        if not run or run.state in TERMINAL:
            return
        if run.state == "running" and utc(run.heartbeat_at) > now() - timedelta(
            minutes=3
        ):
            if task.request.retries >= 3:
                run.state, run.error, run.finished_at = (
                    "failed",
                    "worker_interrupted",
                    now(),
                )
                reconcile(db, run.id)
                db.add(
                    Audit(
                        actor_id=run.requested_by,
                        action="audiovisual.failed",
                        target_id=run.plan_id,
                        details={"run_id": run.id, "error": run.error},
                    )
                )
                db.commit()
                return
            db.rollback()
            raise task.retry(countdown=30, max_retries=3)
        plan = db.get(AudiovisualPlan, run.plan_id)
        production = db.get(Production, plan.production_id)
        if (
            production.script_id != plan.script_id
            or fingerprint(evidence(db, production.trend_id)) != plan.source_fingerprint
        ):
            run.state, run.error, run.finished_at = "failed", "stale_plan", now()
            reconcile(db, run.id)
            db.commit()
            return
        run.state, run.heartbeat_at = "running", now()
        run.attempts += 1
        run.lease_version += 1
        lease = run.lease_version
        actor = run.requested_by
        plan_id = plan.id
        wait_ms = max(0, round((now() - utc(run.created_at)).total_seconds() * 1000))
        db.commit()

        def checkpoint(name, stage_state="started", duration_ms=0):
            with SessionLocal() as check:
                active = check.get(AudiovisualRun, run_id)
                if (
                    not active
                    or active.state != "running"
                    or active.lease_version != lease
                ):
                    raise Cancelled()
                progress = list(active.output.get("trace", []))
                entry = {
                    "stage": name,
                    "state": stage_state,
                    "duration_ms": duration_ms,
                }
                if progress and progress[-1]["stage"] == name:
                    progress[-1] = entry
                else:
                    progress.append(entry)
                changed = check.execute(
                    update(AudiovisualRun)
                    .where(
                        AudiovisualRun.id == run_id,
                        AudiovisualRun.state == "running",
                        AudiovisualRun.lease_version == lease,
                    )
                    .values(
                        heartbeat_at=now(), output={**active.output, "trace": progress}
                    )
                )
                if changed.rowcount != 1:
                    raise Cancelled()
                check.commit()

        started = time.monotonic()
        try:
            runner = prepare
            if run.output.get("pipeline_kind") == "generation32":
                from .generation import prepare as generation_prepare

                runner = generation_prepare
            output = runner(
                db, production, db.get(Script, plan.script_id), plan, run_id, checkpoint
            )
            db.expire_all()
            db.refresh(production)
            if (
                production.script_id != plan.script_id
                or fingerprint(evidence(db, production.trend_id))
                != plan.source_fingerprint
            ):
                raise ValueError("stale_plan")
            result = db.execute(
                update(AudiovisualRun)
                .where(
                    AudiovisualRun.id == run_id,
                    AudiovisualRun.state == "running",
                    AudiovisualRun.lease_version == lease,
                )
                .values(
                    state="simulated",
                    output={**output, "wait_ms": wait_ms, "attempts": run.attempts},
                    error=None,
                    finished_at=now(),
                    heartbeat_at=now(),
                )
            )
            if result.rowcount != 1:
                db.rollback()
                return
            reconcile(db, run_id, consumed=-1)
            for event in output["provider_events"]:
                db.add(
                    ProviderUsage(
                        run_id=run_id,
                        capability=event["capability"],
                        provider=event["provider"],
                        billed_micro_usd=0,
                        details=event,
                    )
                )
            db.add(
                Audit(
                    actor_id=actor,
                    action="audiovisual.simulated",
                    target_id=plan_id,
                    details={
                        "run_id": run_id,
                        "simulated": True,
                        "billed_micro_usd": 0,
                        "processing_ms": round((time.monotonic() - started) * 1000),
                    },
                )
            )
            db.commit()
        except Cancelled:
            db.rollback()
        except Exception:
            db.rollback()
            active = db.get(AudiovisualRun, run_id)
            progress = active.output if active else {}
            result = db.execute(
                update(AudiovisualRun)
                .where(
                    AudiovisualRun.id == run_id,
                    AudiovisualRun.state == "running",
                    AudiovisualRun.lease_version == lease,
                )
                .values(
                    state="failed",
                    error="simulation_failed",
                    finished_at=now(),
                    output={
                        **progress,
                        "error_stage": progress.get("trace", [{}])[-1].get("stage")
                        if progress.get("trace")
                        else None,
                    },
                )
            )
            if result.rowcount:
                reconcile(db, run_id)
                db.add(
                    Audit(
                        actor_id=actor,
                        action="audiovisual.failed",
                        target_id=plan_id,
                        details={"run_id": run_id, "error": "simulation_failed"},
                    )
                )
            db.commit()


def cancel(db, run, user, notes):
    if run.state in TERMINAL:
        return run
    run.state, run.error, run.finished_at = "cancelled", None, now()
    run.lease_version += 1
    reconcile(db, run.id)
    db.add(
        Audit(
            actor_id=user.id,
            action="audiovisual.cancelled",
            target_id=run.plan_id,
            details={"run_id": run.id, "notes": notes},
        )
    )
    db.commit()
    return run


def maintenance():
    with SessionLocal() as db:
        for run in db.scalars(
            select(AudiovisualRun)
            .where(AudiovisualRun.state.in_(["queued", "running"]))
            .with_for_update()
        ):
            if now() - utc(run.heartbeat_at) > timedelta(
                minutes=5 if run.state == "running" else 15
            ):
                run.state, run.error, run.finished_at = (
                    "failed",
                    "simulation_expired",
                    now(),
                )
                run.lease_version += 1
                reconcile(db, run.id)
                db.add(
                    Audit(
                        actor_id=run.requested_by,
                        action="audiovisual.failed",
                        target_id=run.plan_id,
                        details={"run_id": run.id, "error": "simulation_expired"},
                    )
                )
        db.commit()
