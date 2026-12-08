import hashlib
import json
import re
from typing import Literal
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select, func, update
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from ..config import settings
from ..db import database
from ..models import Brief, User, Audit, now
from ..security import current_user, roles, limited
from .models import Conversation, Turn
from . import provider

router = APIRouter(prefix="/api/editor-chat", tags=["editor-conversacional"])


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Start(Contract):
    brief_id: UUID | None = None
    title: str = Field(default="Novo conteúdo editorial", min_length=5, max_length=180)
    body: str = Field(default="", max_length=10000)


class Message(Contract):
    key: str = Field(min_length=8, max_length=80)
    version: int = Field(ge=1)
    text: str = Field(min_length=1, max_length=2000)
    engine: Literal["local", "qwen", "opencode", "alibaba"] = "local"
    manual_title: str | None = Field(default=None, min_length=5, max_length=180)
    manual_body: str | None = Field(default=None, max_length=10000)


class Apply(Contract):
    version: int = Field(ge=1)
    confirmed: bool


def digest(v):
    return hashlib.sha256(
        json.dumps(v, sort_keys=True, ensure_ascii=False).encode()
    ).hexdigest()


def brief_content(row):
    return {
        "title": row.title,
        "body": row.summary,
        "sources": row.sources,
        "brief_version": row.version,
    }


def get(db, identifier):
    obj = db.scalar(
        select(Conversation).where(Conversation.id == str(identifier)).with_for_update()
    )
    if not obj or obj.baseline == "publishing-chat-v1":
        raise HTTPException(404, "Conversa não encontrada neste ambiente.")
    return obj


def state(db, obj):
    return {
        "id": obj.id,
        "brief_id": obj.brief_id,
        "title": obj.title,
        "content": obj.content,
        "version": obj.version,
        "turns": [
            {
                "id": t.id,
                "instruction": t.instruction,
                "reply": t.reply,
                "before": t.before,
                "proposal": t.proposal,
                "engine": t.engine,
                "applied": t.applied,
                "created_at": t.created_at,
                "metrics": t.metrics,
            }
            for t in db.scalars(
                select(Turn)
                .where(Turn.conversation_id == obj.id)
                .order_by(Turn.created_at, Turn.id)
            )
        ],
    }


def audit(db, user, action, target, paid_calls=0):
    db.add(
        Audit(
            actor_id=user.id,
            action="editor_chat." + action,
            target_id=target,
            details={"paid_calls": paid_calls, "external_cost_verified": False, "published": False},
        )
    )


@router.get("/status")
def status(user: User = Depends(current_user)):
    return {
        **__import__("app.editorchat.alibaba", fromlist=["status"]).status(),
        "available": True,
        "local_mode": "editor assistido por comandos, sem IA",
        "qwen_authorized": settings().editor_chat_qwen_authorized,
        "qwen_available": provider.readiness(),
        "opencode_available": __import__(
            "app.editorchat.opencode", fromlist=["readiness"]
        ).readiness(),
        "paid_enabled": settings().editor_alibaba_enabled and settings().editor_alibaba_authorized,
        "publishing_enabled": False,
    }


@router.get("/conversations")
def listing(user: User = Depends(current_user), db: Session = Depends(database)):
    return [
        {"id": v.id, "title": v.title, "brief_id": v.brief_id, "version": v.version}
        for v in db.scalars(
            select(Conversation).where(Conversation.baseline != 'publishing-chat-v1').order_by(Conversation.created_at.desc()).limit(100)
        )
    ]


