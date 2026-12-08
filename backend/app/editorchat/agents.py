"""Specialist model calls, serialized by the existing Qwen gate; no free-form tools."""

from uuid import UUID
from typing import Literal
from fastapi import APIRouter, Depends
from pydantic import Field
from sqlalchemy.orm import Session
from ..db import database
from ..models import User
from ..security import current_user, roles
from .router import Contract, Message, execute_message
from .provider import readiness
from ..config import settings

router = APIRouter(prefix="/api/editor-chat", tags=["editorial-agents"])
ROLES = {
    "selection": "Analise a relevância editorial do conteúdo e dos trechos disponíveis para o pedido. Produza um relatório curto em body, não uma reescrita. Não invente candidatos, métricas ou ranking global. Explique limitações. Não confirme direitos ou fatos.",
    "evidence": "Analise as evidências e atribuições fornecidas. Produza em body um relatório curto de fatos sustentados pelo material, alegações, opiniões e lacunas. Não afirme ter consultado links além dos trechos recebidos, não declare verificação humana e não conceda direitos.",
    "script": "Proponha em body um roteiro ou ajuste de texto com abertura, desenvolvimento e conclusão, baseado somente no conteúdo e referências disponíveis. Preserve atribuições. Não afirme ter gerado vídeo, áudio, imagem, permissão ou publicação. A proposta exige aplicação humana.",
    "quality": "Revise editorialmente o texto proposto e as referências fornecidas. Produza em body um relatório curto de inconsistências, atribuições e pontos que exigem revisão humana. Não certifique arquivo de vídeo, direitos ou fatos. Não altere nem aprove conteúdo.",
}


class Step(Contract):
    role: Literal["selection", "evidence", "script", "quality"]
    run_key: str = Field(min_length=8, max_length=60, pattern=r"^[A-Za-z0-9_-]+$")
    version: int = Field(ge=1)
    focus: str = Field(default="", max_length=500)
    engine: Literal["qwen", "opencode", "alibaba"] = "qwen"


@router.get("/agents")
def catalog(user: User = Depends(current_user)):
    return {
        "model_agents": [
            {
                "role": r,
                "provider_options": ["qwen", "opencode", "alibaba"],
                "configured": settings().editor_chat_qwen_authorized,
            }
            for r in ROLES
        ],
        "qwen_available": readiness(),
        "openai_enabled": __import__(
            "app.editorchat.opencode", fromlist=["readiness"]
        ).readiness(),
        "alibaba_enabled": __import__("app.editorchat.alibaba", fromlist=["status"]).status()["alibaba_available"],
        "paid_enabled": settings().editor_alibaba_enabled and settings().editor_alibaba_authorized,
        "publication_enabled": False,
        "tool_stages": [
            "official_discovery",
            "rights_checks",
            "ffmpeg_watermark",
            "media_quality",
        ],
        "note": "Model agents execute only when requested. Tool stages are not LLM inference. OpenAI requires a supported connection and separate cost authorization.",
    }


@router.post("/conversations/{identifier}/agent-steps")
def step(
    identifier: UUID,
    data: Step,
    user: User = Depends(roles("admin", "editor")),
    db: Session = Depends(database),
):
    instruction = ROLES[data.role] + (
        " Foco editorial do usuário: " + data.focus if data.focus else ""
    )
    return execute_message(
        identifier,
        Message(
            key="agent:" + data.run_key + ":" + data.role,
            version=data.version,
            text=instruction,
            engine=data.engine,
        ),
        user,
        db,
        agent_role=data.role,
        agent_run=data.run_key,
    )
