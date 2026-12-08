from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..db import database
from ..models import User
from ..security import current_user, roles
from . import providers, service
from .contracts import CostUpdate, GenerationRequest, ReviewRequest
from .models import VideoAPIGeneration
from ..production35 import templates45

router = APIRouter(prefix="/api/videoapi", tags=["video-generation-39"])


def _row(db, identifier):
    row = db.get(VideoAPIGeneration, identifier)
    if not row:
        raise HTTPException(404, "Geração não encontrada.")
    return row


@router.get("/status")
def status(user: User = Depends(current_user), db: Session = Depends(database)):
    total = db.scalar(select(func.count()).select_from(VideoAPIGeneration))
    return {
        "enabled": service.enabled(),
        "providers": providers.catalog(),
        "generations": total,
        "real_calls_enabled": False,
        "paid_calls": 0,
        "credentials_required": True,
        "human_approval_required": True,
        "publish_enabled": False,
    }


@router.get("/providers")
def list_providers(user: User = Depends(current_user)):
    return {"providers": providers.catalog(), "real_calls_enabled": False}


@router.post("/generations", status_code=202)
def create(
    data: GenerationRequest,
    user: User = Depends(roles("admin")),
    db: Session = Depends(database),
):
    return service.serialize(service.create(db, user, data))


@router.get("/generations")
def history(
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    rows = list(
        db.scalars(
            select(VideoAPIGeneration)
            .order_by(VideoAPIGeneration.created_at.desc())
            .limit(50)
        )
    )
    return {"generations": [service.serialize(row) for row in rows]}


@router.get("/generations/{identifier}")
def detail(
    identifier: str,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    return service.serialize(_row(db, identifier))


@router.post("/generations/{identifier}/poll")
def poll(
    identifier: str,
    user: User = Depends(roles("admin")),
    db: Session = Depends(database),
):
    return service.serialize(service.poll(db, _row(db, identifier)))


@router.post("/generations/{identifier}/cancel")
def cancel(
    identifier: str,
    user: User = Depends(roles("admin")),
    db: Session = Depends(database),
):
    return service.serialize(service.cancel(db, user, _row(db, identifier)))


@router.post("/generations/{identifier}/retry")
def retry(
    identifier: str,
    user: User = Depends(roles("admin")),
    db: Session = Depends(database),
):
    return service.serialize(service.retry(db, user, _row(db, identifier)))

@router.post("/generations/{identifier}/cost")
def cost(
    identifier: str,
    data: CostUpdate,
    user: User = Depends(roles("admin")),
    db: Session = Depends(database),
):
    return service.serialize(
        service.record_cost(db, user, _row(db, identifier), data.actual_micro_usd, data.source)
    )


@router.post("/generations/{identifier}/review")
def review(
    identifier: str,
    data: ReviewRequest,
    user: User = Depends(roles("admin")),
    db: Session = Depends(database),
):
    return service.serialize(
        service.review(db, user, _row(db, identifier), data.action, data.notes)
    )

@router.get("/local-templates")
def local_templates(user: User = Depends(current_user)):
    return {
        "templates": templates45.catalog(),
        "renderer": "local_ffmpeg",
        "external_api": False,
        "human_approval_required": True,
        "publish_enabled": False,
    }
