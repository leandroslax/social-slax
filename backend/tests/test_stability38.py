"""Phase38 safety policy and failure fixtures. No real news, TTS, Qwen or Meta."""

from datetime import timedelta
from threading import Event
from concurrent.futures import ThreadPoolExecutor
import pytest
from sqlalchemy import select, func
from app.db import SessionLocal
from app.models import now, User
from app import security
from app.automation37 import service as flow
from app.automation37.models import Run37, Decision37
from app.automation37.execution38 import checkpoint
from app.production35.models import ScriptVersion35, DemoJob35
from app.intelligence.models import ResearchJob, Source, Article
from app.intelligence import tasks
from app.production35.design38 import wrap, glyph_units
from test_automation37 import enabled, create, prepare_video, clock  # noqa: F401


@pytest.mark.parametrize(
    "action,alteration",
    [("reject", "source"), ("request_changes", "file"), ("reject", "rights")],
)
def test_negative_review_remains_available_for_invalidated_video(
    enabled, monkeypatch, action, alteration
):
    identifier, jobid = prepare_video(enabled, monkeypatch)
    with SessionLocal() as db:
        run = db.get(Run37, identifier)
        sid = run.script_id
        job = db.get(DemoJob35, jobid)
        if alteration == "source":
            db.scalar(select(Article)).content_hash = "c" * 64
        elif alteration == "rights":
            job.output = {**job.output, "rights": "revoked"}
        else:
            flow.av.file_for(job).write_bytes(b"corrupt negative fixture")
        db.commit()
    assert (
        enabled.get(f"/api/automation37/bindings/{sid}?job_id={jobid}").status_code
        == 409
    )
    binding = enabled.get(
        f"/api/automation37/bindings/{sid}?job_id={jobid}&action={action}"
    )
    assert binding.status_code == 200
    payload = {
        "stage": "video",
        "script_id": sid,
        "job_id": jobid,
        "action": action,
        "binding": binding.json()["video"],
        "notes": "SYNTHETIC negative review fixture; no real media approval.",
    }
    assert enabled.post("/api/automation37/decisions", json=payload).status_code == 200
    with SessionLocal() as db:
        run = flow.advance(db, identifier, clock(8))
        assert run.state == ("rejected" if action == "reject" else "changes_requested")
        assert db.get(DemoJob35, jobid).state == run.state
        assert not flow.serialize(run)["published"]


def test_rejection_binding_can_never_approve(enabled, monkeypatch):
    identifier, jobid = prepare_video(enabled, monkeypatch)
    with SessionLocal() as db:
        sid = db.get(Run37, identifier).script_id
    b = enabled.get(
        f"/api/automation37/bindings/{sid}?job_id={jobid}&action=reject"
    ).json()["video"]
    assert (
        enabled.post(
            "/api/automation37/decisions",
            json={
                "stage": "video",
                "script_id": sid,
                "job_id": jobid,
                "action": "approve",
                "watched": True,
                "binding": b,
                "notes": "Negative binding cannot grant approval even to a fixture.",
            },
        ).status_code
        == 409
    )


def test_old_deadline_authorization_visible_but_ineffective(enabled, monkeypatch):
    identifier, _ = prepare_video(enabled, monkeypatch, auto=True)
    status = enabled.get("/api/automation37/status").json()
    assert (
        not status["deadline_authorized"]
        and status["historical_deadline_authorization_ignored"]
    )
    for moment in (clock(7), clock(8)):
        with SessionLocal() as db:
            item = flow.advance(db, identifier, moment)
            assert (
                item.state == "blocked"
                and item.events[-1]["code"]
                == "human_video_approval_required_after_deadline"
            )


