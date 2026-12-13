from fastapi import HTTPException
from sqlalchemy import select

from ..editorchat import alibaba
from ..models import Audit
from . import crypto, providers
from .models import AISettings

ENGINES = ("alibaba", "qwen", "custom")


def get(db):
    row = db.get(AISettings, "owner")
    if not row:
        row = AISettings(id="owner", engine="alibaba")
        db.add(row)
        db.commit()
    return row


def status(db):
    row = get(db)
    al = alibaba.status()
    custom_ready = bool(row.custom_key and row.custom_base_url and row.custom_model)
    return {
        "engine": row.engine,
        "options": [
            {"id": "alibaba", "label": "Alibaba Qwen Flash (pago)", "available": al["alibaba_available"]},
            {"id": "qwen", "label": "Qwen local (" + providers.settings().local_ai_model + ")", "available": providers.local_available()},
            {"id": "custom", "label": ("NVIDIA Nemotron (Minha API)" if "nvidia" in (row.custom_model or "").lower() else "Minha API (OpenAI compatível)"), "available": custom_ready},
        ],
        "custom": {
            "base_url": row.custom_base_url,
            "model": row.custom_model,
            "key_set": bool(row.custom_key),
        },
        "budget_remaining_micro_usd": al["budget_remaining_micro_usd"],
    }


def save(db, user, data):
    row = get(db)
    if data.engine not in ENGINES:
        raise HTTPException(422, "invalid_engine")
    if data.engine == "custom":
        base = (data.custom_base_url or row.custom_base_url).strip()
        model = (data.custom_model or row.custom_model).strip()
        if not base.startswith("https://") or not model:
            raise HTTPException(422, "custom_provider_incompleto")
        if data.api_key:
            row.custom_key = crypto.seal(data.api_key)
        if not row.custom_key:
            raise HTTPException(422, "api_key_obrigatoria")
        row.custom_base_url = base
        row.custom_model = model
    row.engine = data.engine
    row.updated_by = user.id
    db.add(Audit(actor_id=user.id, action="ai.settings_updated", target_id="owner",
                 details={"engine": data.engine, "custom_key_changed": bool(data.api_key)}))
    db.commit()
    return status(db)


def generate(db, prompt):
    row = get(db)
    return providers.generate(row, prompt)
