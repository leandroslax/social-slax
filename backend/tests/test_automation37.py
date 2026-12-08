"""Synthetic fixtures, injected Brasilia clock, no provider sockets or approvals of real media."""

from datetime import datetime, timedelta, timezone
from concurrent.futures import ThreadPoolExecutor
import pytest
from sqlalchemy import select, func
from app.config import settings
from app.db import SessionLocal
from app.models import User, Audit
from app.production35.models import ScriptVersion35, DemoJob35
from app.production35 import service as av, render
from app.automation37 import service as flow
from app.automation37.models import Run37
from app.automation37.gates import binding, video_binding, denial_binding
from test_production35 import verified_production, fake_render


@pytest.fixture
def enabled(admin, monkeypatch, tmp_path):
    monkeypatch.setattr(settings(), "av35_enabled", True)
    monkeypatch.setattr(settings(), "av35_root", str(tmp_path / "media"))
    monkeypatch.setattr(flow, "dispatch", lambda x: None)
    return admin


def today():
    """Editorial day in Brasilia, same source of truth used by the coordinator.

    Fixtures must follow the real calendar: hard-coding a date made the suite
    fail on every day after it was written.
    """
    return flow.now().astimezone(flow.TZ).date()


def clock(hour, minute=0, day=None):
    day = day or today()
    if isinstance(day, int):
        day = today().replace(day=day)
    return datetime(day.year, day.month, day.day, hour, minute, tzinfo=flow.TZ)


def create(client, key="automate-fixture-37"):
    production, *_ = verified_production()
    r = client.post(
        "/api/automation37/runs", json={"key": key, "production_id": production}
    )
    assert r.status_code == 202, r.text
    return r.json()["id"]


def configure(db, user, auto=True, paused=False):
    p = flow.policy(db)
    p.tts_authorized = True
    p.paused = paused
    p.auto_authorized_by = user.id if auto else None
    db.commit()


def script_review(db, item, action="approve"):
    script = db.get(ScriptVersion35, item.script_id)
    user = db.get(User, item.actor_id)
    flow.decide(
        db,
        user,
        script,
        "script",
        action,
        binding(db, script) if action == "approve" else denial_binding(script),
        "Synthetic editorial fixture approval, not a real news decision.",
    )


def prepare_video(client, monkeypatch, auto=True):
    identifier = create(client)
    with SessionLocal() as db:
        item = flow.advance(db, identifier, clock(2))
        assert item.state == "awaiting_script_review"
        configure(db, db.get(User, item.actor_id), auto)
        script_review(db, item)
        item = flow.advance(db, identifier, clock(3))
        jobid = item.job_id
        assert jobid

    def fake(*args):
        result = fake_render(*args)
        return result | {
            "real_video_file_created": True,
            "rights": "original_synthetic_demo_only",
            "quality": {
                "full_decode_validated": True,
                "width": 1080,
                "height": 1920,
                "video_codec": "h264",
                "audio_codec": "aac",
            },
        }

    monkeypatch.setattr(render, "render", fake)
    assert av.execute(jobid)["state"] == "awaiting_review"
    return identifier, jobid


@pytest.mark.parametrize(
    "hour,minute,state",
    [
        (6, 59, "awaiting_video_review"),
        (7, 0, "blocked"),
        (7, 1, "blocked"),
    ],
)
def test_deadline_never_creates_human_approval(
    enabled, monkeypatch, hour, minute, state
):
    identifier, jobid = prepare_video(enabled, monkeypatch)
    with SessionLocal() as db:
        result = flow.advance(db, identifier, clock(hour, minute))
        assert result.state == state
        assert db.get(DemoJob35, jobid).output["human_approval"] is False
        assert not flow.serialize(result)["published"]
        assert (
            db.scalar(
                select(func.count())
                .select_from(Audit)
                .where(Audit.action == "automation37.simulated_published")
            )
            == 0
        )
        if state == "blocked":
            assert (
                result.events[-1]["code"]
                == "human_video_approval_required_after_deadline"
            )


