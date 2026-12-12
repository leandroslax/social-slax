from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..audiovisual.contracts import Contract
from ..db import database
from ..models import User
from ..security import roles
from . import service
from .models import Feed

router = APIRouter(prefix="/api/feeds", tags=["feeds"])


class FeedIn(Contract):
    name: str = Field(default="", max_length=120)
    url: str = Field(min_length=10, max_length=500)
    interval_minutes: int = Field(default=360, ge=15, le=10080)
    publish: bool = True
    watermark: bool = True
    captions: bool = False
    orientation: Literal["vertical", "original"] = "vertical"
    fit: Literal["crop", "pad"] = "crop"
    text: str = Field(default="", max_length=2000)


def _out(feed):
    return {"id": feed.id, "name": feed.name, "url": feed.url, "platform": feed.platform,
            "interval_minutes": feed.interval_minutes, "active": feed.active, "publish": feed.publish,
            "watermark": feed.watermark, "captions": feed.captions, "orientation": feed.orientation,
            "fit": feed.fit, "last_run_at": feed.last_run_at.isoformat() if feed.last_run_at else "",
            "last_state": feed.last_state, "last_error": feed.last_error, "job_id": feed.job_id,
            "job_state": "", "job_stage": ""}


@router.get("")
def list_feeds(user: User = Depends(roles("admin", "editor")), db: Session = Depends(database)):
    rows = list(db.scalars(select(Feed).order_by(Feed.created_at.desc())))
    from ..editorialpro.models import Job
    items = []
    for row in rows:
        data = _out(row)
        if row.job_id:
            job = db.get(Job, row.job_id)
            if job:
                data["job_state"] = job.state
                data["job_stage"] = (job.result or {}).get("stage", "")
                data["job_error"] = job.error or ""
        items.append(data)
    from ..localjobs.models import LocalJob
    local = list(db.scalars(select(LocalJob).order_by(LocalJob.created_at.desc()).limit(50)))
    from ..editorialpro.models import Job
    local_items = []
    for item in local:
        job = db.scalar(select(Job).where(Job.key == "local:" + item.id))
        receipt = (job.result or {}).get("receipt", {}) if job else {}
        local_items.append({"id": item.id, "url": item.url, "status": item.status, "error": item.error,
                            "title": item.title, "job_state": job.state if job else "",
                            "job_stage": (job.result or {}).get("stage", "") if job else "",
                            "published_url": receipt.get("url", "")})
    return {"items": items, "local": local_items}


@router.post("", status_code=201)
def create_feed(data: FeedIn, user: User = Depends(roles("admin")), db: Session = Depends(database)):
    try:
        url, platform = __import__("app.reshare48.linkdownload", fromlist=["canonical"]).canonical(data.url)
    except Exception:
        raise HTTPException(422, "Link não suportado para captação automática.") from None
    feed = Feed(name=data.name, url=url, platform=platform, interval_minutes=data.interval_minutes,
                publish=data.publish, watermark=data.watermark, captions=data.captions,
                orientation=data.orientation, fit=data.fit, text=data.text, created_by=user.id)
    db.add(feed)
    db.commit()
    return _out(feed)


@router.delete("/{identifier}")
def delete_feed(identifier: str, user: User = Depends(roles("admin")), db: Session = Depends(database)):
    feed = db.get(Feed, identifier)
    if not feed:
        raise HTTPException(404, "Agendamento não encontrado.")
    db.delete(feed)
    db.commit()
    return {"deleted": identifier}


@router.post("/{identifier}/run")
def run_now(identifier: str, user: User = Depends(roles("admin")), db: Session = Depends(database)):
    feed = db.get(Feed, identifier)
    if not feed:
        raise HTTPException(404, "Agendamento não encontrado.")
    try:
        return service.run_feed(db, feed)
    except Exception as exc:
        feed.last_state = "failed"
        feed.last_error = str(exc)[:500]
        db.commit()
        raise HTTPException(422, str(exc)[:200]) from None


