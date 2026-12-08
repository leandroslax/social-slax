"""Provider registry and deterministic simulated adapters.

Real providers are registered as *unavailable* on purpose: no endpoint, scope or
credential contract is invented. Enabling one requires official documentation,
a reviewed adapter and explicit authorization.
"""

from dataclasses import dataclass
from hashlib import sha256
import json


from .errors import VideoAPIError


class VideoProviderError(VideoAPIError):
    def __init__(self, code):
        self.code = code
        super().__init__(code)


@dataclass(frozen=True)
class ProviderSpec:
    name: str
    label: str
    available: bool
    reason: str
    max_seconds: int
    aspects: tuple[str, ...]
    supports_cancel: bool
    supports_retry: bool
    billable: bool
    estimate_micro_usd_per_second: int

    def public(self):
        return {
            "name": self.name,
            "label": self.label,
            "available": self.available,
            "reason": self.reason,
            "max_seconds": self.max_seconds,
            "aspects": list(self.aspects),
            "supports_cancel": self.supports_cancel,
            "supports_retry": self.supports_retry,
            "billable": self.billable,
            "estimate_micro_usd_per_second": self.estimate_micro_usd_per_second,
            "credentials_required": True,
            "real_calls_enabled": False,
        }


SPECS = (
    ProviderSpec(
        "simulated-generic",
        "Simulado genérico",
        True,
        "",
        60,
        ("9:16", "16:9", "1:1"),
        True,
        True,
        False,
        0,
    ),
    ProviderSpec(
        "simulated-veo",
        "Simulado estilo Veo",
        True,
        "",
        30,
        ("9:16", "16:9"),
        True,
        False,
        False,
        0,
    ),
    ProviderSpec(
        "simulated-runway",
        "Simulado estilo Runway",
        True,
        "",
        20,
        ("9:16", "1:1"),
        True,
        True,
        False,
        0,
    ),
    ProviderSpec(
        "simulated-costly",
        "Simulado com custo estimado",
        True,
        "",
        15,
        ("9:16",),
        True,
        True,
        True,
        10_000,
    ),
    ProviderSpec(
        "veo",
        "Google Veo (real)",
        False,
        "official_documentation_credentials_and_budget_pending",
        60,
        ("9:16", "16:9"),
        True,
        True,
        True,
        50_000,
    ),
    ProviderSpec(
        "runway",
        "Runway (real)",
        False,
        "official_documentation_credentials_and_budget_pending",
        20,
        ("9:16", "1:1"),
        True,
        True,
        True,
        40_000,
    ),
)

_BY_NAME = {spec.name: spec for spec in SPECS}


def spec(name):
    try:
        return _BY_NAME[name]
    except KeyError:
        raise VideoProviderError("unknown_provider") from None


def catalog():
    return [item.public() for item in SPECS]


class SimulatedProvider:
    """Deterministic in-memory adapter: no network, no file, no charge."""

    def __init__(self, item, ready_after=2):
        self.spec = item
        self.ready_after = ready_after

    def submit(self, request):
        body = json.dumps(request, sort_keys=True, ensure_ascii=False)
        return "sim-" + sha256(
            (self.spec.name + "|" + body).encode("utf-8")
        ).hexdigest()[:16]

    def poll(self, row, mode="ok"):
        progress = min(95, int(100 * row.polls / max(1, self.ready_after)))
        if mode == "fail":
            return {"status": "failed", "code": "provider_failed", "progress": progress}
        if mode == "timeout":
            return {"status": "processing", "polls": row.polls, "progress": progress}
        if row.polls < self.ready_after:
            return {"status": "processing", "polls": row.polls, "progress": progress}
        digest = sha256(
            (row.id + "|" + str(row.external_id)).encode("utf-8")
        ).hexdigest()
        return {
            "status": "ready",
            "progress": 100,
            "asset": {
                "kind": "simulated_asset",
                "sha256": digest,
                "bytes": 0,
                "note": "Adaptador simulado; nenhum arquivo de vídeo real foi gerado.",
            },
            "simulated": True,
            "human_approval_required": True,
            "publish_enabled": False,
        }

    def cancel(self, row):
        return {"status": "cancelled", "external_id": row.external_id}


def provider(name):
    item = spec(name)
    if not item.available:
        raise VideoProviderError("provider_unavailable")
    return SimulatedProvider(item)
