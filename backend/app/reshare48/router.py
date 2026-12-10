from typing import Literal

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
from .errors import ReshareError
from .models import ReshareJob, ReshareSource

router = APIRouter(prefix="/api/reshare48", tags=["reshare-48"])


class UrlIn(Contract):
    url: str = Field(min_length=10, max_length=500, pattern=r"^https://")
    title: str = Field(default="", max_length=200)
    author: str = Field(default="", max_length=160)


class JobIn(Contract):
    template: Literal["reels", "shorts", "tiktok", "facebook"] = "reels"
    config: dict = Field(default_factory=dict)


def _source(db, identifier):
    row = db.get(ReshareSource, identifier)
    if not row:
        raise HTTPException(404, "Fonte não encontrada.")
    return row


def _job(db, identifier):
    row = db.get(ReshareJob, identifier)
    if not row:
        raise HTTPException(404, "Job não encontrado.")
    return row


def _serialize_source(row):
    return {
        "id": row.id, "title": row.title, "origin": row.origin, "url": row.url,
        "author": row.author, "license": row.license, "evidence": row.evidence,
        "rights_class": row.rights_class, "rights_status": row.rights_status,
        "caption": row.caption, "mode": row.mode, "duration": row.duration, "width": row.width, "height": row.height,
        "sha256": row.sha256, "bytes": row.bytes, "theme": row.theme,
        "created_at": row.created_at.isoformat(),
    }


def _serialize_job(db, row):
    source = db.get(ReshareSource, row.source_id)
    ok, reason = service.rights_ok(source, db, row.template)
    download_url = None
    try:
        service.download_file(row, source, db)
        download_url = f"/api/reshare48/jobs/{row.id}/download"
    except ReshareError:
        pass
    return {
        "id": row.id, "source_id": row.source_id, "template": row.template,
        "config": row.config, "editorial": row.editorial, "status": row.status,
        "progress": row.progress, "state": row.state, "engine": row.engine,
        "error": row.error, "has_output": bool(row.output_path),
        "real_output": row.engine == "ffmpeg" and bool(row.output_path),
        "download_url": download_url,
        "created_at": row.created_at.isoformat(), "approved_at": row.approved_at.isoformat() if row.approved_at else None,
        "rights": {"ok": ok, "reason": reason},
        "can_approve": row.status == "done" and ok,
        "can_export": row.state == "approved" and ok,
        "source": _serialize_source(source),
    }


def _dispatch(db, job):
    if settings().environment == "production":
        from ..worker import celery
        celery.send_task("slax.reshares.render", args=[job.id], queue="slax-video")
    else:
        service.render_job(db, job.id)


@router.get("/sources")
def sources(user: User = Depends(roles("admin", "editor")), db: Session = Depends(database)):
    rows = list(db.scalars(select(ReshareSource).order_by(ReshareSource.created_at.desc()).limit(50)))
    return {"sources": [_serialize_source(row) for row in rows], "mode_note": "FFmpeg real no worker; testes locais usam render simulado."}


