"""Prepared stateless OpenCode text adapter. Disabled until private pairing is configured.

No OpenAI OAuth files, generic session tools, shell commands or public endpoints.
Official contract: https://opencode.ai/docs/api and /docs/openapi.json (2026-12-01).
"""

import json
import re
import time
from pathlib import Path
import httpx
from fastapi import HTTPException
from ..config import settings


def configured():
    c = settings()
    return bool(
        c.editor_opencode_authorized
        and c.editor_opencode_model
        and c.editor_opencode_socket.startswith("/run/opencode/")
        and Path(c.editor_opencode_socket).is_socket()
    )


def client(transport=None):
    cfg = settings()
    if not cfg.editor_opencode_socket.startswith("/run/opencode/") or not re.fullmatch(
        r"[A-Za-z0-9_.:-]{1,100}", cfg.editor_opencode_model
    ):
        raise HTTPException(
            409,
            "Conexão privada OpenCode/modelo não configurados. Nenhuma chamada realizada.",
        )
    return httpx.Client(
        base_url="http://opencode.local",
        transport=transport or httpx.HTTPTransport(uds=cfg.editor_opencode_socket),
        timeout=httpx.Timeout(75, connect=3),
        follow_redirects=False,
        trust_env=False,
    )


def readiness():
    if not configured():
        return False
    try:
        with client() as c:
            return c.get("/api/info", timeout=2).status_code == 200
    except Exception:
        return False


def generate(prompt, transport=None):
    cfg = settings()
    if not cfg.editor_opencode_authorized:
        raise HTTPException(
            409,
            "OpenAI via OpenCode desativada: pareamento privado e homologação ainda pendentes.",
        )
    if len(prompt.encode("utf-8")) > 8000:
        raise HTTPException(422, "Contexto excede o limite do adaptador OpenCode.")
    started = time.monotonic()
    try:
        with client(transport) as c:
            with c.stream(
                "POST",
                "/api/experimental/generate/text",
                json={
                    "prompt": prompt,
                    "model": {"providerID": "openai", "id": cfg.editor_opencode_model},
                },
            ) as r:
                if r.status_code in (401, 403):
                    raise HTTPException(
                        503,
                        "Pareamento OpenCode indisponível. Nenhuma proposta aplicada.",
                    )
                r.raise_for_status()
                raw = bytearray()
                for part in r.iter_bytes():
                    raw.extend(part)
                    if len(raw) > 32768:
                        raise ValueError("oversized_response")
        result = json.loads(raw)["data"]["text"]
        if not isinstance(result, str) or len(result) > 16000:
            raise ValueError("invalid_response")
        return result, {
            "provider": "openai-via-opencode",
            "duration_ms": round((time.monotonic() - started) * 1000),
            "tokens_reported": False,
            "external_cost_verified": False,
        }
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            503,
            "OpenCode indisponível ou contrato incompatível. Nenhuma proposta aplicada.",
        ) from None
