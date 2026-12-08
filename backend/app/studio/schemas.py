from pydantic import BaseModel, ConfigDict, Field, field_validator


class ScriptContent(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    title: str = Field(min_length=5, max_length=180)
    description: str = Field(min_length=10, max_length=1000)
    presentation: str = Field(min_length=5, max_length=280)
    hashtags: list[str] = Field(min_length=1, max_length=8)
    narration: str = Field(min_length=100, max_length=1800)
    evidence_ids: list[str] = Field(min_length=1, max_length=5)

    @field_validator("narration")
    @classmethod
    def narration_length(cls, value):
        if not 60 <= len(value.split()) <= 180:
            raise ValueError("A narração deve conter entre 60 e 180 palavras.")
        return value

    @field_validator("hashtags")
    @classmethod
    def hashtag_format(cls, values):
        if any(
            not v.startswith("#") or len(v) > 40 or not v[1:].isalnum() for v in values
        ):
            raise ValueError("Use hashtags simples de até 40 caracteres.")
        return values


class ScriptEdit(BaseModel):
    version: int = Field(ge=1)
    content: ScriptContent
    duration_seconds: int = Field(default=45, ge=30, le=60)
    watermark: str = Field(default="Social SLAX", max_length=60)
    music_enabled: bool = False


class VersionInput(BaseModel):
    version: int = Field(ge=1)


class CreateProduction(BaseModel):
    trend_id: str = Field(min_length=1, max_length=36)


class DecisionInput(VersionInput):
    notes: str = Field(min_length=20, max_length=3000)
    watched: bool = False