def test_collection_crash_recovery_fences_old_job_and_owned_lock(enabled, monkeypatch):
    identifier = create(enabled)
    with SessionLocal() as db:
        p = flow.policy(db)
        p.collect_enabled = True
        run = db.get(Run37, identifier)
        run.coordinator_lease = 4
        run.coordinator_lease_until = now() - timedelta(seconds=1)
        run.collection_attempts = 1
        old = ResearchJob(
            kind="collect",
            actor_id=run.actor_id,
            state="running",
            details={
                "automation_run_id": run.id,
                "collection_lock_token": "owned-fixture-token",
            },
        )
        db.add(old)
        db.flush()
        run.research_job_id = old.id
        oldid = old.id
        db.commit()
    security.cache.set("radar:collect-lock", "owned-fixture-token", ex=600)

    def collect(identifier, checkpoint=lambda: None):
        checkpoint()
        assert security.cache.get("radar:collect-lock") is None
        with SessionLocal() as db:
            db.get(ResearchJob, identifier).state = "succeeded"
            db.commit()

    monkeypatch.setattr(tasks, "collect", collect)
    assert flow.execute(identifier)["state"] == "awaiting_script_review"
    with SessionLocal() as db:
        run = db.get(Run37, identifier)
        assert run.research_job_id != oldid and run.collection_attempts == 2
        assert db.get(ResearchJob, oldid).state == "cancelled"
        assert run.coordinator_lease_until is None
    with pytest.raises(Exception, match="lease_lost"):
        checkpoint(identifier, 4)


def test_collection_recovery_never_unlocks_unrelated_owner(enabled, monkeypatch):
    identifier = create(enabled)
    with SessionLocal() as db:
        flow.policy(db).collect_enabled = True
        run = db.get(Run37, identifier)
        old = ResearchJob(
            kind="collect",
            actor_id=run.actor_id,
            state="queued",
            details={"automation_run_id": run.id, "collection_lock_token": "old-owner"},
        )
        db.add(old)
        db.flush()
        run.research_job_id = old.id
        db.commit()
    security.cache.set("radar:collect-lock", "another-owner", ex=600)

    def collect(identifier, checkpoint=lambda: None):
        checkpoint()
        assert security.cache.get("radar:collect-lock") == b"another-owner"
        with SessionLocal() as db:
            db.get(ResearchJob, identifier).state = "failed"
            db.commit()

    monkeypatch.setattr(tasks, "collect", collect)
    flow.execute(identifier)
    assert security.cache.get("radar:collect-lock") == b"another-owner"


def test_coordinator_lease_prevents_parallel_collection(enabled, monkeypatch):
    identifier = create(enabled)
    with SessionLocal() as db:
        flow.policy(db).collect_enabled = True
        db.commit()
    entered = Event()
    release = Event()
    calls = []

    def collect(identifier, checkpoint=lambda: None):
        calls.append(identifier)
        entered.set()
        assert release.wait(5)
        checkpoint()
        with SessionLocal() as db:
            db.get(ResearchJob, identifier).state = "succeeded"
            db.commit()

    monkeypatch.setattr(tasks, "collect", collect)
    with ThreadPoolExecutor(max_workers=2) as pool:
        future = pool.submit(flow.execute, identifier)
        assert entered.wait(3)
        other = pool.submit(flow.execute, identifier).result(timeout=3)
        assert other["dispatch"] == "coordinator_already_leased"
        release.set()
        assert future.result(timeout=5)["state"] == "awaiting_script_review"
    assert len(calls) == 1


def test_bounded_collection_recovery_and_cancel_fencing(enabled, monkeypatch):
    identifier = create(enabled)
    with SessionLocal() as db:
        flow.policy(db).collect_enabled = True
        db.commit()
    calls = []

    def fail(identifier, checkpoint=lambda: None):
        checkpoint()
        calls.append(identifier)
        with SessionLocal() as db:
            db.get(ResearchJob, identifier).state = "failed"
            db.commit()

    monkeypatch.setattr(tasks, "collect", fail)
    for _ in range(4):
        flow.execute(identifier)
    assert len(calls) == 3
    with SessionLocal() as db:
        run = db.get(Run37, identifier)
        lease = run.coordinator_lease
        assert run.events[-1]["code"] == "collection_recovery_limit"
    assert (
        enabled.post(f"/api/automation37/runs/{identifier}/cancel", json={}).status_code
        == 200
    )
    with pytest.raises(Exception, match="lease_lost"):
        checkpoint(identifier, lease)


