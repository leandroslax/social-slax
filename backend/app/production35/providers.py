"""Independent boundaries. Paid adapters are intentionally hard-disabled."""

from typing import Protocol
from .scripts import ProductionError, selection
from .render import LocalTTS


class ScriptPlanner(Protocol):
    def order(self, claims, tone): ...


class QwenPlanner:
    def __init__(self, transport=None):
        self.transport = transport

    def order(self, claims, tone):
        return selection(claims, tone, self.transport)


class PaidAdapter:
    def __init__(self, name):
        if name not in ("openai", "image-generation", "video-generation"):
            raise ProductionError("unknown_optional_provider")
        self.name = name

    def generate(self, *args, **kwargs):
        # Even a caller-supplied authorization flag cannot enable paid calls in this phase.
        raise ProductionError("paid_provider_not_enabled_in_phase35")


class VoiceProvider(Protocol):
    def synthesize(self, text, folder, authorized, checkpoint): ...


def voice_provider():
    return LocalTTS()
