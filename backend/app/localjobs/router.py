import hmac
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from pydantic import Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..audiovisual.contracts import Contract
from ..db import database
from ..longcuts import service as longcuts
from ..models import User
from ..security import roles
from ..worker import celery
from .models import LocalJob

router = APIRouter(prefix="/api/local-jobs", tags=["local-jobs"])


def _token(request: Request):
    expected = Path("/run/secrets/longcuts_import_token").read_text().strip()
    if not hmac.compare_digest(request.headers.get("x-import-token", ""), expected):
        raise HTTPException(403, "Token inválido.")


class JobsIn(Contract):
    urls: list[str] = Field(min_length=1, max_length=20)
    publish: bool = True
    watermark: bool = True
    captions: bool = True
    orientation: str = "vertical"
    fit: str = "crop"
    text: str = Field(default="Publique com descrição jovem e hashtags do jogo.", max_length=2000)


def _out(job):
    return {"id": job.id, "url": job.url, "status": job.status, "error": job.error,
            "title": job.title, "source_id": job.source_id, "publish": job.publish}


@router.get("")
def list_jobs(user: User = Depends(roles("admin", "editor")), db: Session = Depends(database)):
    rows = list(db.scalars(select(LocalJob).order_by(LocalJob.created_at.desc()).limit(50)))
    return {"items": [_out(row) for row in rows]}


@router.post("", status_code=201)
def create_jobs(data: JobsIn, user: User = Depends(roles("admin", "editor")), db: Session = Depends(database)):
    created = []
    for link in data.urls:
        link = link.strip()
        if not link:
            continue
        job = LocalJob(url=link, publish=data.publish, watermark=data.watermark, captions=data.captions,
                       orientation=data.orientation, fit=data.fit, text=data.text, created_by=user.id)
        db.add(job); db.commit(); created.append(_out(job))
    return {"items": created}


@router.post("/claim")
def claim(request: Request, db: Session = Depends(database)):
    _token(request)
    job = db.scalar(select(LocalJob).where(LocalJob.status == "pending").order_by(LocalJob.created_at).limit(1))
    if not job:
        return {"job": None}
    job.status = "claimed"
    db.commit()
    return {"job": _out(job)}


@router.post("/{identifier}/upload", status_code=201)
def upload(identifier: str, request: Request, file: UploadFile = File(...), title: str = Form(""),
           db: Session = Depends(database)):
    _token(request)
    job = db.get(LocalJob, identifier)
    if not job:
        raise HTTPException(404, "Job local não encontrado.")
    admin = db.scalar(select(User).where(User.role == "admin", User.active.is_(True)).limit(1))
    video = longcuts.import_file(db, admin, file, title or job.title or "Vídeo local", job.url)
    job.video_id = video.id
    job.title = video.title
    job.status = "uploaded"
    db.commit()
    if job.publish:
        from ..publishing import workflow
        from ..reshare48.models import ReshareSource
        source = ReshareSource(title=video.title[:200], origin="local", path=video.path, author="R4DAR",
                               rights_class="third_party_unauthorized", rights_status="confirmed", mode="real",
                               duration=video.duration, width=video.width, height=video.height, bytes=video.size,
                               created_by=admin.id)
        db.add(source); db.commit()
        from ..editorialpro.models import Job
        publish_job = Job(kind="publish_chat", key="local:" + job.id, state="queued", created_by=admin.id,
                          payload={"text": job.text, "source_id": source.id, "publish": True, "rights_confirmed": True,
                                   "rights_declared": True, "watermark": job.watermark, "captions": job.captions,
                                   "orientation": job.orientation, "fit": job.fit, "mode": "publish", "targets": ["youtube"], "long_form": video.duration > 180.1},
                          result={"source_id": source.id, "stage": "queued"})
        db.add(publish_job); db.commit()
        job.source_id = source.id
        db.commit()
        celery.send_task("slax.publishing.execute", args=[publish_job.id], queue="slax-video")
    return _out(job)


@router.post("/{identifier}/fail")
def fail(identifier: str, request: Request, data: dict, db: Session = Depends(database)):
    _token(request)
    job = db.get(LocalJob, identifier)
    if not job:
        raise HTTPException(404, "Job local não encontrado.")
    job.status = "failed"
    job.error = str(data.get("error", ""))[:500]
    db.commit()
    return _out(job)
