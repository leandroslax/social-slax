"""Tests for new modules: long cuts, agents and AI settings."""

from types import SimpleNamespace

import pytest
from cryptography.fernet import Fernet
from fastapi import HTTPException
from sqlalchemy import select

from app.ai import crypto
from app.ai import service as ai_service
from app.agents import service as agents
from app.db import SessionLocal
from app.longcuts import service as longcuts
from app.longcuts.models import LongVideo
from app.models import User


def _user():
    with SessionLocal() as db:
        return db.scalar(select(User).where(User.role == "admin"))


def _video(db, duration=100.0):
    video = LongVideo(title="Teste", path="/tmp/none.mp4", duration=duration)
    db.add(video)
    db.commit()
    return video


def test_longcuts_reject_invalid_plan(admin):
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.role == "admin"))
        video = _video(db)
        for count, seconds in ((2, 10), (3, 61), (10, 60)):
            with pytest.raises(ValueError):
                longcuts.plan(db, user, video, count, seconds)


def test_longcuts_plan_creates_clips(admin):
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.role == "admin"))
        video = _video(db)
        clips = longcuts.plan(db, user, video, 3, 10)
        assert len(clips) == 3
        assert all(clip.end - clip.start <= 10.001 for clip in clips)
        assert video.status == "processing"


def test_agents_reject_invalid_role(admin):
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.role == "admin"))
        with pytest.raises(HTTPException):
            agents.run(db, user, "hacker", "tarefa")


def test_agents_parse_json_fences():
    assert agents.parse_json('```json\n{"summary":"ok"}\n```') == {"summary": "ok"}


def test_ai_custom_key_is_encrypted(admin, monkeypatch):
    key = Fernet.generate_key()
    monkeypatch.setattr(crypto, "_cipher", lambda: Fernet(key))
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.role == "admin"))
        result = ai_service.save(
            db, user,
            SimpleNamespace(engine="custom", custom_base_url="https://api.example.com/v1",
                            custom_model="modelo-teste", api_key="sk-segredo-123"),
        )
        row = ai_service.get(db)
        assert result["engine"] == "custom"
        assert row.custom_key and "sk-segredo-123" not in row.custom_key
        assert ai_service.status(db)["custom"]["key_set"] is True
