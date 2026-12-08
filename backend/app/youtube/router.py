from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..audiovisual.contracts import Contract
from ..db import database
from ..models import User
from ..security import current_user, roles
from . import service
from .models import YouTubeUpload

router = APIRouter(prefix="/api/youtube", tags=["youtube-46"])


class UploadRequest(Contract):
    key: str = Field(min_length=8, max_length=80, pattern=r"^[A-Za-z0-9:_-]+$")
    title: str = Field(min_length=5, max_length=100)
    description: str = Field(default="", max_length=5000)
    tags: list[str] = Field(default_factory=list, max_length=30)
    video_ref: str = Field(min_length=3, max_length=300)


class Callback(Contract):
    state: str = Field(min_length=20, max_length=200)
    code: str = Field(min_length=8, max_length=200)
    channel_name: str = Field(default="R4DAR", min_length=2, max_length=100)
    channel_handle: str = Field(default="@r4darbrasil", min_length=2, max_length=100)


@router.get("/status")
def status(user: User = Depends(current_user), db: Session = Depends(database)):
    return service.status(db)


@router.post("/connections/begin")
def begin(user: User = Depends(roles("admin")), db: Session = Depends(database)):
    return service.begin(db, user)


@router.post("/connections/callback")
def callback(
    data: Callback,
    user: User = Depends(roles("admin")),
    db: Session = Depends(database),
):
    return service.callback(db, user, data.state, data.code, data.channel_name, data.channel_handle)


@router.post("/connections/disconnect")
def disconnect(user: User = Depends(roles("admin")), db: Session = Depends(database)):
    return service.disconnect(db, user)


@router.post("/uploads", status_code=201)
def create_upload(
    data: UploadRequest,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    return service.serialize_upload(service.prepare_upload(db, user, data))


@router.get("/uploads")
def uploads(user: User = Depends(roles("admin", "editor")), db: Session = Depends(database)):
    rows = list(
        db.scalars(select(YouTubeUpload).order_by(YouTubeUpload.created_at.desc()).limit(50))
    )
    return {"uploads": [service.serialize_upload(row) for row in rows]}


@router.post("/uploads/{identifier}/dispatch")
def dispatch(
    identifier: str,
    user: User = Depends(roles("admin")),
    db: Session = Depends(database),
):
    return service.serialize_upload(service.dispatch(db, user, identifier))


@router.post("/uploads/{identifier}/cancel")
def cancel(
    identifier: str,
    user: User = Depends(roles("admin")),
    db: Session = Depends(database),
):
    return service.serialize_upload(service.cancel(db, user, identifier))
