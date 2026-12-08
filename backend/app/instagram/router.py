from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..db import database
from ..models import User
from ..security import current_user, roles, limited
from ..platform.models import Publication
from .preparation import preparation, preflight

router = APIRouter(prefix="/api/instagram", tags=["instagram-preparation"])


@router.get("/preparation")
def status(user: User = Depends(current_user)):
    return preparation()


@router.get("/publications/{identifier}/preflight")
def publication_preflight(
    identifier: str,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    limited("instagram-preflight:" + user.id, 30, 900)
    if len(identifier) > 36:
        raise HTTPException(422, "Identificador inválido.")
    item = db.get(Publication, identifier)
    if not item:
        raise HTTPException(404, "Rascunho não encontrado.")
    return preflight(db, item)
