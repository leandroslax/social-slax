"""Phase 3.9 fixtures: simulated providers only. No network, no credential, no charge."""

import pytest
from sqlalchemy import func, select

from app.config import settings
from app.db import SessionLocal
from app.models import Audit, User
from app.videoapi import providers, service
from app.videoapi.models import VideoAPIGeneration


@pytest.fixture
def enabled(admin, monkeypatch, tmp_path):
    monkeypatch.setattr(settings(), "videoapi_enabled", True)
    monkeypatch.setattr(settings(), "videoapi_daily_limit", 3)
    monkeypatch.setattr(settings(), "videoapi_monthly_budget_micro_usd", 0)
    monkeypatch.setattr(settings(), "videoapi_max_attempts", 3)
    monkeypatch.setattr(settings(), "videoapi_root", str(tmp_path / "videoapi"))
    return admin


def payload(key="videoapi-fixture-39", provider="simulated-generic", **extra):
    return {
        "key": key,
        "provider": provider,
        "prompt": "Plano sintético de cidade ao amanhecer, sem texto e sem marca.",
        "duration": 15,
        "aspect": "9:16",
        "rights": "synthetic",
        **extra,
    }


def create(client, key="videoapi-fixture-39", provider="simulated-generic", **extra):
    response = client.post(
        "/api/videoapi/generations",
        json=payload(key, provider, **extra),
    )
    assert response.status_code == 202, response.text
    return response.json()


def force_failure(monkeypatch):
    monkeypatch.setattr(
        providers.SimulatedProvider,
        "poll",
        lambda self, row, mode="ok": {"status": "failed", "code": "provider_failed"},
    )


def test_disabled_by_default_and_in_production(admin, monkeypatch):
    assert admin.get("/api/videoapi/status").json()["enabled"] is False
    response = admin.post("/api/videoapi/generations", json=payload())
    assert response.status_code == 409 and response.json()["detail"] == "videoapi_disabled"

    monkeypatch.setattr(settings(), "videoapi_enabled", True)
    monkeypatch.setattr(settings(), "environment", "production")
    response = admin.post("/api/videoapi/generations", json=payload())
    assert response.status_code == 409 and response.json()["detail"] == "videoapi_disabled"


def test_catalog_exposes_no_real_provider(enabled):
    body = enabled.get("/api/videoapi/providers").json()
    assert body["real_calls_enabled"] is False
    names = {item["name"]: item for item in body["providers"]}
    assert names["simulated-generic"]["available"] is True
    assert names["veo"]["available"] is False
    assert names["veo"]["real_calls_enabled"] is False
    assert "official_documentation" in names["veo"]["reason"]
    assert all(item["credentials_required"] for item in body["providers"])


def test_create_submits_without_publishing(enabled):
    body = create(enabled)
    assert body["status"] == "submitted"
    assert body["simulated"] is True
    assert body["human_approval_required"] is True
    assert body["publish_enabled"] is False
    assert body["paid_calls"] == 0
    assert body["external_id"].startswith("sim-")
    with SessionLocal() as db:
        actions = {
            row.action
            for row in db.scalars(
                select(Audit).where(Audit.target_id == body["id"])
            )
        }
    assert {"videoapi.generation_created", "videoapi.generation_submitted"} <= actions


def test_poll_reaches_ready_with_simulated_asset(enabled):
    identifier = create(enabled)["id"]
    first = enabled.post(f"/api/videoapi/generations/{identifier}/poll", json={}).json()
    assert first["status"] in ("processing", "ready")
    second = enabled.post(f"/api/videoapi/generations/{identifier}/poll", json={}).json()
    assert second["status"] == "ready"
    assert second["result"]["asset"]["kind"] == "simulated_asset"
    assert second["result"]["asset"]["bytes"] == 0
    assert second["publish_enabled"] is False


def test_idempotent_key_reuses_generation(enabled):
    first = create(enabled, key="same-key-39")
    second = create(enabled, key="same-key-39")
    assert first["id"] == second["id"]
    with SessionLocal() as db:
        assert (
            db.scalar(select(func.count()).select_from(VideoAPIGeneration)) == 1
        )


def test_daily_limit_is_enforced(enabled, monkeypatch):
    monkeypatch.setattr(settings(), "videoapi_daily_limit", 1)
    create(enabled, key="first-limit-39")
    response = enabled.post(
        "/api/videoapi/generations", json=payload("second-limit-39")
    )
    assert response.status_code == 409
    assert response.json()["detail"] == "daily_limit_reached"


