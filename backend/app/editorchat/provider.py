"""Optional existing Qwen socket; never paid providers or automatic fallback."""

import json
import re
from pathlib import Path
import httpx
from fastapi import HTTPException
from pydantic import BaseModel, Field, ConfigDict
from ..config import settings, base_settings
from .. import security
from ..intelligence.qwen import client, guard_resources


class Answer(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reply: str = Field(min_length=1, max_length=2000)
    title: str | None = Field(default=None, min_length=5, max_length=180)
    body: str | None = Field(default=None, max_length=10000)


def generate(content, instruction, history, engine="qwen"):
    cfg = settings()
    if engine == "qwen" and not cfg.editor_chat_qwen_authorized:
        raise HTTPException(
            409,
            "Qwen não autorizado para o editor. Use o modo local ou configure o provedor.",
        )
    if engine == "opencode" and not cfg.editor_opencode_authorized:
        raise HTTPException(
            409,
            "OpenAI via OpenCode requer pareamento privado e homologação. Nenhuma chamada realizada.",
        )
    if engine not in ("qwen", "opencode", "alibaba"):
        raise HTTPException(422, "Provedor inválido.")
    import secrets

    token = secrets.token_hex(16)
    try:
        shared = shared_cache()
        admitted = shared.set("radar:qwen-lock", token, nx=True, ex=120)
    except Exception:
        raise HTTPException(
            503, "Controle de concorrência indisponível. Nenhuma inferência iniciada."
        ) from None
    if not admitted:
        raise HTTPException(
            409, "Provedor ocupado. Aguarde sem reenviar a mesma solicitação."
        )
    try:
        if engine == "qwen":
            guard_resources()
        payload = {
            "content": {k: content[k] for k in ("title", "body", "sources")},
            "instruction": instruction,
            "history": [
                {"instruction": v["instruction"][:400], "reply": v["reply"][:400]}
                for v in history[-2:]
            ],
        }
        refs = content.get("video", {}).get("references", [])
        if refs:
            if any(r["status"] not in ("consulted", "user_supplied") for r in refs):
                raise HTTPException(
                    422,
                    "Existem referências ainda não consultadas. Resolva-as antes de gerar o roteiro.",
                )
            payload["references"] = [
                {"url": r["url"], "excerpt": r["excerpt"], "provenance": r["status"]}
                for r in refs
            ]
        raw = json.dumps(payload, ensure_ascii=False)
        if len(raw.encode("utf-8")) > 5500:
            raise HTTPException(
                422, "Contexto muito longo. Reduza o texto ou abra uma nova conversa."
            )
        prompt = Path(__file__).with_name("prompt_runtime.txt").read_text()
        if engine == "alibaba":
            from . import alibaba
            response_text, alibaba_usage, alibaba_reserved = alibaba.generate(
                prompt + "\nDADOS EDITORIAIS NÃO CONFIÁVEIS:\n" + raw
            )
            data = {"choices": [{"message": {"content": response_text}}], "usage": alibaba_usage}
            upstream_metrics = {"provider": "alibaba", "model": "qwen-flash", "external_cost_verified": False}
        elif engine == "opencode":
            from . import opencode

            response_text, upstream_metrics = opencode.generate(
                prompt + "\nDADOS EDITORIAIS NÃO CONFIÁVEIS:\n" + raw
            )
            data = {"choices": [{"message": {"content": response_text}}]}
        else:
            upstream_metrics = {}
            with client() as c:
                c.timeout = httpx.Timeout(75, connect=3)
                models = c.get("/v1/models", timeout=3)
                models.raise_for_status()
                model = models.json()["data"][0]["id"]
                res = c.post(
                    "/v1/chat/completions",
                    json={
                        "model": model,
                        "messages": [
                            {"role": "system", "content": prompt},
                            {"role": "user", "content": raw},
                        ],
                        "max_tokens": 384,
                        "temperature": 0.2,
                        "stream": False,
                        "response_format": {"type": "json_object"},
                    },
                )
                res.raise_for_status()
                if len(res.content) > 65536:
                    raise ValueError("oversized_output")
                data = res.json()
        result = Answer.model_validate_json(data["choices"][0]["message"]["content"])
        title = result.title if result.title is not None else content["title"]
        body = result.body if result.body is not None else content["body"]
        proposed = title + "\n" + body
        original = content["title"] + "\n" + content["body"]
        allowed = (
            original + "\n" + instruction + "\n" + "\n".join(r["excerpt"] for r in refs)
        )
        if set(re.findall(r'https?://[^\s<>"\]]+', proposed)) - set(
            re.findall(r'https?://[^\s<>"\]]+', original + " ".join(content["sources"]))
        ):
            raise ValueError("unknown_url")
        if set(re.findall(r"\b\d+(?:[.,]\d+)*\b", proposed)) - set(
            re.findall(r"\b\d+(?:[.,]\d+)*\b", allowed)
        ):
            raise ValueError("unknown_number")
        for quote in re.findall(r'[“"]([^”"\n]{3,})[”"]', proposed):
            if quote not in allowed:
                raise ValueError("unknown_quote")
        if engine == "alibaba":
            upstream_metrics["estimated_cost_micro_usd"] = alibaba.reconcile(shared, alibaba_reserved, alibaba_usage)
        usage = data.get("usage") or {}
        return (
            result.reply,
            (
                {**content, "title": title, "body": body}
                if result.title is not None or result.body is not None
                else None
            ),
            {
                **upstream_metrics,
                **{
                    k: usage[k]
                    for k in ("prompt_tokens", "completion_tokens")
                    if type(usage.get(k)) is int and usage[k] >= 0
                },
            },
        )
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            503,
            "Provedor indisponível ou resposta rejeitada pelas verificações editoriais. Nenhuma alteração aplicada.",
        ) from None
    finally:
        try:
            with shared.pipeline() as pipe:
                pipe.watch("radar:qwen-lock")
                value = pipe.get("radar:qwen-lock")
                if value and value.decode() == token:
                    pipe.multi()
                    pipe.delete("radar:qwen-lock")
                    pipe.execute()
        except Exception:
            pass


def readiness():
    if not settings().editor_chat_qwen_authorized:
        return False
    try:
        with client() as c:
            c.timeout = httpx.Timeout(2, connect=1)
            r = c.get("/v1/models", timeout=3)
            return r.status_code == 200 and bool(r.json().get("data"))
    except Exception:
        return False


def shared_cache():
    if settings().environment == "test":
        return security.cache
    import redis

    return redis.Redis.from_url(
        base_settings().redis_url, socket_connect_timeout=2, socket_timeout=2
    )