def test_broker_outage_leaves_run_durable_and_no_publication(enabled, monkeypatch):
    from kombu.exceptions import OperationalError

    identifier = create(enabled)

    def unavailable(_):
        raise OperationalError("synthetic broker unavailable")

    monkeypatch.setattr(flow, "dispatch", unavailable)
    result = flow.tick()
    assert result["errors"] == 1 and not result["published"]
    with SessionLocal() as db:
        assert db.get(Run37, identifier).state == "queued"


def test_collector_duplicate_does_not_fail_running_job(enabled):
    with SessionLocal() as db:
        job = ResearchJob(kind="collect", state="running")
        db.add(job)
        db.commit()
        identifier = job.id
    security.cache.set("radar:collect-lock", "existing-owner", ex=600)
    tasks.collect(identifier)
    with SessionLocal() as db:
        assert db.get(ResearchJob, identifier).state == "running"


@pytest.mark.parametrize(
    "text",
    [
        "WWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWWW",
        "Informação jornalística com acentos e opinião atribuída.",
        "字" * 70,
    ],
)
def test_news_layout_wrap_keeps_conservative_safe_width(text):
    result = wrap(text, 68, 870, max_lines=4)
    assert 1 <= len(result.splitlines()) <= 4
    assert all(sum(map(glyph_units, line)) * 68 <= 870 for line in result.splitlines())


def test_run_details_include_script_sources_and_review_reasons(enabled):
    identifier = create(enabled)
    with SessionLocal() as db:
        run = flow.advance(db, identifier)
        sid = run.script_id
    b = enabled.get(f"/api/automation37/bindings/{sid}?action=request_changes").json()[
        "script"
    ]
    notes = "SYNTHETIC review reason: correct attribution before rendering."
    assert (
        enabled.post(
            "/api/automation37/decisions",
            json={
                "stage": "script",
                "action": "request_changes",
                "script_id": sid,
                "binding": b,
                "notes": notes,
            },
        ).status_code
        == 200
    )
    run = enabled.get("/api/automation37/runs").json()[0]
    assert run["script"]["sections"] and run["script"]["sources"]
    assert run["reviews"][0]["notes"] == notes and not run["preview_available"]


@pytest.mark.parametrize(
    "text,expected",
    [
        (
            "Uma frase completa com contexto e evidência. " + "x" * 200,
            "Uma frase completa com contexto e evidência.",
        ),
        ("Uma afirmação curta da fonte.", "Uma afirmação curta da fonte."),
    ],
)
def test_automatic_excerpt_keeps_complete_span(text, expected):
    assert flow.grounded_excerpt(text) == expected and expected in text


def test_automatic_excerpt_rejects_arbitrary_sentence_cut():
    with pytest.raises(Exception, match="complete_grounded_excerpt_required"):
        flow.grounded_excerpt("Uma frase longa sem pontuação " + "contexto " * 40)


def test_collector_cancel_after_fetch_cannot_ingest_or_overwrite_cancelled(
    enabled, monkeypatch
):
    from types import SimpleNamespace

    with SessionLocal() as db:
        source = db.scalar(select(Source))
        if not source:
            source = Source(
                name="SYNTHETIC cancel feed",
                feed_url="https://cancel.example.invalid/rss",
                publisher_group="Synthetic",
                region="SC",
                rights_notes="Original test fixture",
                enabled=True,
            )
            db.add(source)
        else:
            source.enabled = True
        job = ResearchJob(kind="collect", state="queued")
        db.add(job)
        db.commit()
        identifier = job.id
    monkeypatch.setattr(tasks, "robots_policy", lambda url: 0)

    def fetch(*args, **kwargs):
        with SessionLocal() as db:
            db.get(ResearchJob, identifier).state = "cancelled"
            db.commit()
        return SimpleNamespace(
            status=200,
            headers={},
            body=b'<rss version="2.0"><channel><item><title>Synthetic must not ingest</title><link>https://cancel.example.invalid/item</link><description>Original synthetic cancellation fixture.</description></item></channel></rss>',
        )

    monkeypatch.setattr(tasks, "fetch", fetch)
    tasks.collect(identifier)
    with SessionLocal() as db:
        assert db.get(ResearchJob, identifier).state == "cancelled"
        assert db.scalar(select(func.count()).select_from(Article)) == 0
    assert security.cache.get("radar:collect-lock") is None
