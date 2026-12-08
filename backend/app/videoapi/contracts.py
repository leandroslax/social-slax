"""Phase 3.9 — provider-independent video generation API boundary.

No SDK, no socket, no credential is used here: real providers stay unavailable
until official documentation, authorization and budget exist.
"""

from typing import Literal

from pydantic import Field, field_validator

from ..audiovisual.contracts import Contract

Rights = Literal["own", "licensed", "third_party", "synthetic"]


class GenerationRequest(Contract):
    key: str = Field(min_length=8, max_length=80, pattern=r"^[A-Za-z0-9:_-]+$")
    provider: str = Field(min_length=3, max_length=40, pattern=r"^[a-z0-9-]+$")
    prompt: str = Field(min_length=20, max_length=4000)
    duration: int = Field(ge=4, le=60)
    aspect: Literal["9:16", "16:9", "1:1"] = "9:16"
    rights: Rights
    rights_evidence: str = Field(default="", max_length=300)
    script_id: str | None = Field(default=None, max_length=36)
    seed: int | None = Field(default=None, ge=0, le=2_147_483_647)

    @field_validator("prompt")
    @classmethod
    def plain_text(cls, value):
        if "<" in value or ">" in value:
            raise ValueError("prompt_must_be_plain_text")
        return value


class CostUpdate(Contract):
    actual_micro_usd: int = Field(ge=0, le=100_000_000)
    source: Literal["provider_reported", "manual"] = "manual"


class ReviewRequest(Contract):
    action: Literal["approve", "reject"]
    notes: str = Field(min_length=10, max_length=500)
