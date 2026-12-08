"""Interchangeable provider contracts and a simulation-only execution policy.

Configured external providers are descriptors, not working integrations. They never
import an SDK, resolve an endpoint, read a credential, or perform network I/O.
"""

from dataclasses import dataclass
from typing import Protocol
import time
from .contracts import Capability, ProviderRequest, ProviderResult
from ..config import settings
from .manager import order, CircuitBreaker


class ProviderError(Exception):
    def __init__(self, code="provider_failed", retryable=False):
        super().__init__(code)
        self.retryable = retryable


class Provider(Protocol):
    name: str
    simulated: bool
    capabilities: frozenset[Capability]

    def execute(self, request: ProviderRequest) -> ProviderResult: ...


# Typed extension points share bounded requests/results across SDK implementations.
class LLMProvider(Provider, Protocol): ...


class ImageProvider(Provider, Protocol): ...


class VideoProvider(Provider, Protocol): ...


class VoiceProvider(Provider, Protocol): ...


class TranscriptionProvider(Provider, Protocol): ...


class MediaSearchProvider(Provider, Protocol): ...


@dataclass(frozen=True)
class Budget:
    per_video_micro_usd: int = 0
    daily_micro_usd: int = 0
    spent_today_micro_usd: int = 0

    def check(self, estimate):
        if estimate is None:
            raise ProviderError("unknown_cost")
        if (
            estimate < 0
            or estimate > self.per_video_micro_usd
            or self.spent_today_micro_usd + estimate > self.daily_micro_usd
        ):
            raise ProviderError("budget_exceeded")


class MockProvider:
    name = "mock-local"
    simulated = True
    capabilities = frozenset(Capability)

    def execute(self, request):
        return ProviderResult(
            capability=request.capability,
            provider=self.name,
            reference="mock://"
            + request.capability.value
            + "/"
            + request.idempotency_key,
            input_units=len(request.text.split()),
            output_units=1,
        )


@dataclass(frozen=True)
class PreparedProvider:
    name: str
    capabilities: frozenset[Capability]
    credential_env: str | None = None
    simulated: bool = False

    def execute(self, request):
        raise ProviderError("integration_not_enabled")


def catalog():
    return [
        {
            "id": "mock-local",
            "status": "simulated",
            "capabilities": [c.value for c in Capability],
        },
        {
            "id": "local-qwen",
            "status": "adapter_prepared_disabled_by_default",
            "capabilities": ["script"],
        },
        {
            "id": "local-espeak",
            "status": "existing_service_not_called_in_phase31",
            "capabilities": ["voice"],
        },
        {"id": "external-llm", "status": "interface_only", "capabilities": ["script"]},
        {
            "id": "external-visual",
            "status": "interface_only",
            "capabilities": ["image", "video", "media_search"],
        },
        {
            "id": "external-audio",
            "status": "interface_only",
            "capabilities": ["voice", "transcription"],
        },
    ]


class ProviderRouter:
    def __init__(self, providers=None, attempts=2, budget=None, observations=None):
        self.providers = providers if providers is not None else [MockProvider()]
        self.attempts = max(1, min(attempts, 2))
        self.events = []
        self.observations = observations or {}
        self.budget = budget or Budget()

    def execute(self, request, budget=None):
        # Hard phase gate: an environment flag or credential cannot enable real calls.
        (budget or self.budget).check(0)
        for provider in order(self.providers, request.capability, self.observations):
            if request.capability not in provider.capabilities:
                continue
            if not provider.simulated:
                self.events.append(
                    {
                        "provider": "unavailable",
                        "code": "real_calls_blocked",
                        "capability": request.capability.value,
                    }
                )
                continue
            breaker = CircuitBreaker("provider-" + provider.name)
            if not breaker.available():
                self.events.append(
                    {
                        "provider": provider.name,
                        "capability": request.capability.value,
                        "code": "circuit_open",
                    }
                )
                continue
            for attempt in range(self.attempts):
                started = time.monotonic()
                try:
                    result = ProviderResult.model_validate(provider.execute(request))
                    if (
                        not result.simulated
                        or result.billed_micro_usd != 0
                        or result.capability != request.capability
                    ):
                        raise ProviderError("simulation_policy_violation")
                    breaker.success()
                    self.events.append(
                        {
                            "provider": provider.name,
                            "capability": request.capability.value,
                            "attempt": attempt + 1,
                            "status": "simulated",
                            "billed_micro_usd": 0,
                            "latency_ms": round((time.monotonic() - started) * 1000),
                        }
                    )
                    return result
                except ProviderError as error:
                    breaker.failure()
                    # Only fixed internal codes are exposed; no exception payload/credentials.
                    code = (
                        str(error)
                        if str(error)
                        in (
                            "provider_failed",
                            "provider_timeout",
                            "simulation_policy_violation",
                        )
                        else "provider_failed"
                    )
                    self.events.append(
                        {
                            "provider": provider.name,
                            "capability": request.capability.value,
                            "attempt": attempt + 1,
                            "code": code,
                        }
                    )
                    if not error.retryable:
                        break
                except Exception:
                    breaker.failure()
                    self.events.append(
                        {
                            "provider": provider.name,
                            "capability": request.capability.value,
                            "code": "provider_failed",
                        }
                    )
                    break
        raise ProviderError("no_simulated_provider_available")


def configured_router():
    config = settings()
    descriptors = []
    for capability, name in [
        (Capability.SCRIPT, config.av_llm_provider),
        (Capability.IMAGE, config.av_visual_provider),
        (Capability.VIDEO, config.av_visual_provider),
        (Capability.MEDIA_SEARCH, config.av_visual_provider),
        (Capability.VOICE, config.av_voice_provider),
        (Capability.TRANSCRIPTION, config.av_voice_provider),
    ]:
        if name != "mock-local":
            # Expose only a fixed capability descriptor, not arbitrary env contents.
            descriptors.append(
                PreparedProvider(
                    "prepared-" + capability.value, frozenset([capability])
                )
            )
    return ProviderRouter(
        [*descriptors, MockProvider()],
        budget=Budget(
            per_video_micro_usd=config.av_per_video_budget_micro_usd,
            daily_micro_usd=config.av_daily_budget_micro_usd,
        ),
    )
