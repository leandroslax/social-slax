from typing import Literal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from ..db import database
from ..models import User, Audit
from ..security import current_user, roles, limited
from ..audiovisual.contracts import Contract
from ..production35.models import ScriptVersion35, DemoJob35
from ..production35.errors import ProductionError
from . import service
from .models import Run37, Policy37, Decision37
from .gates import binding, video_binding, denial_binding

router = APIRouter(prefix="/api/automation37", tags=["isolated-automation37"])


class PolicyRequest(Contract):
    enabled: bool = False
    paused: bool = True
    hour: int = Field(default=2, ge=0, le=6)
    minute: int = Field(default=0, ge=0, le=59)
    daily_limit: int = Field(default=3, ge=1, le=10)
    authorize_deadline_simulation: bool = False
    authorize_local_tts: bool = False
    collect_public_sources: bool = False
    notes: str = Field(min_length=20, max_length=2000)


class Create(Contract):
    key: str = Field(min_length=8, max_length=80, pattern=r"^[A-Za-z0-9:_-]+$")
    production_id: str | None = Field(default=None, max_length=36)


class Review(Contract):
    stage: Literal["script", "video"]
    action: Literal["approve", "reject", "request_changes"]
    script_id: str = Field(max_length=36)
    job_id: str | None = Field(default=None, max_length=36)
    binding: str = Field(pattern=r"^[a-f0-9]{64}$")
    notes: str = Field(min_length=20, max_length=2000)
    watched: bool = False


def describe(p):
    return {
        k: getattr(p, k)
        for k in (
            "enabled",
            "paused",
            "hour",
            "minute",
            "daily_limit",
            "tts_authorized",
            "collect_enabled",
        )
    } | {
        "deadline_authorized": False,
        "human_video_approval_required": True,
        "historical_deadline_authorization_ignored": bool(p.auto_authorized_by),
        "timezone": "America/Sao_Paulo",
        "deadline": "07:00",
        "real_publication_enabled": False,
        "mode": "simulation",
        "execution_enabled": service.av.enabled(),
    }


@router.get("/status")
def status(user: User = Depends(current_user), db: Session = Depends(database)):
    p = db.get(Policy37, 1) or Policy37(
        id=1,
        enabled=False,
        paused=True,
        hour=2,
        minute=0,
        daily_limit=3,
        tts_authorized=False,
        collect_enabled=False,
    )
    return describe(p)


@router.post("/policy")
def configure(
    data: PolicyRequest,
    user: User = Depends(roles("admin")),
    db: Session = Depends(database),
):
    service.require()
    if data.authorize_deadline_simulation:
        raise ProductionError("deadline_without_human_approval_disabled_phase38")
    p = service.policy(db)
    for key in ("enabled", "paused", "hour", "minute", "daily_limit"):
        setattr(p, key, getattr(data, key))
    p.auto_authorized_by = None
    p.tts_authorized = data.authorize_local_tts
    p.collect_enabled = data.collect_public_sources
    p.configured_by = user.id
    db.add(
        Audit(
            actor_id=user.id,
            action="automation37.policy_configured",
            target_id="1",
            details=data.model_dump() | {"mode": "simulation", "published": False},
        )
    )
    db.commit()
    return describe(p)


@router.post("/pause")
def pause(user: User = Depends(roles("admin")), db: Session = Depends(database)):
    service.require()
    p = service.policy(db)
    p.paused = True
    db.add(
        Audit(
            actor_id=user.id,
            action="automation37.paused",
            target_id="1",
            details={"published": False},
        )
    )
    db.commit()
    return describe(p)