@pytest.mark.parametrize(
    "reason",
    [
        "paused",
        "unauthorized",
        "source_changed",
        "script_changed",
        "rights_changed",
        "video_changed",
        "admin_revoked",
    ],
)
def test_deadline_fails_closed(enabled, monkeypatch, reason):
    identifier, jobid = prepare_video(
        enabled, monkeypatch, auto=reason != "unauthorized"
    )
    with SessionLocal() as db:
        run = db.get(Run37, identifier)
        script = db.get(ScriptVersion35, run.script_id)
        job = db.get(DemoJob35, jobid)
        if reason == "paused":
            flow.policy(db).paused = True
        if reason == "script_changed":
            script.content = {**script.content, "title": "Altered"}
        if reason == "source_changed":
            from app.intelligence.models import Article

            db.scalar(select(Article)).content_hash = "b" * 64
        if reason == "rights_changed":
            job.output = {**job.output, "rights": "expired"}
        if reason == "video_changed":
            av.file_for(job).write_bytes(b"changed")
        if reason == "admin_revoked":
            db.get(User, run.actor_id).role = "editor"
        db.commit()
        item = flow.advance(db, identifier, clock(7))
        assert item.state == "blocked"
        assert not flow.serialize(item)["published"]


@pytest.mark.parametrize(
    "action,state", [("reject", "rejected"), ("request_changes", "changes_requested")]
)
def test_reject_changes_block_after_deadline_and_cancel_render(enabled, action, state):
    identifier = create(enabled)
    with SessionLocal() as db:
        run = flow.advance(db, identifier, clock(2))
        script_review(db, run, action)
        assert flow.advance(db, identifier, clock(8)).state == state
        assert not run.job_id


def test_human_approval_follows_schedule_and_pause(enabled, monkeypatch):
    identifier, jobid = prepare_video(enabled, monkeypatch, auto=False)
    with SessionLocal() as db:
        r = db.get(Run37, identifier)
        script = db.get(ScriptVersion35, r.script_id)
        job = db.get(DemoJob35, jobid)
        flow.decide(
            db,
            db.get(User, r.actor_id),
            script,
            "video",
            "approve",
            video_binding(db, script, job),
            "Synthetic fixture watched and approved; not real media approval.",
            job,
        )
        assert flow.advance(db, identifier, clock(6)).state == "scheduled"
        flow.policy(db).paused = True
        db.commit()
        assert flow.advance(db, identifier, clock(7)).state == "blocked"
        flow.policy(db).paused = False
        db.commit()
        assert flow.advance(db, identifier, clock(7)).state == "simulated_published"


def test_script_gate_direct_render_superseded_and_review_binding(enabled):
    identifier = create(enabled)
    with SessionLocal() as db:
        r = flow.advance(db, identifier, clock(2))
        s = db.get(ScriptVersion35, r.script_id)
        payload = {
            "script_id": s.id,
            "key": "direct-render37",
            "authorize_local_tts": True,
        }
        assert (
            enabled.post("/api/production35/renders", json=payload).status_code == 409
        )
        wrong = enabled.post(
            "/api/automation37/decisions",
            json={
                "stage": "script",
                "script_id": s.id,
                "action": "approve",
                "binding": "0" * 64,
                "notes": "Synthetic fixture review with stale binding.",
            },
        )
        assert wrong.status_code == 409
        script_review(db, r)
        from app.production35.contracts import ScriptRequest

        newer = av.create_script(
            db,
            db.get(User, r.actor_id),
            ScriptRequest(production_id=r.production_id, claims=s.content["claims"]),
        )
        assert newer.revision == 2
        assert flow.advance(db, r.id, clock(3)).state == "blocked"
        assert (
            enabled.post("/api/production35/renders", json=payload).status_code == 409
        )


