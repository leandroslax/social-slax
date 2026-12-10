from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..audiovisual.contracts import Contract
from ..config import settings
from ..db import database
from ..models import User
from ..security import roles
from . import service
from .models import LongClip, LongVideo

router = APIRouter(prefix="/api/longcuts", tags=["long-cuts"])


class PlanIn(Contract):
    count: int = Field(ge=3, le=10)
    seconds: int = Field(ge=5, le=60)
    scene_aware: bool = False
    speech_aware: bool = False
    captions: bool = False


def _video(db, identifier):
    row = db.get(LongVideo, identifier)
    if not row:
        raise HTTPException(404, "Vídeo não encontrado.")
    return row


def _serialize(video, clips=None):
    data = {
        "id": video.id, "title": video.title, "duration": video.duration,
        "width": video.width, "height": video.height, "size": video.size,
        "status": video.status, "stage": video.stage, "progress": video.progress, "error": video.error,
        "created_at": video.created_at.isoformat(),
    }
    if clips is not None:
        data["clips"] = [
            {"id": c.id, "position": c.position, "start": c.start, "end": c.end,
             "status": c.status, "error": c.error,
             "has_output": bool(c.preview_path)}
            for c in clips
        ]
    return data


@router.get("/videos")
def list_videos(user: User = Depends(roles("admin", "editor")), db: Session = Depends(database)):
    rows = list(db.scalars(select(LongVideo).order_by(LongVideo.created_at.desc()).limit(30)))
    return {"videos": [_serialize(v) for v in rows]}


@router.post("/videos", status_code=201)
def upload(
    file: UploadFile = File(...),
    title: str = Form(""),
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    try:
        video = service.upload(db, user, file, title)
    except ValueError as exc:
        code = str(exc)
        status = 413 if code == "file_too_large" else 422
        raise HTTPException(status, code) from None
    return _serialize(video)


@router.post("/videos/{identifier}/plan", status_code=201)
def plan(
    identifier: str, data: PlanIn,
    user: User = Depends(roles("admin", "editor")), db: Session = Depends(database),
):
    video = _video(db, identifier)
    try:
        clips = service.plan(db, user, video, data.count, data.seconds, data.scene_aware, data.speech_aware, data.captions)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from None
    if settings().environment == "production":
        from ..worker import celery
        celery.send_task("slax.longcuts.render", args=[video.id], queue="slax-video")
    else:
        service.render_all(db, video.id)
        clips = list(db.scalars(select(LongClip).where(LongClip.video_id == video.id).order_by(LongClip.position)))
    return _serialize(video, clips)


@router.get("/videos/{identifier}")
def detail(identifier: str, user: User = Depends(roles("admin", "editor")), db: Session = Depends(database)):
    video = _video(db, identifier)
    clips = list(db.scalars(select(LongClip).where(LongClip.video_id == video.id).order_by(LongClip.position)))
    return _serialize(video, clips)


@router.get("/clips/{identifier}/preview")
def preview(identifier: str, user: User = Depends(roles("admin", "editor")), db: Session = Depends(database)):
    clip = db.get(LongClip, identifier)
    if not clip or not clip.preview_path:
        raise HTTPException(404, "Prévia indisponível.")
    return FileResponse(clip.preview_path, media_type="video/mp4")


@router.get("/clips/{identifier}/download")
def download_clip(identifier: str, user: User = Depends(roles("admin", "editor")), db: Session = Depends(database)):
    clip = db.get(LongClip, identifier)
    if not clip or not clip.path:
        raise HTTPException(404, "Arquivo indisponível.")
    return FileResponse(clip.path, media_type="video/mp4", filename=f"r4dar-corte-{clip.position + 1}.mp4")


@router.post("/clips/{identifier}/share")
def share_clip(identifier: str, user: User = Depends(roles("admin", "editor")), db: Session = Depends(database)):
    from ..signing import make
    clip = db.get(LongClip, identifier)
    if not clip or not clip.path:
        raise HTTPException(404, "Arquivo indisponível.")
    token, exp = make("longcut", clip.id)
    return {"url": "/api/public-download/" + token, "expires_at": exp}
