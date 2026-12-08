from typing import Literal
from pydantic import Field
from ..audiovisual.contracts import Contract

Tone = Literal["informativo", "investigativo", "explicativo", "entretenimento"]


class GroundedClaim(Contract):
    id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,80}$")
    text: str = Field(min_length=5, max_length=180)
    kind: Literal["fact", "allegation", "opinion"]
    evidence_id: str = Field(min_length=1, max_length=80)


class ScriptRequest(Contract):
    production_id: str = Field(max_length=36)
    tone: Tone = "informativo"
    duration: Literal[15, 30, 45, 60] = 30
    use_qwen: bool = False
    claims: list[GroundedClaim] = Field(min_length=1, max_length=3)


class DemoRequest(Contract):
    tone: Tone = "informativo"
    duration: Literal[15, 30, 45, 60] = 15
    authorize_local_tts: bool = False
    synthetic_soundtrack: bool = False
    key: str = Field(min_length=8, max_length=80, pattern=r"^[A-Za-z0-9:_-]+$")


class RenderRequest(Contract):
    script_id: str = Field(max_length=36)
    key: str = Field(min_length=8, max_length=80, pattern=r"^[A-Za-z0-9:_-]+$")
    authorize_local_tts: bool = False
    synthetic_soundtrack: bool = False


class ReviewRequest(Contract):
    watched: bool = False
    action: Literal["approve_demo", "reject", "request_changes"]
    sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    notes: str = Field(min_length=20, max_length=2000)


class Selection(Contract):
    claim_ids: list[str] = Field(min_length=1, max_length=3)