def test_idempotency_quota_concurrency_and_cancel(enabled):
    with SessionLocal() as db:
        uid = db.scalar(select(User)).id

    def submit(_):
        with SessionLocal() as db:
            return flow.create(
                db, db.get(User, uid), "concurrent-fixture-37", moment=clock(2)
            ).id

    with ThreadPoolExecutor(max_workers=4) as pool:
        ids = list(pool.map(submit, range(4)))
    assert len(set(ids)) == 1
    assert (
        enabled.post("/api/automation37/runs/" + ids[0] + "/cancel", json={}).json()[
            "state"
        ]
        == "cancelled"
    )
    with SessionLocal() as db:
        assert flow.advance(db, ids[0], clock(8)).state == "cancelled"
        p = flow.policy(db)
        p.daily_limit = 1
        db.commit()
        with pytest.raises(Exception, match="daily_limit"):
            flow.create(db, db.get(User, uid), "second-fixture-37", moment=clock(2))


def test_scheduled_timezone_once_and_restart_recovery(enabled):
    production, *_ = verified_production()
    with SessionLocal() as db:
        user = db.scalar(select(User))
        p = flow.policy(db)
        p.enabled = True
        p.configured_by = user.id
        p.hour = 2
        p.minute = 30
        db.commit()
    assert flow.tick(clock(2, 29))["processed"] == 0
    assert flow.tick(clock(2, 30))["processed"] == 1
    assert flow.tick(clock(3))["processed"] == 1
    with SessionLocal() as db:
        rows = list(db.scalars(select(Run37)))
        assert len(rows) == 1 and rows[0].production_id == production
        assert rows[0].state == "awaiting_script_review"
        assert rows[0].day == clock(2, 30).date().isoformat()
    # UTC 02:00 is previous day 23:00 in Brasilia, not UTC's date.
    with SessionLocal() as db:
        row = flow.create(
            db,
            db.scalar(select(User)),
            "timezone-fixture-37",
            moment=datetime(2026, 11, 7, 2, tzinfo=timezone.utc),
        )
        assert row.day == "2026-11-06"


def test_auth_csrf_rbac_environment_and_policy_audit(enabled, monkeypatch):
    payload = {
        "notes": "Explicit simulation policy fixture authorization.",
        "authorize_deadline_simulation": True,
    }
    assert (
        enabled.post(
            "/api/automation37/policy",
            json=payload,
            headers={"Origin": "https://evil.invalid"},
        ).status_code
        == 403
    )
    assert enabled.post("/api/automation37/policy", json=payload).status_code == 409
    payload["authorize_deadline_simulation"] = False
    result = enabled.post("/api/automation37/policy", json=payload)
    assert result.status_code == 200 and not result.json()["deadline_authorized"]
    assert result.json()["human_video_approval_required"]
    assert enabled.post("/api/automation37/pause", json={}).json()["paused"]
    with SessionLocal() as db:
        assert db.scalar(
            select(Audit).where(Audit.action == "automation37.policy_configured")
        )
        db.scalar(select(User)).role = "viewer"
        db.commit()
    assert (
        enabled.post(
            "/api/automation37/runs", json={"key": "viewer-blocked37"}
        ).status_code
        == 403
    )
    with SessionLocal() as db:
        db.scalar(select(User)).role = "admin"
        db.commit()
    monkeypatch.setattr(settings(), "environment", "production")
    assert (
        enabled.post(
            "/api/automation37/runs", json={"key": "prod-blocked37"}
        ).status_code
        == 409
    )
    enabled.cookies.clear()
    assert enabled.get("/api/automation37/runs").status_code == 401


def test_collection_uses_existing_guarded_collector_once(enabled, monkeypatch):
    from app.intelligence import tasks
    from app.intelligence.models import ResearchJob

    identifier = create(enabled)
    with SessionLocal() as db:
        flow.policy(db).collect_enabled = True
        db.commit()
    calls = []

    def collect(identifier, checkpoint=lambda: None):
        checkpoint()
        calls.append(identifier)
        with SessionLocal() as db:
            db.get(ResearchJob, identifier).state = "succeeded"
            db.commit()

    monkeypatch.setattr(tasks, "collect", collect)
    assert flow.execute(identifier)["state"] == "awaiting_script_review"
    assert flow.execute(identifier)["state"] == "awaiting_script_review"
    assert len(calls) == 1
    with SessionLocal() as db:
        assert db.get(Run37, identifier).research_job_id == calls[0]