@router.post("/sources", status_code=201)
def upload(
    file: UploadFile = File(...),
    title: str = Form(""),
    author: str = Form(""),
    license: str = Form(""),
    evidence: str = Form(""),
    rights_class: Literal["own", "licensed", "authorized", "third_party_unauthorized"] = Form("third_party_unauthorized"),
    theme: str = Form(""),
    caption: str = Form("", max_length=2200),
    original_url: str = Form("", max_length=500),
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    class _Data:
        pass
    d = _Data()
    d.title, d.author, d.license, d.evidence = title, author, license, evidence
    d.rights_class, d.theme, d.caption = rights_class, theme, caption
    d.original_url = original_url
    row = service.import_upload(db, user, file, d)
    return _serialize_source(row)


class RightsIn(Contract):
    rights_class: Literal["own", "licensed", "authorized", "third_party_unauthorized"] | None = None
    rights_status: Literal["pending", "confirmed", "refused"] | None = None
    evidence: str | None = Field(default=None, max_length=2000)
    license: str | None = Field(default=None, max_length=80)


@router.patch("/sources/{identifier}/rights")
def update_rights(
    identifier: str, data: RightsIn,
    user: User = Depends(roles("admin")), db: Session = Depends(database),
):
    row = _source(db, identifier)
    before = {"class": row.rights_class, "status": row.rights_status}
    if data.rights_class is not None:
        row.rights_class = data.rights_class
    if data.rights_status is not None:
        row.rights_status = data.rights_status
    if data.evidence is not None:
        row.evidence = data.evidence
    if data.license is not None:
        row.license = data.license
    ok, reason = service.rights_ok(row, db)
    service._audit(db, user, "reshare.rights_updated", row.id, {
        "before": before, "after": {"class": row.rights_class, "status": row.rights_status},
        "fields": sorted(data.model_fields_set), "evidence_present": bool(row.evidence.strip()),
    })
    db.commit()
    return _serialize_source(row) | {"rights": {"ok": ok, "reason": reason}}


@router.post("/sources/url", status_code=202)
def import_url(data: UrlIn, user: User = Depends(roles("admin", "editor")), db: Session = Depends(database)):
    from . import linkdownload
    from ..editorialpro import service as pro
    from ..editorialpro.router import dispatch, job_dict, boundary
    from ..editorialpro.models import Job
    from ..security import limited
    if not linkdownload.enabled():
        raise HTTPException(409, "Download por link desabilitado.")
    pro.require()
    url, platform = boundary(linkdownload.canonical, data.url)
    existing = db.scalar(select(Job).where(Job.kind == "link_import", Job.key == linkdownload.key(url)))
    if existing:
        return job_dict(existing)
    limited("link-download:daily", 10, 86400)
    row = pro.enqueue(db, user, "link_import", linkdownload.key(url), {"url": url, "platform": platform})
    dispatch(row)
    db.refresh(row)
    return job_dict(row)


@router.get("/link-downloads")
def link_downloads(user: User = Depends(roles("admin", "editor")), db: Session = Depends(database)):
    from ..editorialpro.models import Job
    from ..editorialpro.router import job_dict
    from .linkdownload import enabled
    rows = db.scalars(select(Job).where(Job.kind == "link_import").order_by(Job.created_at.desc()).limit(30))
    return {"enabled": enabled(), "downloads": [job_dict(row) | {"url": row.payload["url"]} for row in rows]}


@router.get("/jobs")
def jobs(source_id: str | None = None, user: User = Depends(roles("admin", "editor")), db: Session = Depends(database)):
    return {"jobs": [_serialize_job(db, row) for row in service.history(db, source_id)]}


@router.post("/sources/{identifier}/jobs", status_code=201)
def create_job(
    identifier: str, data: JobIn,
    user: User = Depends(roles("admin", "editor")), db: Session = Depends(database),
):
    source = _source(db, identifier)
    job = service.create_job(db, user, source, data.template, data.config)
    job.editorial = service.editorial(source, job.template)
    db.commit()
    _dispatch(db, job)
    db.refresh(job)
    return _serialize_job(db, job)


@router.get("/jobs/{identifier}")
def job(identifier: str, user: User = Depends(roles("admin", "editor")), db: Session = Depends(database)):
    return _serialize_job(db, _job(db, identifier))


@router.post("/jobs/{identifier}/analyze")
def analyze(identifier: str, user: User = Depends(roles("admin", "editor")), db: Session = Depends(database)):
    row = _job(db, identifier)
    source = db.get(ReshareSource, row.source_id)
    row.editorial = service.editorial(source, row.template)
    db.commit()
    return {"editorial": row.editorial}


@router.post("/jobs/{identifier}/render")
def render(identifier: str, user: User = Depends(roles("admin")), db: Session = Depends(database)):
    row = _job(db, identifier)
    row.state, row.status, row.error = "queued", "queued", ""
    db.commit()
    _dispatch(db, row)
    db.refresh(row)
    return _serialize_job(db, row)


@router.post("/jobs/{identifier}/approve")
def approve(identifier: str, user: User = Depends(roles("admin")), db: Session = Depends(database)):
    row = _job(db, identifier)
    source = db.get(ReshareSource, row.source_id)
    service.approve(db, user, row, source)
    return _serialize_job(db, row)


@router.post("/jobs/{identifier}/export")
def export(identifier: str, user: User = Depends(roles("admin")), db: Session = Depends(database)):
    row = _job(db, identifier)
    source = db.get(ReshareSource, row.source_id)
    service.export(db, user, row, source)
    real = row.engine == "ffmpeg"
    return _serialize_job(db, row) | {
        "published": False, "simulated": not real,
        "note": "Arquivo renderizado localmente; não publicado." if real else "Exportação simulada; sem arquivo final renderizado e sem publicação.",
    }


@router.get("/jobs/{identifier}/download")
def download(identifier: str, user: User = Depends(roles("admin", "editor")), db: Session = Depends(database)):
    row = _job(db, identifier)
    path = service.download_file(row, db.get(ReshareSource, row.source_id), db)
    return FileResponse(path, media_type="video/mp4", filename=f"reshare-{row.id}.mp4")


@router.get("/jobs/{identifier}/preview")
def preview(identifier: str, user: User = Depends(roles("admin", "editor")), db: Session = Depends(database)):
    row = _job(db, identifier)
    if not row.preview_path:
        raise HTTPException(404, "Prévia ainda não gerada.")
    return FileResponse(service.media_file(row.preview_path), media_type="video/mp4", filename=f"preview-{row.id}.mp4")


@router.post("/jobs/{identifier}/share")
def share(identifier: str, user: User = Depends(roles("admin", "editor")), db: Session = Depends(database)):
    from ..signing import make
    row = _job(db, identifier)
    if not row.output_path:
        raise HTTPException(404, "Arquivo ainda não gerado.")
    token, exp = make("reshare", row.id)
    return {"url": "/api/public-download/" + token, "expires_at": exp}


@router.post("/covers", status_code=201)
def upload_cover(file: UploadFile = File(...), user: User = Depends(roles("admin", "editor"))):
    import secrets
    from pathlib import Path
    from ..config import settings
    suffix = ".png" if (file.filename or "").lower().endswith(".png") else ".jpg"
    folder = Path("/data/media/covers")
    folder.mkdir(parents=True, exist_ok=True)
    identifier = secrets.token_hex(16)
    target = folder / (identifier + suffix)
    data = file.file.read(3 * 1024 * 1024 + 1)
    if len(data) > 3 * 1024 * 1024:
        raise HTTPException(413, "Capa maior que 3 MB.")
    target.write_bytes(data)
    return {"cover_id": identifier + suffix}
