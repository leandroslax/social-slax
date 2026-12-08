from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..db import database
from ..models import User
from ..security import current_user, roles
from . import providers, service
from .contracts import ConnectBegin, ConnectCallback, PublicationCreate
from .errors import SocialError
from .models import SocialPublication

router = APIRouter(prefix="/api/social", tags=["social-40"])


@router.get("/status")
def status(user: User = Depends(current_user), db: Session = Depends(database)):
    total = db.scalar(select(func.count()).select_from(SocialPublication))
    return {
        "enabled": service.enabled(),
        "platforms": providers.catalog(),
        "publications": total,
        "real_publish_enabled": False,
        "paid_calls": 0,
        "oauth_mode": "mock",
        "human_approval_required": True,
    }


@router.get("/connections")
def connections(user: User = Depends(current_user), db: Session = Depends(database)):
    return {"connections": service.list_connections(db), "real_publish_enabled": False}


@router.post("/connections/{platform}/begin")
def begin(
    platform: str,
    data: ConnectBegin,
    user: User = Depends(roles("admin")),
    db: Session = Depends(database),
):
    return service.begin(db, user, platform, data.redirect_uri)


@router.post("/connections/{platform}/callback")
def callback(
    platform: str,
    data: ConnectCallback,
    user: User = Depends(roles("admin")),
    db: Session = Depends(database),
):
    return service.callback(db, user, platform, data.state, data.code, data.account_label)


@router.post("/connections/{platform}/disconnect")
def disconnect(
    platform: str,
    user: User = Depends(roles("admin")),
    db: Session = Depends(database),
):
    return service.disconnect(db, user, platform)


@router.post("/publications", status_code=201)
def create_publication(
    data: PublicationCreate,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    return service.serialize(service.create_publication(db, user, data))


@router.get("/publications")
def publications(
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    rows = list(
        db.scalars(
            select(SocialPublication)
            .order_by(SocialPublication.created_at.desc())
            .limit(50)
        )
    )
    return {"publications": [service.serialize(row) for row in rows]}


def _row(db, identifier):
    try:
        return service._get(db, identifier)
    except SocialError as exc:
        raise HTTPException(404, "Publicação não encontrada.") from exc


@router.get("/publications/{identifier}")
def publication(
    identifier: str,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    return service.serialize(_row(db, identifier))


@router.post("/publications/{identifier}/dispatch")
def dispatch(
    identifier: str,
    user: User = Depends(roles("admin")),
    db: Session = Depends(database),
):
    return service.serialize(service.dispatch(db, user, identifier))


@router.post("/publications/{identifier}/cancel")
def cancel(
    identifier: str,
    user: User = Depends(roles("admin")),
    db: Session = Depends(database),
):
    return service.serialize(service.cancel(db, user, identifier))


@router.post("/publications/{identifier}/reconcile")
def reconcile(
    identifier: str,
    user: User = Depends(roles("admin")),
    db: Session = Depends(database),
):
    return service.reconcile(db, user, identifier)