@router.post("/conversations", status_code=201)
def start(
    data: Start,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    limited("editor-chat-start:" + user.id, 20, 3600)
    brief = db.get(Brief, str(data.brief_id)) if data.brief_id else None
    if data.brief_id and not brief:
        raise HTTPException(404, "Pauta não encontrada neste ambiente.")
    content = (
        brief_content(brief)
        if brief
        else {"title": data.title, "body": data.body, "sources": []}
    )
    obj = Conversation(
        brief_id=brief.id if brief else None,
        title=content["title"],
        content=content,
        baseline=digest(content),
        created_by=user.id,
    )
    db.add(obj)
    db.flush()
    audit(db, user, "started", obj.id)
    db.commit()
    return state(db, obj)


@router.get("/conversations/{identifier}")
def detail(
    identifier: UUID,
    user: User = Depends(current_user),
    db: Session = Depends(database),
):
    return state(db, get(db, identifier))


def local(content, data):
    proposed = dict(content)
    text = data.text.strip()
    if data.manual_title is not None or data.manual_body is not None:
        if data.manual_title is not None:
            proposed["title"] = data.manual_title
        if data.manual_body is not None:
            proposed["body"] = data.manual_body
        return (
            "Preparei sua edição manual para comparação. Confira fatos e fontes antes de aplicar.",
            proposed,
        )
    if text.lower().startswith(("título:", "titulo:")):
        value = text.split(":", 1)[1].strip()
        if not 5 <= len(value) <= 180:
            raise HTTPException(422, "O título precisa ter entre 5 e 180 caracteres.")
        proposed["title"] = value
        return "Título proposto. O texto e as fontes foram preservados.", proposed
    if text.lower().startswith("texto:"):
        proposed["body"] = text.split(":", 1)[1].strip()
        return (
            "Texto proposto a partir do que você escreveu; não houve checagem automática.",
            proposed,
        )
    match = re.fullmatch(r'substitua "(.{1,500})" por "(.{0,500})"', text, re.I | re.S)
    if match:
        old, new = match.groups()
        if old not in content["body"]:
            return (
                "Não encontrei esse trecho no texto atual. Copie o trecho exato ou use a edição manual.",
                None,
            )
        proposed["body"] = content["body"].replace(old, new)
        return "Substituição exata proposta. Nenhuma fonte foi alterada.", proposed
    return (
        'Estou no modo local, sem IA generativa. Posso preparar alterações com “título: ...”, “texto: ...” ou “substitua "trecho" por "novo trecho"”. Para pedidos livres como mudar o tom ou resumir para 30 segundos, é necessário um provedor de IA autorizado. Você também pode usar a edição manual abaixo. Nenhuma alteração foi aplicada.',
        None,
    )


@router.post("/conversations/{identifier}/messages")
def message(
    identifier: UUID,
    data: Message,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    return execute_message(identifier, data, user, db)


def execute_message(identifier, data, user, db, agent_role=None, agent_run=None):
    obj = get(db, identifier)
    request_hash = digest(data.model_dump(exclude={"version"}))
    prior = db.scalar(
        select(Turn).where(Turn.conversation_id == obj.id, Turn.request_key == data.key)
    )
    if prior:
        if prior.request_hash != request_hash:
            raise HTTPException(409, "Chave reutilizada para outra mensagem.")
        return state(db, obj)
    limited("editor-chat-message:" + user.id, 30, 3600)
    if obj.version != data.version:
        raise HTTPException(409, "A conversa mudou. Atualize antes de enviar.")
    if (
        db.scalar(
            select(func.count()).select_from(Turn).where(Turn.conversation_id == obj.id)
        )
        >= 60
    ):
        raise HTTPException(
            409, "Limite de mensagens atingido. Abra uma nova conversa."
        )
    if obj.brief_id:
        brief = db.get(Brief, obj.brief_id)
        if not brief or digest(brief_content(brief)) != obj.baseline:
            raise HTTPException(
                409,
                "A pauta mudou fora desta conversa. Abra uma nova conversa para usar a versão atual.",
            )
    previous = db.scalars(
        select(Turn)
        .where(
            Turn.conversation_id == obj.id,
            Turn.proposal["title"].as_string().is_not(None),
            Turn.baseline == obj.baseline,
        )
        .order_by(Turn.created_at.desc(), Turn.id.desc())
    ).first()
    content = previous.proposal if previous else obj.content
    metrics = {}
    if data.engine in ("qwen", "opencode", "alibaba"):
        if data.manual_title is not None or data.manual_body is not None:
            raise HTTPException(422, "Edição manual deve usar modo local.")
        history = [
            {"instruction": v.instruction, "reply": v.reply}
            for v in db.scalars(
                select(Turn)
                .where(Turn.conversation_id == obj.id)
                .order_by(Turn.created_at.desc())
                .limit(4)
            )
        ][::-1]
        reply, proposal, metrics = provider.generate(
            content, data.text, history, engine=data.engine
        )
    else:
        reply, proposal = local(content, data)
    if agent_role:
        metrics = {
            **metrics,
            "agent_role": agent_role,
            "agent_run": agent_run,
            "real_inference": True,
        }
        if agent_role != "script":
            reply = (proposal["body"] if proposal and proposal.get("body") else reply)[
                :2000
            ]
            proposal = None
    turn = Turn(
        conversation_id=obj.id,
        request_key=data.key,
        request_hash=request_hash,
        instruction=data.text,
        reply=reply,
        before=content,
        proposal=proposal,
        baseline=obj.baseline,
        engine=data.engine,
        metrics=metrics,
        created_by=user.id,
    )
    changed = db.execute(
        update(Conversation)
        .where(Conversation.id == obj.id, Conversation.version == data.version)
        .values(version=data.version + 1)
    )
    if changed.rowcount != 1:
        db.rollback()
        raise HTTPException(409, "Mensagem concorrente. Atualize a conversa.")
    db.expire(obj)
    db.add(turn)
    audit(db, user, "message", obj.id, paid_calls=int(data.engine == "alibaba"))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            409, "Mensagem concorrente. Atualize sem criar outra chave."
        ) from None
    return state(db, obj)


@router.post("/conversations/{identifier}/proposals/{turn_id}/apply")
def apply(
    identifier: UUID,
    turn_id: UUID,
    data: Apply,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    obj = get(db, identifier)
    turn = db.get(Turn, str(turn_id))
    if not turn or turn.conversation_id != obj.id or not turn.proposal:
        raise HTTPException(404, "Proposta não encontrada nesta conversa.")
    if turn.applied:
        return state(db, obj)
    if not data.confirmed:
        raise HTTPException(422, "Confirme que revisou a proposta antes de aplicar.")
    if obj.version != data.version or turn.baseline != obj.baseline:
        raise HTTPException(409, "Proposta ou conversa desatualizada.")
    proposal = turn.proposal
    if obj.brief_id:
        row = db.get(Brief, obj.brief_id)
        if not row or digest(brief_content(row)) != obj.baseline:
            raise HTTPException(
                409, "A pauta mudou. Não sobrescreva a versão mais recente."
            )
        result = db.execute(
            update(Brief)
            .where(Brief.id == row.id, Brief.version == row.version)
            .values(
                title=proposal["title"],
                summary=proposal["body"],
                version=row.version + 1,
                status="draft",
                verification_notes="",
                verified_by=None,
                reviewed_by=None,
                updated_at=now(),
            )
        )
        if result.rowcount != 1:
            raise HTTPException(409, "Edição concorrente. Atualize.")
        db.expire(row)
        content = brief_content(row)
    else:
        content = {**proposal}
    changed = db.execute(
        update(Conversation)
        .where(Conversation.id == obj.id, Conversation.version == data.version)
        .values(
            content=content,
            title=content["title"],
            baseline=digest(content),
            version=data.version + 1,
        )
    )
    if changed.rowcount != 1:
        db.rollback()
        raise HTTPException(409, "Aplicação concorrente. Atualize a conversa.")
    db.expire(obj)
    turn.applied = True
    audit(db, user, "applied", obj.id)
    db.commit()
    return state(db, obj)
