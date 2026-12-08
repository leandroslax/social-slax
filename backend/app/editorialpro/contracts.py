from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator


class Contract(BaseModel):
    model_config = ConfigDict(
        extra="forbid", str_strip_whitespace=True, allow_inf_nan=False
    )


class TopicInput(Contract):
    name: str = Field(min_length=2, max_length=120)
    keywords: list[str] = Field(min_length=1, max_length=20)
    related: list[str] = Field(default_factory=list, max_length=20)
    exclusions: list[str] = Field(default_factory=list, max_length=20)
    languages: list[str] = Field(
        default_factory=lambda: ["pt"], min_length=1, max_length=5
    )
    regions: list[str] = Field(
        default_factory=lambda: ["BR"], min_length=1, max_length=5
    )
    source_ids: list[str] = Field(default_factory=list, max_length=20)
    frequency_minutes: int = Field(default=240, ge=60, le=10080)
    priority: int = Field(default=50, ge=0, le=100)
    brand_id: str | None = Field(default=None, min_length=36, max_length=36)
    enabled: bool = True
    weights: dict[str, int] = Field(
        default_factory=lambda: {
            "recency": 20,
            "growth": 10,
            "engagement": 10,
            "relevance": 20,
            "recurrence": 10,
            "audience": 5,
            "brand_fit": 10,
            "credibility": 5,
            "rights": 5,
            "originality": 5,
        }
    )

    @model_validator(mode="after")
    def validate_values(self):
        keys = {
            "recency",
            "growth",
            "engagement",
            "relevance",
            "recurrence",
            "audience",
            "brand_fit",
            "credibility",
            "rights",
            "originality",
        }
        if (
            set(self.weights) != keys
            or any(
                type(v) is not int or not 0 <= v <= 100 for v in self.weights.values()
            )
            or sum(self.weights.values()) == 0
        ):
            raise ValueError("Pesos inválidos")
        for field in [
            "keywords",
            "related",
            "exclusions",
            "languages",
            "regions",
            "source_ids",
        ]:
            values = getattr(self, field)
            if any(not v.strip() or len(v) > 100 for v in values):
                raise ValueError("Termo inválido")
        if any(
            not __import__("re").fullmatch(r"[a-z]{2,3}(?:-[A-Za-z]{2,4})?", v)
            for v in self.languages
        ):
            raise ValueError("Idioma inválido")
        if any(not __import__("re").fullmatch(r"[A-Z]{2}", v) for v in self.regions):
            raise ValueError("Região ISO inválida")
        return self


class Search(Contract):
    provider: Literal["rss", "youtube"] = "rss"
    query: str = Field(default="", max_length=160)
    kind: Literal["all", "video", "live", "completed", "upcoming", "long"] = "all"
    channel_id: str = Field(
        default="", max_length=40, pattern=r"^(?:UC[A-Za-z0-9_-]{22})?$"
    )
    playlist_id: str = Field(default="", max_length=100, pattern=r"^[A-Za-z0-9_-]*$")
    published_after: str = Field(default="", max_length=40)
    duration: Literal["any", "short", "medium", "long"] = "any"
    order: Literal["relevance", "date", "viewCount"] = "relevance"
    min_views: int = Field(default=10000, ge=0, le=100000000)
    min_likes: int = Field(default=1000, ge=0, le=10000000)
    url: str = Field(default="", max_length=1000)
    refresh_feeds: bool = False
    key: str = Field(min_length=8, max_length=80)


class BrandInput(Contract):
    name: str = Field(default="R4DAR", min_length=2, max_length=100)
    revision: int = Field(default=0, ge=0)
    primary: str = Field(default="#152A21", pattern=r"^#[0-9a-fA-F]{6}$")
    secondary: str = Field(default="#C9F277", pattern=r"^#[0-9a-fA-F]{6}$")
    font: Literal["DejaVu Sans", "Noto Sans"] = "DejaVu Sans"
    subtitle_size: int = Field(default=54, ge=24, le=80)
    watermark: Literal["br", "bl", "tr", "tl"] = "br"
    narrative: str = Field(default="Informativo, gamer e tecnológico", max_length=200)
    voice: str = Field(default="não configurada", max_length=100)
    cta: str = Field(
        default="Curtiu? Siga a R4DAR para mais novidades!", max_length=180
    )
    cta_seconds: float = Field(default=2, ge=0, le=3)
    framing: Literal["fit", "center_crop"] = "fit"


class Segment(Contract):
    start: float = Field(ge=0)
    end: float = Field(gt=0)
    text: str = Field(min_length=1, max_length=1000)
    speaker: str | None = Field(default=None, max_length=80)

    @model_validator(mode="after")
    def interval(self):
        if self.end <= self.start:
            raise ValueError("Intervalo inválido")
        return self


class TranscriptInput(Contract):
    segments: list[Segment] = Field(min_length=1, max_length=3000)
    attestation: str = Field(min_length=20, max_length=1000)
    language: str = Field(default="pt-BR", max_length=20)
    platforms: list[Literal["reels", "shorts", "tiktok", "facebook"]] = Field(
        min_length=1, max_length=4
    )
    expires_at: str | None = Field(default=None, max_length=40)


class ClipInput(Contract):
    automatic: bool = False
    platform: Literal["reels", "shorts", "tiktok", "facebook"] = "shorts"
    targets: list[Literal[15, 30, 60]] = Field(
        default_factory=lambda: [15, 30, 60], min_length=1, max_length=3
    )


class RenderInput(Contract):
    brand_id: str = Field(min_length=36, max_length=36)
    start: float | None = Field(default=None, ge=0)
    end: float | None = Field(default=None, gt=0)
    platform: Literal["reels", "shorts", "tiktok", "facebook"] = "reels"
    preview: bool = True
    key: str = Field(min_length=8, max_length=80)


class PolicyInput(Contract):
    mode: Literal["manual", "semiautomatic", "controlled_autonomous"] = "manual"
    paused: bool = True
    steps: list[Literal["research"]] = Field(default_factory=list, max_length=1)
    reason: str = Field(min_length=20, max_length=500)
    expires_at: str | None = Field(default=None, max_length=40)


class ReviewInput(Contract):
    watched: bool = False
    notes: str = Field(default="", max_length=2000)
