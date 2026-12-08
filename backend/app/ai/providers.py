"""Resolve the selected text engine: paid Alibaba, local Ollama or user API."""
import httpx
from fastapi import HTTPException

from ..config import settings
from ..editorchat import alibaba
from ..editorchat.provider import shared_cache
from . import crypto


def local_models():
    base = settings().local_ai_base_url.rstrip("/")
    try:
        with httpx.Client(timeout=httpx.Timeout(3, connect=2), trust_env=False) as client:
            response = client.get(base + "/api/tags")
        if response.status_code >= 400:
            return []
        return [m.get("name", "") for m in response.json().get("models", []) if m.get("name")]
    except Exception:
        return []


def local_available():
    model = settings().local_ai_model
    return any(name == model or name.startswith(model + ":") for name in local_models())


def _local(prompt):
    base = settings().local_ai_base_url.rstrip("/")
    model = settings().local_ai_model
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": "Você é editor do R4DAR. Responda apenas o que for pedido, em português, sem inventar fatos."},
            {"role": "user", "content": prompt},
        ],
        "stream": False,
        "options": {"temperature": 0.6, "num_predict": 900},
    }
    try:
        with httpx.Client(timeout=httpx.Timeout(300, connect=10), trust_env=False) as client:
            response = client.post(base + "/api/chat", json=payload)
        if response.status_code >= 400:
            raise HTTPException(409, "local_provider_error_" + str(response.status_code))
        text = response.json()["message"]["content"]
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(409, "local_provider_unavailable") from None
    return text, 0, "local/" + model


def _custom(row, prompt):
    try:
        key = crypto.open_sealed(row.custom_key)
    except crypto.AIKeyError as exc:
        raise HTTPException(409, "api_key_indisponivel") from exc
    base = row.custom_base_url.rstrip("/")
    if not base.startswith("https://") or not row.custom_model:
        raise HTTPException(409, "custom_provider_incompleto")
    payload = {
        "model": row.custom_model,
        "messages": [
            {"role": "system", "content": "Você é editor do R4DAR. Responda apenas o que for pedido, em português, sem inventar fatos."},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.6,
        "max_tokens": 1200,
    }
    try:
        with httpx.Client(timeout=httpx.Timeout(120, connect=10), trust_env=False) as client:
            response = client.post(
                base + "/chat/completions",
                json=payload,
                headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"},
            )
        if response.status_code >= 400:
            raise HTTPException(409, "custom_provider_error_" + str(response.status_code))
        text = response.json()["choices"][0]["message"]["content"]
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(409, "custom_provider_unavailable") from None
    return text, 0, "custom/" + row.custom_model


def generate(row, prompt):
    if row.engine == "alibaba":
        text, usage, reserved = alibaba.generate(prompt)
        cost = alibaba.reconcile(shared_cache(), reserved, usage)
        return text, cost, "alibaba/qwen-flash"
    if row.engine == "custom":
        return _custom(row, prompt)
    if row.engine == "qwen":
        return _local(prompt)
    raise HTTPException(409, "engine_invalid")
