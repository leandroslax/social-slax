from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..automation37.models import Run37
from ..db import database
from ..models import User
from ..security import current_user, roles
from . import service

router = APIRouter(prefix="/api/editorial41", tags=["editorial-flow-41"])


@router.get("/overview")
def overview(user: User = Depends(current_user), db: Session = Depends(database)):
    return service.overview(db)


@router.get("/pipeline/{run_id}")
def pipeline(
    run_id: str,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    run = db.get(Run37, run_id)
    if not run:
        raise HTTPException(404, "Execução não encontrada.")
    return service.pipeline(db, run)


@router.get("/pipeline/{run_id}/gate")
def gate(
    run_id: str,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    run = db.get(Run37, run_id)
    if not run:
        raise HTTPException(404, "Execução não encontrada.")
    return service.publish_gate(db, run)


@router.get("/metrics")
def metrics(
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    return service.metrics(db)
