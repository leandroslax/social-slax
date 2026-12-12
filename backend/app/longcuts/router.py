from typing import Literal

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from pathlib import Path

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
    fit: Literal['crop','blur','pad'] = 'crop'


def _video(db, identifier):
    row = db.get(LongVideo, identifier)
    if not row:
        raise HTTPException(404, "Vídeo não encontrado.")
    return row


def _serialize(video, clips=None):
    data = {
        "id": video.id, "title": video.title, "duration": video.duration,
        "width": video.width, "height": video.height, "size": video.size,
        "status": video.status, "stage": video.stage, "progress": video.progress, "error": video.error, "source_url": video.source_url,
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


@router.post("/import", status_code=201)
def import_video(
    file: UploadFile = File(...),
    title: str = Form(""),
    source_url: str = Form(""),
    request: Request = None,
    db: Session = Depends(database),
):
    import hmac
    from pathlib import Path
    token = request.headers.get("x-import-token", "")
    try:
        expected = Path("/run/secrets/longcuts_import_token").read_text().strip()
    except OSError:
        expected = ""
    if not expected or not hmac.compare_digest(token, expected):
        raise HTTPException(403, "Token de importação inválido.")
    try:
        video = service.import_file(db, user_from_token(db), file, title, source_url)
    except ValueError as exc:
        raise HTTPException(413 if str(exc) == "file_too_large" else 422, str(exc)) from None
    return _serialize(video)


def user_from_token(db):
    from ..models import User
    row = db.scalar(select(User).where(User.role == "admin", User.active.is_(True)).limit(1))
    if not row:
        raise HTTPException(403, "Nenhum administrador ativo para importar.")
    return row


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
        clips = service.plan(db, user, video, data.count, data.seconds, data.scene_aware, data.speech_aware, data.captions, data.fit)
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


@router.get("/videos/{identifier}/source")
def source(identifier: str, user: User = Depends(roles("admin", "editor")), db: Session = Depends(database)):
    video = _video(db, identifier)
    if not video.path:
        raise HTTPException(404, "Arquivo indisponível.")
    return FileResponse(video.path, media_type="video/mp4")


@router.get("/clips")
def list_clips(user: User = Depends(roles("admin", "editor")), db: Session = Depends(database)):
    rows = db.execute(
        select(LongClip, LongVideo.title).join(LongVideo, LongVideo.id == LongClip.video_id)
        .where(LongClip.status == "done").order_by(LongClip.id.desc()).limit(50)
    ).all()
    return {"items": [
        {"id": clip.id, "label": f"{title[:40]} · Corte {clip.position + 1} · {int(clip.end - clip.start)}s",
         "duration": round(clip.end - clip.start, 1)} for clip, title in rows
    ]}


@router.get("/clips/{identifier}/poster")
def poster(identifier: str, user: User = Depends(roles("admin", "editor")), db: Session = Depends(database)):
    clip = db.get(LongClip, identifier)
    if not clip or not clip.preview_path:
        raise HTTPException(404, "Capa indisponível.")
    target = Path(clip.preview_path).parent / (clip.id + ".jpg")
    if not target.exists():
        raise HTTPException(404, "Capa indisponível.")
    return FileResponse(target, media_type="image/jpeg")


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