class CampaignIn(Contract):
    theme: str = Field(default="GTA", max_length=80)
    links: list[str] = Field(min_length=1, max_length=10)
    publish: bool = True
    watermark: bool = True
    captions: bool = True
    orientation: Literal["vertical", "original"] = "vertical"
    fit: Literal["crop", "pad"] = "crop"
    text: str = Field(default="", max_length=2000)


@router.post("/campaign", status_code=201)
def campaign(data: CampaignIn, user: User = Depends(roles("admin")), db: Session = Depends(database)):
    created = []
    for index, link in enumerate(data.links, start=1):
        link = link.strip()
        if not link:
            continue
        try:
            url, platform = __import__("app.reshare48.linkdownload", fromlist=["canonical"]).canonical(link)
        except Exception:
            continue
        feed = Feed(name=f"{data.theme} #{index}", url=url, platform=platform, interval_minutes=10080,
                    publish=data.publish, watermark=data.watermark, captions=data.captions,
                    orientation=data.orientation, fit=data.fit, text=data.text or f"Publique este vídeo de {data.theme}.",
                    created_by=user.id)
        db.add(feed); db.commit()
        from ..worker import celery
        celery.send_task("slax.feeds.run", args=[feed.id], queue="slax-video")
        created.append(_out(feed))
    if not created:
        raise HTTPException(422, "Nenhum link válido.")
    return {"items": created}


class SearchIn(Contract):
    query: str = Field(min_length=2, max_length=120)
    platforms: list[str] = Field(default_factory=lambda: ["youtube"])


@router.post("/search")
def search(data: SearchIn, user: User = Depends(roles("admin", "editor"))):
    import json
    from pathlib import Path
    import httpx
    from ..config import settings
    items, warnings = [], []
    if "youtube" in data.platforms:
        try:
            key = (Path(settings().pro_secret_dir) / "youtube_data_api_key").read_text().strip()
            with httpx.Client(timeout=15, trust_env=False) as client:
                response = client.get("https://www.googleapis.com/youtube/v3/search",
                    params={"part": "snippet", "q": data.query, "type": "video", "maxResults": 10,
                            "relevanceLanguage": "pt", "regionCode": "BR"}, headers={"X-Goog-Api-Key": key})
            if response.status_code != 200:
                raise ValueError("cota/permissão")
            for row in response.json().get("items", []):
                vid = (row.get("id") or {}).get("videoId")
                if not vid:
                    continue
                snippet = row.get("snippet") or {}
                items.append({"platform": "youtube", "title": snippet.get("title", ""),
                              "channel": snippet.get("channelTitle", ""),
                              "url": "https://www.youtube.com/watch?v=" + vid})
        except Exception as exc:
            warnings.append("YouTube: busca indisponível (" + str(exc)[:60] + ")")
    if "x" in data.platforms:
        warnings.append("X: API de busca paga não configurada")
    if "instagram" in data.platforms:
        warnings.append("Instagram: API/conta não configurada")
    if "google" in data.platforms:
        try:
            import httpx
            from pathlib import Path
            key = (Path("/connections/google_key")).read_text().strip()
            cx = (Path("/connections/google_cx")).read_text().strip()
            with httpx.Client(timeout=15, trust_env=False) as client:
                response = client.get("https://www.googleapis.com/customsearch/v1",
                    params={"key": key, "cx": cx, "q": data.query, "num": 10})
            if response.status_code != 200:
                raise ValueError("cota/chave")
            import re as _re
            for row in response.json().get("items", []):
                link = row.get("link", "")
                if not _re.search(r"(x\.com|twitter\.com|instagram\.com|youtube\.com|youtu\.be)", link):
                    continue
                items.append({"platform": "google", "title": row.get("title", ""),
                              "channel": row.get("displayLink", ""), "url": link})
        except Exception as exc:
            warnings.append("Google: busca indisponível (" + str(exc)[:60] + ")")
    return {"items": items, "warnings": warnings}
