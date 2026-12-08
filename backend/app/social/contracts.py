"""Phase 4.0 contracts: platform-agnostic connections and publications."""

from typing import Literal

from pydantic import Field, field_validator

from ..audiovisual.contracts import Contract

Platform = Literal["instagram", "facebook", "tiktok", "youtube", "x"]


class ConnectBegin(Contract):
    redirect_uri: str = Field(default="https://mock.invalid/callback", max_length=300)
    requested_scopes: list[str] = Field(default_factory=list, max_length=10)

    @field_validator("redirect_uri")
    @classmethod
    def mock_redirect(cls, value):
        if not value.startswith("https://"):
            raise ValueError("https_redirect_required")
        return value


class ConnectCallback(Contract):
    state: str = Field(min_length=20, max_length=200)
    code: str = Field(min_length=8, max_length=200)
    account_label: str = Field(min_length=2, max_length=100)


class PublicationCreate(Contract):
    key: str = Field(min_length=8, max_length=80, pattern=r"^[A-Za-z0-9:_-]+$")
    platform: Platform
    title: str = Field(min_length=5, max_length=300)
    caption: str = Field(min_length=5, max_length=5000)
    media_ref: str = Field(min_length=3, max_length=300)
    rights: Literal["own", "licensed", "third_party", "synthetic"]
    rights_evidence: str = Field(default="", max_length=300)
    scheduled_at: str | None = Field(default=None, max_length=40)
    consent_watched: bool = False
