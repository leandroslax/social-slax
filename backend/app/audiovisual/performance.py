"""Future performance intake contract. No social connection or invented metrics."""

from datetime import datetime
from typing import Literal
from pydantic import Field, field_validator
from .contracts import Contract
from .models import AudiovisualPlan
from ..studio.models import VideoJob


class PerformanceObservation(Contract):
    platform: Literal["instagram", "tiktok", "youtube_shorts"]
    plan_id: str = Field(min_length=1, max_length=36)
    script_id: str = Field(min_length=1, max_length=36)
    video_job_id: str | None = Field(default=None, max_length=36)
    template_id: str = Field(min_length=1, max_length=40)
    captured_at: datetime
    provenance: Literal["platform_api", "manual", "simulation"]
    views: int | None = Field(default=None, ge=0)
    retention_ratio: float | None = Field(default=None, ge=0, le=1)
    average_watch_seconds: float | None = Field(default=None, ge=0)
    shares: int | None = Field(default=None, ge=0)
    comments: int | None = Field(default=None, ge=0)
    likes: int | None = Field(default=None, ge=0)
    completion_ratio: float | None = Field(default=None, ge=0, le=1)

    @field_validator("captured_at")
    @classmethod
    def timezone_required(cls, value):
        if value.tzinfo is None:
            raise ValueError("Timestamp must include timezone")
        return value


def validate_link(db, observation):
    plan = db.get(AudiovisualPlan, observation.plan_id)
    if (
        not plan
        or plan.script_id != observation.script_id
        or plan.content.get("template_id", "general") != observation.template_id
    ):
        raise ValueError("metrics_version_mismatch")
    if observation.video_job_id:
        job = db.get(VideoJob, observation.video_job_id)
        if not job or job.script_id != plan.script_id:
            raise ValueError("metrics_video_mismatch")
    return {
        "plan_id": plan.id,
        "script_id": plan.script_id,
        "template_revision": plan.content.get("template_revision", 1),
        "style": plan.content.get("style", "journalistic"),
        "plan_revision": plan.revision,
        "metric_data": observation.model_dump(mode="json"),
        "imported": False,
        "social_connection": False,
    }
