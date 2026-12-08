"""Provider-independent, bounded data contracts. No SDK or network access."""

from enum import StrEnum
import ipaddress
import re
from urllib.parse import urlsplit
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class Capability(StrEnum):
    SCRIPT = "script"
    IMAGE = "image"
    VIDEO = "video"
    VOICE = "voice"
    TRANSCRIPTION = "transcription"
    MEDIA_SEARCH = "media_search"


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Rights(Contract):
    origin: str = Field(min_length=3, max_length=500)
    license: str = Field(min_length=2, max_length=160)
    permission_reference: str = Field(default="", max_length=500)
    commercial_use: bool = False
    verified_by: str | None = Field(default=None, max_length=36)
    synthetic: bool = False
    simulated: bool = True


class MediaAsset(Contract):
    id: str = Field(min_length=1, max_length=80)
    kind: Literal["image", "video", "animation", "text", "music"]
    reference: str = Field(min_length=1, max_length=500)
    evidence_ids: list[str] = Field(min_length=1, max_length=5)
    rights: Rights
    relevance_reviewed: bool = False

    # References are metadata only. Resolver/network ingestion remains disabled.
    @field_validator("reference")
    @classmethod
    def safe_reference(cls, value):
        if re.fullmatch(r"(mock|asset)://[A-Za-z0-9/_:-]+", value):
            return value
        url = urlsplit(value)
        if (
            url.scheme != "https"
            or not url.hostname
            or url.username
            or url.password
            or url.port not in (None, 443)
            or url.fragment
            or any(c.isspace() for c in value)
        ):
            raise ValueError(
                "Use managed asset references or HTTPS without credentials"
            )
        host = url.hostname.lower()
        if host == "localhost" or host.endswith((".localhost", ".local", ".internal")):
            raise ValueError("Private media origin blocked")
        try:
            address = ipaddress.ip_address(host)
        except ValueError:
            address = None
        if address and not address.is_global:
            raise ValueError("Private media origin blocked")
        return value


class Claim(Contract):
    text: str = Field(min_length=3, max_length=1000)
    kind: Literal["fact", "opinion"] = "fact"
    evidence_ids: list[str] = Field(min_length=1, max_length=5)


class Scene(Contract):
    id: str = Field(min_length=1, max_length=40)
    start: float = Field(ge=0, le=60)
    end: float = Field(gt=0, le=60)
    role: Literal["hook", "development", "closing"]
    narration: str = Field(min_length=1, max_length=1800)
    visual_brief: str = Field(min_length=5, max_length=600)
    evidence_ids: list[str] = Field(min_length=1, max_length=5)
    movement: Literal["none", "pan_left", "pan_right", "zoom_in", "zoom_out"] = (
        "zoom_in"
    )
    transition: Literal["cut", "crossfade"] = "cut"
    caption_style: Literal["highlight", "fade"] = "highlight"
    assets: list[MediaAsset] = Field(default_factory=list, max_length=5)
    media_kind: Literal["image", "video", "animation"] = "image"
    visual_provider: Literal[
        "mock-local", "licensed-local", "openai-image", "runway-video"
    ] = "mock-local"
    caption_text: str | None = Field(default=None, min_length=1, max_length=1800)
    local_asset_id: str | None = Field(default=None, pattern=r"^[a-zA-Z0-9_-]{1,80}$")
    claims: list[Claim] = Field(default_factory=list, max_length=10)

    @model_validator(mode="after")
    def ordered(self):
        if self.end <= self.start:
            raise ValueError("Scene end must follow start")
        return self


class ScenePlan(Contract):
    template_id: Literal[
        "politics",
        "football",
        "skate",
        "sports",
        "technology",
        "science",
        "economy",
        "entertainment",
        "general",
    ] = "general"
    style: Literal["journalistic", "dynamic", "cinematic"] = "journalistic"
    platform: Literal["instagram", "tiktok", "youtube_shorts"] = "instagram"
    template_revision: int = Field(default=1, ge=1)

    duration_seconds: Literal[15, 30, 45, 60] = 45
    mode: Literal["economic", "hybrid", "premium"] = "economic"
    voice: str = Field(default="mock:pt-BR-journalistic", max_length=80)
    speed: float = Field(default=1.0, ge=0.8, le=1.2)
    voice_profile: Literal["mock-pt-br-female", "mock-pt-br-male"] = "mock-pt-br-female"
    soundtrack: Literal["none", "synthetic-test"] = "none"
    sound_effects: bool = False
    scenes: list[Scene] = Field(min_length=3, max_length=12)
    adjustment_notes: str = Field(default="", max_length=2000)

    @field_validator("voice")
    @classmethod
    def known_voice(cls, value):
        if value not in ("mock:pt-BR-journalistic", "local:espeak-pt-br"):
            raise ValueError("Voice not prepared in this phase")
        return value

    @model_validator(mode="after")
    def timeline(self):
        if (
            self.scenes[0].role != "hook"
            or self.scenes[0].start != 0
            or self.scenes[0].end > 3
        ):
            raise ValueError("Hook must start at zero and fit the first three seconds")
        if (
            self.scenes[-1].role != "closing"
            or abs(self.scenes[-1].end - self.duration_seconds) > 0.01
        ):
            raise ValueError("Closing must end at the target duration")
        if len({s.id for s in self.scenes}) != len(self.scenes):
            raise ValueError("Scene identifiers must be unique")
        if any(
            abs(a.end - b.start) > 0.01 for a, b in zip(self.scenes, self.scenes[1:])
        ):
            raise ValueError("Timeline must be contiguous")
        return self


class ProviderRequest(Contract):
    capability: Capability
    text: str = Field(default="", max_length=6000)
    duration_seconds: int = Field(default=45, ge=1, le=60)
    evidence_ids: list[str] = Field(default_factory=list, max_length=5)
    idempotency_key: str = Field(min_length=8, max_length=100)


class ProviderResult(Contract):
    capability: Capability
    provider: str = Field(max_length=80)
    simulated: bool = True
    reference: str = Field(max_length=500)
    billed_micro_usd: int = Field(default=0, ge=0)
    input_units: int = Field(default=0, ge=0)
    output_units: int = Field(default=0, ge=0)
    latency_ms: int = Field(default=0, ge=0)
