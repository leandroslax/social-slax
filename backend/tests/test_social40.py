"""Phase 4.0 fixtures: mock OAuth, encrypted vault and simulated publications."""

from datetime import timedelta

import pytest
from cryptography.fernet import Fernet
from sqlalchemy import select

from app.config import settings
from app.db import SessionLocal
from app.models import User, now
from app.social import service
from app.social.models import SocialConnection, SocialPublication
from app.instagram.vault import TokenVault


@pytest.fixture
def enabled(admin, monkeypatch, tmp_path):
    keyfile = tmp_path / "social_vault_keys"
    keyfile.write_bytes(Fernet.generate_key())
    keyfile.chmod(0o600)
    monkeypatch.setattr(settings(), "social_enabled", True)
    monkeypatch.setattr(settings(), "social_vault_key_file", str(keyfile))
    return admin


def connect(client, platform="instagram", label="Conta sintética"):
    begin = client.post(f"/api/social/connections/{platform}/begin", json={})
    assert begin.status_code == 200, begin.text
    body = begin.json()
    assert body["mode"] == "mock" and body["real"] is False
    assert body["authorize_url"].startswith("https://mock.invalid/oauth/")
    callback = client.post(
        f"/api/social/connections/{platform}/callback",
        json={
            "state": body["state"],
            "code": "mock-authorization-code-123456",
            "account_label": label,
        },
    )
    assert callback.status_code == 200, callback.text
    return body, callback.json()


def publication(key="social-fixture-40", platform="instagram", **extra):
    return {
        "key": key,
        "platform": platform,
        "title": "Título sintético de teste",
        "caption": "Legenda sintética usada apenas em teste local.",
        "media_ref": "media/fixture.mp4",
        "rights": "synthetic",
        **extra,
    }


