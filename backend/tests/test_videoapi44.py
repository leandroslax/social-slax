"""Phase 4.4: real-cost accounting, human review and per-generation budget cap."""

from pathlib import Path

import pytest
from sqlalchemy import select

from app.config import settings
from app.db import SessionLocal
from app.models import Audit
from app.videoapi import service
from test_videoapi39 import create, enabled, payload  # noqa: F401


def ready(client, key, provider="simulated-generic", **extra):
    identifier = create(client, key, provider, **extra)["id"]
    client.post(f"/api/videoapi/generations/{identifier}/poll", json={})
    body = client.post(f"/api/videoapi/generations/{identifier}/poll", json={}).json()
    assert body["status"] == "ready"
    return body


def test_generation_cap_blocks_over_budget(enabled, monkeypatch):  # noqa: F811
    assert settings().videoapi_max_generation_micro_usd == 5_000_000
    monkeypatch.setattr(settings(), "videoapi_max_generation_micro_usd", 100_000)
    response = enabled.post(
        "/api/videoapi/generations",
        json=payload("cap-limit-44", "simulated-costly", duration=15),
    )
    assert response.status_code == 409
    assert response.json()["detail"] == "generation_budget_exceeded"


def test_ready_generation_is_stored_as_metadata(enabled, tmp_path):  # noqa: F811
    body = ready(enabled, "store-44")
    stored = Path(body["result"]["stored"])
    assert stored.exists()
    text = stored.read_text()
    assert '"published": false' in text
    assert "human_approval_required" in text


def test_review_requires_ready_and_notes(enabled):  # noqa: F811
    identifier = create(enabled, "review-pending-44")["id"]
    early = enabled.post(
        f"/api/videoapi/generations/{identifier}/review",
        json={"action": "approve", "notes": "Revisão sintética antes de ficar pronta."},
    )
    assert early.status_code == 409
    assert early.json()["detail"] == "generation_not_ready"

    body = ready(enabled, "review-short-44")
    short = enabled.post(
        f"/api/videoapi/generations/{body['id']}/review",
        json={"action": "approve", "notes": "curto"},
    )
    assert short.status_code == 422


def test_human_approval_enables_publication_flag(enabled):  # noqa: F811
    body = ready(enabled, "approve-44")
    assert body["publication_allowed"] is False
    approved = enabled.post(
        f"/api/videoapi/generations/{body['id']}/review",
        json={
            "action": "approve",
            "notes": "Aprovação humana sintética do vídeo para o piloto.",
        },
    ).json()
    assert approved["review_state"] == "approved"
    assert approved["publication_allowed"] is True
    assert approved["publish_enabled"] is False

    rejected = ready(enabled, "reject-44")
    out = enabled.post(
        f"/api/videoapi/generations/{rejected['id']}/review",
        json={"action": "reject", "notes": "Rejeição humana sintética para o teste."},
    ).json()
    assert out["review_state"] == "rejected"
    assert out["publication_allowed"] is False


def test_actual_cost_is_recorded_with_audit(enabled):  # noqa: F811
    body = ready(enabled, "cost-rec-44")
    assert body["actual_micro_usd"] is None
    recorded = enabled.post(
        f"/api/videoapi/generations/{body['id']}/cost",
        json={"actual_micro_usd": 123456, "source": "provider_reported"},
    ).json()
    assert recorded["actual_micro_usd"] == 123456
    assert recorded["cost_source"] == "provider_reported"
    with SessionLocal() as db:
        actions = {row.action for row in db.scalars(select(Audit))}
    assert "videoapi.cost_recorded" in actions


def test_cost_source_is_validated(enabled):  # noqa: F811
    body = ready(enabled, "cost-source-44")
    response = enabled.post(
        f"/api/videoapi/generations/{body['id']}/cost",
        json={"actual_micro_usd": 1000, "source": "invented"},
    )
    assert response.status_code == 422
