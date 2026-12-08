"""Conversational new video projects. Planning never grants rights or publishes."""

import copy
import hashlib
import re
from typing import Literal
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from pydantic import Field
from sqlalchemy import select, update
from sqlalchemy.orm import Session
from ..db import database
from ..models import Brief, EditorialSettings, User, now, uid
from ..security import current_user, limited, roles
from . import references, provider
from .models import Conversation
from .router import Contract, audit, digest, get, state

router = APIRouter(prefix="/api/editor-chat", tags=["video-conversacional"])


class CreateVideo(Contract):
    key: str = Field(min_length=8, max_length=80)
    command: str = Field(min_length=10, max_length=1500)
    links: list[str] = Field(default_factory=list, max_length=2)
    duration_seconds: Literal[15, 30, 45, 60] = 30
    platform: Literal["youtube_shorts", "instagram", "tiktok"] = "youtube_shorts"


class Revision(Contract):
    version: int = Field(ge=1)


class Snippet(Revision):
    excerpt: str = Field(min_length=40, max_length=1200)
    declaration: str = Field(min_length=20, max_length=500)


class Handoff(Revision):
    confirmed: bool


def project(obj):
    v = obj.content.get("video")
    if not v:
        raise HTTPException(409, "Esta conversa não é um projeto de vídeo novo.")
    return v


def save(db, obj, content, version):
    changed = db.execute(
        update(Conversation)
        .where(Conversation.id == obj.id, Conversation.version == version)
        .values(content=content, baseline=digest(content), version=version + 1)
    )
    if changed.rowcount != 1:
        db.rollback()
        raise HTTPException(
            409, "Projeto alterado em outra operação. Atualize antes de continuar."
        )
    db.expire(obj)


def current(obj, version):
    if obj.version != version:
        raise HTTPException(409, "O projeto mudou. Atualize antes de continuar.")