def create(client, key="social-fixture-40", platform="instagram", **extra):
    response = client.post(
        "/api/social/publications", json=publication(key, platform, **extra)
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_disabled_by_default(admin, monkeypatch):
    assert admin.get("/api/social/status").json()["enabled"] is False
    response = admin.post("/api/social/connections/instagram/begin", json={})
    assert response.status_code == 409
    assert response.json()["detail"] == "social_disabled"


def test_catalog_lists_five_platforms_without_real_api(enabled):
    body = enabled.get("/api/social/connections").json()
    assert body["real_publish_enabled"] is False
    assert len(body["connections"]) == 5
    assert {item["platform"] for item in body["connections"]} == {
        "instagram",
        "facebook",
        "tiktok",
        "youtube",
        "x",
    }
    assert all(item["status"] == "not_configured" for item in body["connections"])
    assert all(item["official_api"] is False for item in body["connections"])
    assert all(item["capabilities"]["real_publish_enabled"] is False for item in body["connections"])


def test_connect_seals_mock_token_and_reports_connected(enabled):
    _, connection = connect(enabled)
    assert connection["status"] == "connected"
    assert connection["account"] == "Conta sintética"
    assert connection["scopes"]
    with SessionLocal() as db:
        row = db.scalar(select(SocialConnection))
        assert row.token_ciphertext and "mock-token-" not in row.token_ciphertext
        token = TokenVault.from_file(settings().social_vault_key_file).open(
            row.token_ciphertext, row.id, row.generation
        )
        assert token.startswith("mock-token-")


def test_oauth_state_cannot_be_replayed(enabled):
    body, _ = connect(enabled)
    replay = enabled.post(
        "/api/social/connections/instagram/callback",
        json={
            "state": body["state"],
            "code": "another-code-123456",
            "account_label": "Outra conta",
        },
    )
    assert replay.status_code == 409
    assert replay.json()["detail"] == "oauth_state_invalid"

    invalid = enabled.post(
        "/api/social/connections/instagram/callback",
        json={
            "state": "x" * 40,
            "code": "another-code-123456",
            "account_label": "Outra conta",
        },
    )
    assert invalid.status_code == 409


def test_expired_oauth_state_is_rejected(enabled):
    begin = enabled.post("/api/social/connections/instagram/begin", json={}).json()
    from app.social.models import SocialOAuthAttempt
    from hashlib import sha256

    with SessionLocal() as db:
        attempt = db.get(SocialOAuthAttempt, sha256(begin["state"].encode()).hexdigest())
        attempt.expires_at = now() - timedelta(minutes=1)
        db.commit()
    response = enabled.post(
        "/api/social/connections/instagram/callback",
        json={
            "state": begin["state"],
            "code": "mock-code-123456",
            "account_label": "Conta atrasada",
        },
    )
    assert response.status_code == 409
    assert response.json()["detail"] == "oauth_state_expired"


def test_disconnect_clears_token_and_bumps_generation(enabled):
    connect(enabled)
    response = enabled.post("/api/social/connections/instagram/disconnect", json={})
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "not_configured" and body["account"] == ""
    with SessionLocal() as db:
        row = db.scalar(select(SocialConnection))
        assert row.token_ciphertext is None and row.generation == 2


def test_publication_requires_connection(enabled):
    response = enabled.post("/api/social/publications", json=publication())
    assert response.status_code == 409
    assert response.json()["detail"] == "connection_required"


def test_publication_validations(enabled):
    connect(enabled)
    too_long = enabled.post(
        "/api/social/publications",
        json=publication("long-caption-40", caption="x" * 2300),
    )
    assert too_long.status_code == 409
    assert too_long.json()["detail"] == "caption_exceeds_platform_limit"

    third = enabled.post(
        "/api/social/publications",
        json=publication("third-party-40", rights="third_party"),
    )
    assert third.status_code == 409 and third.json()["detail"] == "third_party_rights_blocked"

    licensed = enabled.post(
        "/api/social/publications",
        json=publication("licensed-40", rights="licensed"),
    )
    assert licensed.status_code == 409 and licensed.json()["detail"] == "rights_evidence_required"

    text_media = enabled.post(
        "/api/social/publications",
        json=publication("text-media-40", media_ref="nota.txt"),
    )
    assert text_media.status_code == 409 and text_media.json()["detail"] == "video_media_required"


def test_simulated_publication_never_reports_real_publish(enabled):
    connect(enabled)
    created = create(enabled)
    assert created["state"] == "ready" and created["published"] is False
    dispatched = enabled.post(
        f"/api/social/publications/{created['id']}/dispatch", json={}
    ).json()
    assert dispatched["state"] == "simulated_published"
    assert dispatched["published"] is False
    assert dispatched["real"] is False
    assert dispatched["receipt"]["mode"] == "mock"
    assert dispatched["receipt"]["external_id"].startswith("mock-")
    assert dispatched["attempts"] == 1


def test_idempotent_key_reuses_publication(enabled):
    connect(enabled)
    first = create(enabled, "same-key-40")
    second = create(enabled, "same-key-40")
    assert first["id"] == second["id"]
    with SessionLocal() as db:
        assert len(list(db.scalars(select(SocialPublication)))) == 1


def test_schedule_and_tick(enabled):
    connect(enabled)
    future = (now() + timedelta(hours=1)).isoformat()
    created = create(enabled, "scheduled-40", scheduled_at=future)
    assert created["state"] == "scheduled"
    early = enabled.post(
        f"/api/social/publications/{created['id']}/dispatch", json={}
    )
    assert early.status_code == 409 and early.json()["detail"] == "publication_not_due"

    with SessionLocal() as db:
        row = db.get(SocialPublication, created["id"])
        row.scheduled_at = now() - timedelta(minutes=1)
        db.commit()
    with SessionLocal() as db:
        assert service.tick(db)["dispatched"] == 1
    assert enabled.get(f"/api/social/publications/{created['id']}").json()["state"] == "simulated_published"


def test_cancel_blocks_dispatch(enabled):
    connect(enabled)
    created = create(enabled, "cancel-40")
    cancelled = enabled.post(
        f"/api/social/publications/{created['id']}/cancel", json={}
    ).json()
    assert cancelled["state"] == "cancelled"
    again = enabled.post(f"/api/social/publications/{created['id']}/dispatch", json={})
    assert again.status_code == 409


def test_reconciliation_never_allows_resend(enabled):
    connect(enabled)
    created = create(enabled, "reconcile-40")
    before = enabled.post(
        f"/api/social/publications/{created['id']}/reconcile", json={}
    ).json()
    assert before["confirmed_mock"] is False and before["resend_allowed"] is False
    enabled.post(f"/api/social/publications/{created['id']}/dispatch", json={})
    after = enabled.post(
        f"/api/social/publications/{created['id']}/reconcile", json={}
    ).json()
    assert after["confirmed_mock"] is True and after["resend_allowed"] is False


def test_expired_connection_is_reported_and_blocks_publication(enabled):
    connect(enabled)
    with SessionLocal() as db:
        row = db.scalar(select(SocialConnection))
        row.expires_at = now() - timedelta(minutes=1)
        db.commit()
    listed = {
        item["platform"]: item
        for item in enabled.get("/api/social/connections").json()["connections"]
    }
    assert listed["instagram"]["status"] == "expired"
    response = enabled.post("/api/social/publications", json=publication())
    assert response.status_code == 409
    assert response.json()["detail"] == "connection_required"


def test_viewer_cannot_connect_or_publish(enabled):
    with SessionLocal() as db:
        db.scalar(select(User)).role = "viewer"
        db.commit()
    assert enabled.post("/api/social/connections/instagram/begin", json={}).status_code == 403
    assert enabled.post("/api/social/publications", json=publication()).status_code == 403
