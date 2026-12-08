"""Phase 4.6: YouTube OAuth mock, quota and simulated uploads."""

import pytest
from cryptography.fernet import Fernet
from sqlalchemy import select

from app.config import settings
from app.db import SessionLocal
from app.models import User
from app.instagram.vault import TokenVault
from app.youtube.models import YouTubeConnection


@pytest.fixture
def enabled(admin, monkeypatch, tmp_path):
    keyfile = tmp_path / "youtube_vault_keys"
    keyfile.write_bytes(Fernet.generate_key())
    keyfile.chmod(0o600)
    monkeypatch.setattr(settings(), "youtube_enabled", True)
    monkeypatch.setattr(settings(), "youtube_vault_key_file", str(keyfile))
    monkeypatch.setattr(settings(), "youtube_daily_quota", 10_000)
    return admin


def connect(client):
    begin = client.post("/api/youtube/connections/begin", json={})
    assert begin.status_code == 200, begin.text
    body = begin.json()
    assert body["mode"] == "mock" and body["real"] is False
    assert body["authorize_url"].startswith("https://mock.invalid/oauth/youtube")
    callback = client.post(
        "/api/youtube/connections/callback",
        json={
            "state": body["state"],
            "code": "mock-youtube-code-123456",
            "channel_name": "R4DAR",
            "channel_handle": "@r4darbrasil",
        },
    )
    assert callback.status_code == 200, callback.text
    return body, callback.json()


def payload(key="youtube-fixture-46", **extra):
    return {
        "key": key,
        "title": "Teste sintético R4DAR",
        "description": "Descrição sintética usada apenas em teste local.",
        "tags": ["R4DAR", "teste"],
        "video_ref": "phase46/videos/fast_news.mp4",
        **extra,
    }


def test_disabled_by_default(admin):
    assert admin.get("/api/youtube/status").json()["enabled"] is False
    assert admin.post("/api/youtube/connections/begin", json={}).status_code == 409


def test_connect_seals_token_and_reports_mock(enabled):
    _, connection = connect(enabled)
    assert connection["status"] == "connected"
    assert connection["channel"] == "R4DAR"
    assert connection["handle"] == "@r4darbrasil"
    assert connection["official_api"] is False and connection["mode"] == "mock"
    with SessionLocal() as db:
        row = db.scalar(select(YouTubeConnection))
        assert row.token_ciphertext and "mock-youtube-token-" not in row.token_ciphertext
        token = TokenVault.from_file(settings().youtube_vault_key_file).open(
            row.token_ciphertext, row.id, row.generation
        )
        assert token.startswith("mock-youtube-token-")


def test_state_replay_is_rejected(enabled):
    body, _ = connect(enabled)
    replay = enabled.post(
        "/api/youtube/connections/callback",
        json={"state": body["state"], "code": "another-code-123456"},
    )
    assert replay.status_code == 409
    assert replay.json()["detail"] == "oauth_state_invalid"


def test_upload_requires_connection(enabled):
    response = enabled.post("/api/youtube/uploads", json=payload())
    assert response.status_code == 409
    assert response.json()["detail"] == "connection_required"


def test_prepare_and_dispatch_are_simulated(enabled):
    connect(enabled)
    created = enabled.post("/api/youtube/uploads", json=payload()).json()
    assert created["state"] == "prepared"
    assert created["private_until_audit"] is True
    dispatched = enabled.post(f"/api/youtube/uploads/{created['id']}/dispatch", json={}).json()
    assert dispatched["state"] == "simulated_published"
    assert dispatched["published"] is False and dispatched["real"] is False
    assert dispatched["receipt"]["mode"] == "mock"
    assert dispatched["receipt"]["visibility"] == "private"
    assert dispatched["quota_units"] == 1600


def test_title_and_tags_limits(enabled):
    connect(enabled)
    long_title = enabled.post("/api/youtube/uploads", json=payload(title="x" * 101))
    assert long_title.status_code == 422
    many_tags = enabled.post(
        "/api/youtube/uploads", json=payload(tags=[f"t{i}" for i in range(31)])
    )
    assert many_tags.status_code == 422


def test_daily_quota_blocks_preparation(enabled, monkeypatch):
    connect(enabled)
    monkeypatch.setattr(settings(), "youtube_daily_quota", 1600)
    enabled.post("/api/youtube/uploads", json=payload("quota-a-46"))
    first = enabled.post(f"/api/youtube/uploads/{enabled.get('/api/youtube/uploads').json()['uploads'][0]['id']}/dispatch", json={})
    assert first.status_code == 200
    blocked = enabled.post("/api/youtube/uploads", json=payload("quota-b-46"))
    assert blocked.status_code == 409
    assert blocked.json()["detail"] == "daily_quota_exceeded"


def test_idempotency_and_cancel(enabled):
    connect(enabled)
    first = enabled.post("/api/youtube/uploads", json=payload("same-key-46")).json()
    second = enabled.post("/api/youtube/uploads", json=payload("same-key-46")).json()
    assert first["id"] == second["id"]
    cancelled = enabled.post(f"/api/youtube/uploads/{first['id']}/cancel", json={}).json()
    assert cancelled["state"] == "cancelled"


def test_viewer_cannot_connect_or_upload(enabled):
    with SessionLocal() as db:
        db.scalar(select(User)).role = "viewer"
        db.commit()
    assert enabled.post("/api/youtube/connections/begin", json={}).status_code == 403
    assert enabled.post("/api/youtube/uploads", json=payload()).status_code == 403