def test_verified_radar_can_create_pauta_without_promoting_unverified_sources(enabled):
    from app.studio.models import Production

    production, *_ = verified_production()
    with SessionLocal() as db:
        db.delete(db.get(Production, production))
        db.commit()
        user = db.scalar(select(User))
        item = flow.create(db, user, "radar-to-pauta-fixture37")
        flow.advance(db, item.id)
        assert (
            item.state == "awaiting_script_review" and item.production_id != production
        )


def test_expired_review_day_never_auto_publishes(enabled, monkeypatch):
    identifier, _ = prepare_video(enabled, monkeypatch)
    with SessionLocal() as db:
        tomorrow = today() + timedelta(days=1)
        assert flow.advance(db, identifier, clock(7, day=tomorrow)).state == "blocked"
        assert (
            db.get(Run37, identifier).events[-1]["code"]
            == "review_window_expired_regenerate"
        )


@pytest.mark.parametrize(
    "speech,duration,code", [(1, 60, "underfilled"), (40, 15, "too_dense")]
)
def test_pacing_rejects_inadequate_text_without_silent_fill(
    enabled, monkeypatch, speech, duration, code
):
    import uuid

    # This unit test exercises pacing with mocked audio and forbids any real render.
    # Disk capacity is tested separately; the host's free space must not select the branch.
    from collections import namedtuple

    Usage = namedtuple("Usage", "total used free")
    monkeypatch.setattr(
        render.shutil,
        "disk_usage",
        lambda _: Usage(8 * 1024**3, 4 * 1024**3, 4 * 1024**3),
    )

    monkeypatch.setattr(
        render.LocalTTS,
        "synthesize",
        lambda self, text, folder, authorized, checkpoint: folder / "fixture.wav",
    )
    monkeypatch.setattr(render, "probe", lambda *args: {"format": {"duration": speech}})

    def forbidden(*args):
        raise AssertionError("No FFmpeg render should start for unsuitable narration")

    monkeypatch.setattr(render, "run", forbidden)
    with pytest.raises(Exception, match=code):
        render.render(
            {"duration": duration, "sections": [{"text": "Synthetic fixture."}]},
            str(uuid.uuid4()),
            True,
        )


def test_active_pauta_dedup_and_explicit_regeneration_invalidate_old_version(enabled):
    identifier = create(enabled)
    with SessionLocal() as db:
        row = flow.advance(db, identifier)
        production = row.production_id
        script_review(db, row)
    duplicate = enabled.post(
        "/api/automation37/runs",
        json={"key": "another-key-same-pauta37", "production_id": production},
    )
    assert duplicate.status_code == 202 and duplicate.json()["id"] == identifier
    response = enabled.post(
        f"/api/automation37/runs/{identifier}/regenerate",
        json={"key": "explicit-regeneration37"},
    )
    assert response.status_code == 202 and response.json()["id"] != identifier
    new = response.json()["id"]
    assert (
        enabled.post(
            f"/api/automation37/runs/{identifier}/regenerate",
            json={"key": "explicit-regeneration37"},
        ).json()["id"]
        == new
    )
    with SessionLocal() as db:
        assert db.get(Run37, identifier).state == "cancelled"
        regenerated = flow.advance(db, new)
        assert regenerated.state == "awaiting_script_review"
        assert db.get(ScriptVersion35, regenerated.script_id).revision == 2


def test_low_disk_stops_before_synthesis_and_render(enabled, monkeypatch):
    import uuid
    from collections import namedtuple

    Usage = namedtuple("Usage", "total used free")
    monkeypatch.setattr(
        render.shutil, "disk_usage", lambda _: Usage(8 * 1024**3, 7 * 1024**3, 1024**3)
    )

    def forbidden(*args, **kwargs):
        raise AssertionError("Low disk must block before audio synthesis or FFmpeg")

    monkeypatch.setattr(render.LocalTTS, "synthesize", forbidden)
    monkeypatch.setattr(render, "run", forbidden)
    with pytest.raises(Exception, match="demo_storage_capacity"):
        render.render(
            {"duration": 15, "sections": [{"text": "Synthetic test only."}]},
            str(uuid.uuid4()),
            True,
        )
