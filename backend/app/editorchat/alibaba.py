"""Explicit paid editor adapter. Persistent estimates, never a billing assertion."""
import json
import math
from datetime import datetime, timezone
from pathlib import Path

import httpx
from fastapi import HTTPException
from redis.exceptions import WatchError
from ..config import settings

ENDPOINT = "https://ws-v6xcv5jppmdyen20.ap-southeast-1.maas.aliyuncs.com/compatible-mode/v1"
MODEL = "qwen-flash"
TOTAL = "social:editor:alibaba:total-micro-usd"


def configuration_valid(cfg):
    return bool(cfg.editor_alibaba_endpoint == ENDPOINT and cfg.editor_alibaba_model == MODEL
                and cfg.editor_alibaba_key_file and Path(cfg.editor_alibaba_key_file).is_file())


def status():
    cfg = settings()
    configured = configuration_valid(cfg)
    remaining = 0
    healthy = False
    try:
        from .provider import shared_cache
        cache = shared_cache()
        used = int(cache.get(TOTAL) or 0)
        calls = int(cache.get("social:editor:alibaba:daily:" + datetime.now(timezone.utc).strftime("%Y-%m-%d")) or 0)
        remaining = max(0, min(cfg.editor_alibaba_budget_micro_usd, 500000) - used)
        healthy = calls < min(cfg.editor_alibaba_daily_calls, 20)
    except Exception:
        pass
    authorized = cfg.editor_alibaba_enabled and cfg.editor_alibaba_authorized
    return {"alibaba_configured": configured, "alibaba_authorized": authorized,
            "alibaba_available": bool(configured and authorized and healthy and remaining > 0),
            "budget_remaining_micro_usd": remaining}


def reserve(cache, amount, cfg):
    daily = "social:editor:alibaba:daily:" + datetime.now(timezone.utc).strftime("%Y-%m-%d")
    for _ in range(20):
        try:
            with cache.pipeline() as pipe:
                pipe.watch(TOTAL, daily)
                used, calls = int(pipe.get(TOTAL) or 0), int(pipe.get(daily) or 0)
                if used + amount > min(cfg.editor_alibaba_budget_micro_usd, 500000) or calls >= min(cfg.editor_alibaba_daily_calls, 20):
                    raise HTTPException(409, "Orçamento ou limite diário Alibaba esgotado.")
                pipe.multi()
                pipe.incrby(TOTAL, amount)
                pipe.incr(daily)
                pipe.expire(daily, 172800)
                pipe.execute()
                return amount
        except WatchError:
            continue
    raise RuntimeError("budget_contention")


def reconcile(cache, reserved, usage):
    # UTF-8 byte reservation bounds normal tokenization; anomalous usage keeps reserve.
    actual = math.ceil(usage["prompt_tokens"] * .05 + usage["completion_tokens"] * .4)
    if actual > reserved:
        cache.incrby(TOTAL, actual - reserved)
        raise ValueError("usage_exceeds_reservation")
    cache.incrby(TOTAL, actual - reserved)
    return actual


def generate(prompt, transport=None):
    cfg = settings()
    if not cfg.editor_alibaba_enabled or not cfg.editor_alibaba_authorized:
        raise HTTPException(409, "Alibaba não autorizado. Nenhuma chamada realizada.")
    if not configuration_valid(cfg) or not 0 < cfg.editor_alibaba_budget_micro_usd <= 500000:
        raise HTTPException(409, "Configuração Alibaba inválida. Nenhuma chamada realizada.")
    try:
        from .provider import shared_cache
        cache = shared_cache()
        reserved = reserve(cache, math.ceil((len(prompt.encode("utf-8")) + 1024) * .05 + 512 * .4), cfg)
        key = Path(cfg.editor_alibaba_key_file).read_text().strip()
        if not key or len(key) > 4096 or any(c.isspace() for c in key):
            raise ValueError("invalid_key")
        with httpx.Client(transport=transport, timeout=httpx.Timeout(45, connect=10),
                          trust_env=False, verify=True, follow_redirects=False) as client:
            with client.stream("POST", ENDPOINT + "/chat/completions",
                               headers={"Authorization": "Bearer " + key}, json={
                                   "model": MODEL, "messages": [{"role": "user", "content": prompt}],
                                   "max_tokens": 512, "enable_thinking": False,
                                   "response_format": {"type": "json_object"}, "stream": False,
                               }) as response:
                response.raise_for_status()
                raw = bytearray()
                for chunk in response.iter_bytes(chunk_size=4096):
                    raw.extend(chunk)
                    if len(raw) > 65536:
                        raise ValueError("oversized_response")
        data = json.loads(raw)
        usage = data["usage"]
        if any(type(usage.get(k)) is not int or usage[k] < 0 for k in ("prompt_tokens", "completion_tokens")):
            raise ValueError("invalid_usage")
        text = data["choices"][0]["message"]["content"]
        if not isinstance(text, str):
            raise ValueError("invalid_response")
        # Editorial validation occurs in provider before reconciliation.
        return text, usage, reserved
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(503, "Alibaba indisponível ou resposta inválida. Reserva conservada; nenhuma proposta aplicada.") from None