@router.post("/runs", status_code=202)
def create(
    data: Create,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    limited("automation37:" + user.id, 10, 3600)
    item = service.create(db, user, data.key, data.production_id)
    try:
        service.dispatch(item.id)
    except Exception:
        return service.serialize(item) | {"dispatch": "unavailable_recoverable"}
    return service.serialize(item) | {"dispatch": "queued"}


def describe_run(db, item):
    result = service.serialize(item)
    script = db.get(ScriptVersion35, item.script_id) if item.script_id else None
    job = db.get(DemoJob35, item.job_id) if item.job_id else None
    result["script"] = (
        {
            "revision": script.revision,
            "title": script.content.get("title"),
            "sections": script.content.get("sections", []),
            "sources": script.content.get("sources", []),
            "duration": script.content.get("duration"),
        }
        if script
        else None
    )
    result["preview_available"] = bool(
        job
        and job.state
        in ("awaiting_review", "demo_approved", "rejected", "changes_requested")
    )
    result["media_state"] = job.state if job else None
    result["reviews"] = (
        [
            {
                "stage": x.stage,
                "action": x.action,
                "notes": x.notes,
                "created_at": x.created_at,
            }
            for x in db.scalars(
                select(Decision37)
                .where(Decision37.script_id == item.script_id)
                .order_by(Decision37.created_at.desc())
                .limit(10)
            )
        ]
        if script
        else []
    )
    return result


@router.get("/runs")
def runs(user: User = Depends(current_user), db: Session = Depends(database)):
    return [
        describe_run(db, item)
        for item in db.scalars(
            select(Run37).order_by(Run37.created_at.desc()).limit(50)
        )
    ]


@router.post("/runs/{identifier}/advance")
def advance(
    identifier: str,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    service.require()
    item = service.advance(db, identifier)
    try:
        service.dispatch(item.id)
    except Exception:
        pass
    return service.serialize(item)


@router.post("/runs/{identifier}/cancel")
def cancel(
    identifier: str,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    service.require()
    service.policy(db)
    item = db.get(Run37, identifier)
    if not item:
        raise HTTPException(404, "Execução não encontrada.")
    if item.state in service.TERMINAL:
        raise ProductionError("run_is_terminal")
    from .execution38 import fence_run, release_collection

    token = fence_run(db, item)
    service.event(db, item, "cancelled", {"decision_actor": user.id})
    db.commit()
    release_collection(token)
    return service.serialize(item)


@router.get("/bindings/{script_id}")
def bindings(
    script_id: str,
    job_id: str | None = None,
    action: Literal["approve", "reject", "request_changes"] = "approve",
    user: User = Depends(current_user),
    db: Session = Depends(database),
):
    s = db.get(ScriptVersion35, script_id)
    if not s:
        raise HTTPException(404, "Roteiro não encontrado.")
    result = {"script": binding(db, s) if action == "approve" else denial_binding(s)}
    if job_id:
        job = db.get(DemoJob35, job_id)
        if not job or job.script_id != s.id:
            raise ProductionError("job_script_mismatch")
        result["video"] = (
            video_binding(db, s, job) if action == "approve" else denial_binding(s, job)
        )
    return result


@router.post("/decisions")
def decision(
    data: Review, user: User = Depends(roles("admin")), db: Session = Depends(database)
):
    s = db.get(ScriptVersion35, data.script_id)
    if not s:
        raise HTTPException(404, "Roteiro não encontrado.")
    if data.stage == "video" and data.action == "approve" and not data.watched:
        raise ProductionError("explicit_watched_acknowledgment_required")
    item = service.decide(
        db,
        user,
        s,
        data.stage,
        data.action,
        data.binding,
        data.notes,
        db.get(DemoJob35, data.job_id) if data.job_id else None,
    )
    return {"id": item.id, "action": item.action, "published": False}


@router.post("/runs/{identifier}/regenerate", status_code=202)
def regenerate(
    identifier: str,
    data: Create,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    service.require()
    service.policy(db)
    old = db.get(Run37, identifier)
    if not old or not old.production_id:
        raise ProductionError("existing_pauta_required")
    prior = db.scalar(
        select(Run37).where(Run37.actor_id == user.id, Run37.request_key == data.key)
    )
    if prior:
        if prior.production_id != old.production_id:
            raise ProductionError("idempotency_key_conflict")
        return service.serialize(prior)
    from .execution38 import fence_run, release_collection

    token = None
    if old.state not in service.TERMINAL:
        token = fence_run(db, old)
        service.event(
            db, old, "cancelled", {"decision_actor": user.id, "reason": "regeneration"}
        )
        db.flush()
    item = service.create(db, user, data.key, old.production_id)
    release_collection(token)
    try:
        service.dispatch(item.id)
    except Exception:
        pass
    return service.serialize(item)