@router.post("/video-projects", status_code=201)
def create(
    data: CreateVideo,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    # Serialize admission in the current workspace only; no external calls inside lock.
    db.scalar(
        select(EditorialSettings).where(EditorialSettings.id == 1).with_for_update()
    )
    signature = digest(data.model_dump(exclude={"key"}))
    prior = db.scalar(
        select(Conversation).where(
            Conversation.created_by == user.id,
            Conversation.content["video"]["request_key"].as_string() == data.key,
        )
    )
    if prior:
        if project(prior)["request_hash"] != signature:
            raise HTTPException(409, "Chave reutilizada para outro projeto.")
        return state(db, prior)
    limited("video-chat-start:" + user.id, 10, 3600)
    urls = list(
        dict.fromkeys(
            data.links
            + [
                v.rstrip(".,;!?)")
                for v in re.findall(r'https://[^\s<>"\]]+', data.command)
            ]
        )
    )
    if len(urls) > 2:
        raise HTTPException(
            422, "Use até dois links por projeto para limitar o consumo."
        )
    refs = []
    for url in urls:
        try:
            references.checked_url(url)
        except references.FetchError:
            raise HTTPException(
                422, "Use links HTTPS públicos sem credenciais ou parâmetros sensíveis."
            ) from None
        refs.append(
            {
                "id": uid(),
                "url": url,
                "status": "pending",
                "title": "",
                "excerpt": "",
                "error": None,
            }
        )
    title = (
        re.sub(r"https://\S+", "", data.command).strip()[:160]
        or "Novo vídeo pela conversa"
    )
    content = {
        "title": title,
        "body": "",
        "sources": urls,
        "video": {
            "schema": 1,
            "request_key": data.key,
            "request_hash": signature,
            "instruction": data.command,
            "duration_seconds": data.duration_seconds,
            "platform": data.platform,
            "references": refs,
            "handoff_brief_id": None,
        },
    }
    obj = Conversation(
        title=title, content=content, baseline=digest(content), created_by=user.id
    )
    db.add(obj)
    db.flush()
    audit(db, user, "video_started", obj.id)
    db.commit()
    return state(db, obj)


@router.post("/conversations/{identifier}/references/{reference_id}/consult")
def consult(
    identifier: UUID,
    reference_id: UUID,
    data: Revision,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    obj = get(db, identifier)
    current(obj, data.version)
    content = copy.deepcopy(obj.content)
    v = project(obj)
    ref = next(
        (r for r in content["video"]["references"] if r["id"] == str(reference_id)),
        None,
    )
    if not ref:
        raise HTTPException(404, "Referência não encontrada neste projeto.")
    if ref["status"] in ("consulted", "user_supplied"):
        return state(db, obj)
    if v.get("handoff_brief_id"):
        raise HTTPException(
            409, "Pauta já encaminhada. Abra outro projeto para novas referências."
        )
    limited("video-chat-fetch:" + user.id, 8, 3600)
    # One bounded consultation globally; does not store URLs or page text in Redis.
    import secrets

    token = secrets.token_hex(16)
    try:
        cache = provider.shared_cache()
        admitted = cache.set("editorchat:reference-lock", token, nx=True, ex=100)
    except Exception:
        raise HTTPException(
            503, "Controle de consultas indisponível. Nenhum acesso externo realizado."
        ) from None
    if not admitted:
        raise HTTPException(
            409, "Há outra consulta em andamento. Tente novamente depois."
        )
    try:
        try:
            ref.update(
                references.consult(ref["url"]),
                status="consulted",
                error=None,
                consulted_at=now().isoformat(),
                verified=False,
                rights="not_granted",
            )
        except references.FetchError as e:
            ref.update(
                status="blocked", error=e.code, verified=False, rights="not_granted"
            )
        save(db, obj, content, data.version)
        audit(db, user, "reference_consulted", obj.id)
        db.commit()
        return state(db, obj)
    finally:
        try:
            with cache.pipeline() as pipe:
                pipe.watch("editorchat:reference-lock")
                if pipe.get("editorchat:reference-lock") == token.encode():
                    pipe.multi()
                    pipe.delete("editorchat:reference-lock")
                    pipe.execute()
        except Exception:
            pass


@router.post("/conversations/{identifier}/references/{reference_id}/excerpt")
def excerpt(
    identifier: UUID,
    reference_id: UUID,
    data: Snippet,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    obj = get(db, identifier)
    current(obj, data.version)
    content = copy.deepcopy(obj.content)
    v = project(obj)
    if v.get("handoff_brief_id"):
        raise HTTPException(
            409, "Pauta já encaminhada. Abra outro projeto para novas referências."
        )
    ref = next(
        (r for r in content["video"]["references"] if r["id"] == str(reference_id)),
        None,
    )
    if not ref:
        raise HTTPException(404, "Referência não encontrada neste projeto.")
    ref.update(
        status="user_supplied",
        excerpt=data.excerpt,
        declaration=data.declaration,
        supplied_by=user.id,
        supplied_at=now().isoformat(),
        verified=False,
        rights="not_granted",
        error=None,
        sha256=hashlib.sha256(data.excerpt.encode()).hexdigest(),
    )
    save(db, obj, content, data.version)
    audit(db, user, "reference_excerpt_supplied", obj.id)
    db.commit()
    return state(db, obj)


@router.get("/conversations/{identifier}/workflow")
def workflow(
    identifier: UUID,
    user: User = Depends(current_user),
    db: Session = Depends(database),
):
    obj = get(db, identifier)
    v = project(obj)
    ready = all(r["status"] in ("consulted", "user_supplied") for r in v["references"])
    brief = db.get(Brief, v["handoff_brief_id"]) if v.get("handoff_brief_id") else None
    storyboard = None
    if obj.content["body"].strip():
        from ..production35.templates45 import plan as template_plan

        duration = v["duration_seconds"]
        storyboard = template_plan(
            "curiosity", obj.content["title"], obj.content["body"], min(duration, 30)
        )
        ratio = duration / storyboard["duration"]
        for scene in storyboard["scenes"]:
            scene["seconds"] = round(scene["seconds"] * ratio, 3)
            scene["media_state"] = "authorized_material_required"
        storyboard.update(
            duration=duration, timing="planned_not_measured", file_generated=False
        )
    return {
        "storyboard": storyboard,
        "video_project": True,
        "reference_ready": ready,
        "script_saved": bool(obj.content["body"]),
        "brief_id": brief.id if brief else None,
        "brief_state": brief.status if brief else None,
        "steps": [
            {
                "stage": "references",
                "state": "consulted_not_verified"
                if ready and v["references"]
                else "no_external_references"
                if not v["references"]
                else "awaiting_reference",
            },
            {
                "stage": "script",
                "state": "draft"
                if obj.content["body"]
                else "awaiting_proposal_and_application",
            },
            {
                "stage": "editorial_review",
                "state": brief.status if brief else "pending",
            },
            {"stage": "media_rights", "state": "not_granted_by_links"},
            {
                "stage": "voice_images_video",
                "state": "awaiting_configured_and_authorized_providers",
            },
            {"stage": "preview", "state": "not_generated"},
            {"stage": "publication", "state": "disabled"},
        ],
        "paid_calls": 0,
        "published": False,
        "render_started": False,
    }


@router.post("/conversations/{identifier}/handoff")
def handoff(
    identifier: UUID,
    data: Handoff,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    obj = get(db, identifier)
    v = project(obj)
    if v.get("handoff_brief_id"):
        return state(db, obj)
    current(obj, data.version)
    if not data.confirmed or not obj.content["body"].strip():
        raise HTTPException(
            422, "Salve e revise o roteiro proposto antes de encaminhar."
        )
    if any(r["status"] not in ("consulted", "user_supplied") for r in v["references"]):
        raise HTTPException(
            422,
            "Resolva as referências pendentes; links não lidos não sustentam o roteiro.",
        )
    brief = Brief(
        title=obj.content["title"],
        summary=obj.content["body"],
        sources=obj.content["sources"],
        category="Geral",
        risk="low",
        created_by=user.id,
        status="draft",
    )
    db.add(brief)
    db.flush()
    content = copy.deepcopy(obj.content)
    content["video"]["handoff_brief_id"] = brief.id
    # Kept as a free conversation: later edits must be explicitly handed off as a new version.
    save(db, obj, content, data.version)
    audit(db, user, "video_handoff", brief.id)
    db.commit()
    return state(db, obj)
