"""Observed provider selection and Redis circuit breaker, without paid calls."""

from dataclasses import dataclass
from .. import security


@dataclass(frozen=True)
class Observation:
    available: bool = True
    simulated_quote: int | None = 0
    latency_ms: int | None = None
    observed_quality: float | None = None
    active: int = 0
    capacity: int = 1


def order(providers, capability, observations=None):
    observations = observations or {}
    candidates = []
    for position, provider in enumerate(providers):
        state = observations.get(provider.name, Observation())
        if (
            capability not in provider.capabilities
            or not state.available
            or state.active >= state.capacity
            or state.simulated_quote is None
        ):
            continue
        candidates.append(
            (
                (
                    state.simulated_quote,
                    -(state.observed_quality or 0),
                    state.latency_ms if state.latency_ms is not None else 10**9,
                    position,
                ),
                provider,
            )
        )
    return [provider for _, provider in sorted(candidates, key=lambda item: item[0])]


class CircuitBreaker:
    def __init__(self, name="qwen-editorial", threshold=3, cooldown=60):
        self.key = "av:circuit:" + name
        self.threshold = threshold
        self.cooldown = cooldown

    def available(self):
        return not security.cache.exists(self.key + ":open")

    def success(self):
        security.cache.delete(self.key + ":failures")

    def failure(self):
        count = security.cache.incr(self.key + ":failures")
        security.cache.expire(self.key + ":failures", self.cooldown)
        if count >= self.threshold:
            security.cache.set(self.key + ":open", "1", ex=self.cooldown)
