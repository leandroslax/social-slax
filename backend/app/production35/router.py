from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session
from ..db import database
from ..models import User, now
from ..security import current_user, roles, limited
from ..config import settings
from . import service
from .contracts import ScriptRequest, DemoRequest, RenderRequest, ReviewRequest
from .models import ScriptVersion35, DemoJob35
from .scripts import ProductionError

router = APIRouter(prefix="/api/production35", tags=["isolated-audiovisual35"])


@router.get("/status")
def status(user: User = Depends(current_user)):
    return {
        "enabled": service.enabled(),
        "synthetic_demo_only": True,
        "publish_enabled": False,
        "paid_providers_enabled": False,
        "qwen_configured": settings().av_qwen_enabled
        and settings().av_qwen_real_authorized,
        "tts": settings().av35_tts,
        "tones": ["informativo", "investigativo", "explicativo", "entretenimento"],
        "concurrency": 1,
        "width": 1080,
        "height": 1920,
        "durations": [15, 30, 45, 60],
        "caption_alignment": "measured_segments_proportional_groups",
        "live_qwen_validated": False,
        "optional_providers": [
            {"name": p, "state": "blocked", "paid_calls": 0}
            for p in ["openai", "image-generation", "video-generation"]
        ],
    }


@router.get("/scripts")
def scripts(user: User = Depends(current_user), db: Session = Depends(database)):
    return [
        {
            "id": s.id,
            "production_id": s.production_id,
            "revision": s.revision,
            "content": s.content,
            "synthetic": s.synthetic,
        }
        for s in db.scalars(
            select(ScriptVersion35)
            .order_by(ScriptVersion35.created_at.desc())
            .limit(50)
        )
    ]


@router.post("/scripts", status_code=201)
def script(
    data: ScriptRequest,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    limited("av35-script:" + user.id, 10, 3600)
    item = service.create_script(db, user, data)
    return {
        "id": item.id,
        "revision": item.revision,
        "content": item.content,
        "human_review_required": True,
    }


def dispatch(item):
    from ..worker import celery

    celery.send_task(
        "slax.production35.render", args=[item.id], task_id=item.id, queue="slax-video"
    )


def submit(item):
    try:
        dispatch(item)
    except Exception:
        # Durable queued job stays recoverable; never pretend it was rendered.
        return service.serialize(item) | {"dispatch": "unavailable_use_isolated_worker"}
    return service.serialize(item) | {"dispatch": "queued"}


@router.post("/demos", status_code=202)
def demo(
    data: DemoRequest,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    limited("av35-demo:" + user.id, 5, 3600)
    item = service.create_demo(db, user, data)
    return submit(item)


@router.post("/renders", status_code=202)
def render(
    data: RenderRequest,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    limited("av35-render:" + user.id, 10, 3600)
    script = db.get(ScriptVersion35, data.script_id)
    if not script:
        raise HTTPException(404, "Roteiro não encontrado.")
    item = service.enqueue(
        db, user, script, data.key, data.authorize_local_tts, data.synthetic_soundtrack
    )
    return submit(item)


@router.get("/jobs")
def jobs(user: User = Depends(current_user), db: Session = Depends(database)):
    return [
        service.serialize(j)
        for j in db.scalars(
            select(DemoJob35).order_by(DemoJob35.created_at.desc()).limit(50)
        )
    ]


def get(db, identifier):
    item = db.get(DemoJob35, identifier)
    if not item:
        raise HTTPException(404, "Demonstração não encontrada.")
    return item


@router.post("/jobs/{identifier}/cancel")
def cancel(
    identifier: str,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    item = get(db, identifier)
    service.cancel(db, user, item)
    return service.serialize(item)


@router.post("/jobs/{identifier}/recover")
def recover(
    identifier: str,
    user: User = Depends(roles("admin")),
    db: Session = Depends(database),
):
    from datetime import timedelta
    from ..platform.service import utc

    service.require_enabled()
    service.lock(db)
    item = get(db, identifier)
    if item.attempts >= 3 or not (
        item.state == "failed"
        or item.state == "running"
        and utc(item.heartbeat_at) < now() - timedelta(minutes=4)
    ):
        raise ProductionError("job_not_recoverable")
    item.state, item.error = "queued", None
    item.lease += 1
    service.audit(db, user.id, "recovery_requested", item.id)
    db.commit()
    return submit(item)


@router.get("/jobs/{identifier}/preview")
def preview(
    identifier: str, user: User = Depends(current_user), db: Session = Depends(database)
):
    item = get(db, identifier)
    if item.state not in (
        "awaiting_review",
        "demo_approved",
        "rejected",
        "changes_requested",
    ):
        raise HTTPException(409, "Prévia ainda não disponível.")
    return FileResponse(
        service.file_for(item),
        media_type="video/mp4",
        filename="social-slax-demo-" + item.id + ".mp4",
        content_disposition_type="inline",
    )


@router.post("/jobs/{identifier}/review")
def review(
    identifier: str,
    data: ReviewRequest,
    user: User = Depends(roles("admin")),
    db: Session = Depends(database),
):
    service.lock(db)
    item = get(db, identifier)
    if item.state != "awaiting_review":
        raise ProductionError("demo_not_awaiting_review")
    service.file_for(item)
    if data.action == "approve_demo":
        script = db.get(ScriptVersion35, item.script_id)
        service.current(db, script)
        if not script.synthetic:
            from ..automation37.gates import video_binding
            video_binding(db, script, item)
    if data.action == "approve_demo" and not data.watched:
        raise ProductionError("explicit_watched_acknowledgment_required")
    if data.sha256 != item.output.get("sha256"):
        raise ProductionError("review_hash_changed")
    item.state = {
        "approve_demo": "demo_approved",
        "reject": "rejected",
        "request_changes": "changes_requested",
    }[data.action]
    item.output = {
        **item.output,
        "human_approval": data.action == "approve_demo",
        "reviewer_id": user.id,
        "review_notes": data.notes,
        "publish_enabled": False,
    }
    service.audit(
        db,
        user.id,
        "human_" + data.action,
        item.id,
        {"sha256": data.sha256, "notes": data.notes, "publish_enabled": False},
    )
    db.commit()
    return service.serialize(item)
