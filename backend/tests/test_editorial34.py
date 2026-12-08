from datetime import timedelta
import pytest
from sqlalchemy import select, func
from app.config import settings
from app.db import SessionLocal
from app.models import User, now
from app.intelligence.models import Trend
from app.platform.models import QueueItem, QueueControl
from app.editorial.models import EditorialDispatch
from app.editorial import service
from app.instagram.provider import InstagramError


@pytest.fixture
def planner(admin, monkeypatch):
    monkeypatch.setattr(settings(), "editorial_planner_enabled", True)
    with SessionLocal() as db:
        u = db.scalar(select(User))
        db.add(
            QueueControl(id=1, paused=False, daily_limit=2, budget=0, mode="assisted")
        )
        for i, category in enumerate(["Política", "Política", "Futebol", "Skate"]):
            trend = Trend(
                title="[TEST] Trend " + str(i),
                category=category,
                region="Santa Catarina",
            )
            db.add(trend)
            db.flush()
            db.add(
                QueueItem(
                    trend_id=trend.id,
                    created_by=u.id,
                    priority=100 - i,
                    state="ready",
                    rationale={},
                )
            )
        db.commit()
    return admin


def test_daily_limit_idempotency_and_cost_gate(planner):
    for _ in range(3):
        assert planner.post("/api/editorial/tick", json={}).status_code == 200
    status = planner.get("/api/editorial/status").json()
    assert len(status["history"]) == 2 and all(
        d["state"] == "planned" for d in status["history"]
    )
    assert not status["paid_calls_enabled"] and not status["production_enabled"]
    assert all(
        not d["result"]["production_completed"] and d["result"]["paid_calls"] == 0
        for d in status["history"]
    )
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(EditorialDispatch)) == 2


def test_single_lease_and_expiration_recovery(planner):
    with SessionLocal() as db:
        first = service.claim(db)
        assert first
    with SessionLocal() as db:
        assert service.claim(db) is None
    with SessionLocal() as db:
        db.get(EditorialDispatch, first["id"]).lease_until = now() - timedelta(
            seconds=1
        )
        db.commit()
    with SessionLocal() as db:
        second = service.claim(db)
        assert second["id"] == first["id"] and second["lease"] != first["lease"]
    with SessionLocal() as db:
        with pytest.raises(InstagramError):
            service.complete(db, first["id"], first["lease"])
    with SessionLocal() as db:
        assert service.complete(db, second["id"], second["lease"])["paid_calls"] == 0


def test_pause_cancel_resume_and_stale_worker(planner):
    with SessionLocal() as db:
        lease = service.claim(db)
    url = "/api/platform/queue/" + lease["queue_id"]
    assert (
        planner.post(url, json={"priority": 100, "action": "paused"}).status_code == 200
    )
    with SessionLocal() as db:
        with pytest.raises(InstagramError):
            service.complete(db, lease["id"], lease["lease"])
    assert (
        planner.post(url, json={"priority": 99, "action": "ready"}).status_code == 200
    )
    with SessionLocal() as db:
        lease2 = service.claim(db)
        assert lease2["id"] == lease["id"]
    assert (
        planner.post(url, json={"priority": 99, "action": "cancelled"}).status_code
        == 200
    )
    assert (
        planner.post(url, json={"priority": 99, "action": "ready"}).status_code == 409
    )
    with SessionLocal() as db:
        with pytest.raises(InstagramError):
            service.complete(db, lease2["id"], lease2["lease"])


def test_schedule_reorder_and_global_pause(planner):
    with SessionLocal() as db:
        rows = list(db.scalars(select(QueueItem).order_by(QueueItem.priority.desc())))
        first, second = rows[0].id, rows[1].id
    planner.post(
        "/api/platform/queue/" + first,
        json={
            "priority": 100,
            "action": "ready",
            "scheduled_at": (now() + timedelta(days=1)).isoformat(),
        },
    )
    planner.post(
        "/api/platform/queue/" + second, json={"priority": 100, "action": "ready"}
    )
    with SessionLocal() as db:
        lease = service.claim(db)
        assert lease["queue_id"] == second
        db.get(QueueControl, 1).paused = True
        db.commit()
        assert (
            service.complete(db, lease["id"], lease["lease"])["state"] == "recoverable"
        )
    assert planner.post("/api/editorial/tick", json={}).json()["state"] == "idle"


def test_disabled_in_production_and_authorization(planner, monkeypatch):
    monkeypatch.setattr(settings(), "environment", "production")
    assert planner.post("/api/editorial/tick", json={}).status_code == 409
    monkeypatch.setattr(settings(), "environment", "test")
    with SessionLocal() as db:
        db.scalar(select(User)).role = "viewer"
        db.commit()
    assert planner.post("/api/editorial/prioritize", json={}).status_code == 403
    assert planner.post("/api/editorial/tick", json={}).status_code == 403


def test_auto_prioritize_diversifies_without_hiding_politics(admin, monkeypatch):
    monkeypatch.setattr(
        service,
        "trend_dict",
        lambda db, t, **kw: {
            "editorial_score": {"p1": 100, "p2": 99, "f": 90, "s": 80}[t.id]
        },
    )
    with SessionLocal() as db:
        for identifier, category in [
            ("p1", "Política"),
            ("p2", "Política"),
            ("f", "Futebol"),
            ("s", "Skate"),
        ]:
            db.add(
                Trend(
                    id=identifier,
                    title="TEST " + identifier,
                    category=category,
                    region="SC",
                )
            )
        db.commit()
    response = admin.post("/api/editorial/prioritize", json={})
    assert len(response.json()["added"]) == 3
    with SessionLocal() as db:
        rows = list(db.scalars(select(QueueItem).order_by(QueueItem.priority.desc())))
        assert [r.trend_id for r in rows] == ["p1", "f", "s"]
    assert admin.post("/api/editorial/prioritize", json={}).json()["added"] == []