def test_unknown_and_unavailable_providers(enabled):
    unknown = enabled.post(
        "/api/videoapi/generations", json=payload("unknown-39", "invented-provider")
    )
    assert unknown.status_code == 409
    assert unknown.json()["detail"] == "unknown_provider"

    real = enabled.post("/api/videoapi/generations", json=payload("real-provider-39", "veo"))
    assert real.status_code == 409
    assert real.json()["detail"] == "provider_unavailable"


def test_duration_and_aspect_limits(enabled):
    too_long = enabled.post(
        "/api/videoapi/generations",
        json=payload("too-long-39", "simulated-runway", duration=25),
    )
    assert too_long.status_code == 409
    assert too_long.json()["detail"] == "duration_not_supported"

    wrong_aspect = enabled.post(
        "/api/videoapi/generations",
        json=payload("aspect-39", "simulated-runway", aspect="16:9"),
    )
    assert wrong_aspect.status_code == 409
    assert wrong_aspect.json()["detail"] == "aspect_not_supported"


def test_rights_rules(enabled):
    third = enabled.post(
        "/api/videoapi/generations", json=payload("third-39", rights="third_party")
    )
    assert third.status_code == 409 and third.json()["detail"] == "third_party_rights_blocked"

    licensed = enabled.post(
        "/api/videoapi/generations", json=payload("licensed-39", rights="licensed")
    )
    assert licensed.status_code == 409 and licensed.json()["detail"] == "rights_evidence_required"

    ok = create(enabled, "licensed-ok-39", rights="licensed", rights_evidence="Contrato sintético nº 39")
    assert ok["rights"] == "licensed"


def test_billable_provider_requires_budget(enabled, monkeypatch):
    blocked = enabled.post(
        "/api/videoapi/generations", json=payload("budget-39", "simulated-costly")
    )
    assert blocked.status_code == 409
    assert blocked.json()["detail"] == "provider_budget_not_authorized"

    monkeypatch.setattr(settings(), "videoapi_monthly_budget_micro_usd", 100_000)
    exceeded = enabled.post(
        "/api/videoapi/generations",
        json=payload("budget-39b", "simulated-costly", duration=15),
    )
    assert exceeded.status_code == 409
    assert exceeded.json()["detail"] == "monthly_budget_exceeded"

    monkeypatch.setattr(settings(), "videoapi_monthly_budget_micro_usd", 200_000)
    allowed = create(enabled, "budget-ok-39", "simulated-costly", duration=15)
    assert allowed["estimate_micro_usd"] == 150_000
    assert allowed["paid_calls"] == 0


def test_cancel_blocks_further_polling(enabled):
    identifier = create(enabled, "cancel-39")["id"]
    cancelled = enabled.post(f"/api/videoapi/generations/{identifier}/cancel", json={}).json()
    assert cancelled["status"] == "cancelled"
    again = enabled.post(f"/api/videoapi/generations/{identifier}/poll", json={})
    assert again.status_code == 409
    assert again.json()["detail"] == "generation_not_pollable"


def test_retry_after_failure_and_limit(enabled, monkeypatch):
    identifier = create(enabled, "retry-39")["id"]
    force_failure(monkeypatch)
    assert enabled.post(f"/api/videoapi/generations/{identifier}/poll", json={}).json()["status"] == "failed"
    for attempt in (1, 2, 3):
        retried = enabled.post(f"/api/videoapi/generations/{identifier}/retry", json={})
        assert retried.status_code == 200
        assert retried.json()["attempts"] == attempt
        assert retried.json()["status"] == "submitted"
        polled = enabled.post(f"/api/videoapi/generations/{identifier}/poll", json={}).json()
        assert polled["status"] == "failed"
    blocked = enabled.post(f"/api/videoapi/generations/{identifier}/retry", json={})
    assert blocked.status_code == 409
    assert blocked.json()["detail"] == "retry_limit_reached"


def test_history_and_detail(enabled):
    create(enabled, "history-a-39")
    create(enabled, "history-b-39")
    body = enabled.get("/api/videoapi/generations").json()
    assert len(body["generations"]) == 2
    identifier = body["generations"][0]["id"]
    assert enabled.get(f"/api/videoapi/generations/{identifier}").json()["id"] == identifier
    assert enabled.get("/api/videoapi/generations/unknown-id").status_code == 404


def test_viewer_cannot_create(enabled):
    with SessionLocal() as db:
        db.scalar(select(User)).role = "viewer"
        db.commit()
    response = enabled.post(
        "/api/videoapi/generations", json=payload("viewer-39")
    )
    assert response.status_code == 403


def test_tick_processes_pending_generations(enabled):
    create(enabled, "tick-job-39")
    with SessionLocal() as db:
        result = service.tick(db)
    assert result["polled"] == 1
