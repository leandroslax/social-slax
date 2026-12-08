"""Synthetic-only tests for grounding, authorization, jobs, recovery and media quality."""

from datetime import timedelta
import hashlib
import json
import httpx
import pytest
from sqlalchemy import select, func
from app.config import settings
from app.db import SessionLocal
from app.models import User, now
from app.intelligence.models import Source, Trend, Article
from app.intelligence.service import fingerprint, evidence
from app.studio.models import Production
from app.production35 import service, router, render
from app.production35.scripts import proposal, selection, ProductionError
from app.production35.providers import PaidAdapter
from app.production35.models import DemoJob35


@pytest.fixture
def enabled(admin, monkeypatch, tmp_path):
    monkeypatch.setattr(settings(), "av35_enabled", True)
    monkeypatch.setattr(settings(), "av35_root", str(tmp_path / "media35"))
    monkeypatch.setattr(router, "dispatch", lambda item: None)
    return admin


def demo(client, key="fixture-demo-key", **extra):
    response = client.post(
        "/api/production35/demos",
        json={"key": key, "authorize_local_tts": True, **extra},
    )
    assert response.status_code == 202, response.text
    return response.json()["id"]


def fake_render(content, identifier, *args):
    path = render.root() / identifier
    path.mkdir()
    video = path / "preview.mp4"
    video.write_bytes(b"EXPLICIT UI/UNIT FIXTURE NOT REAL MEDIA")
    return {
        "file": identifier + "/preview.mp4",
        "sha256": hashlib.sha256(video.read_bytes()).hexdigest(),
        "synthetic_media": True,
        "real_video_file_created": False,
        "paid_calls": 0,
        "human_approval": False,
        "publish_enabled": False,
    }


def verified_production():
    with SessionLocal() as db:
        user = db.scalar(select(User))
        s = Source(
            name="Synthetic verified fixture",
            feed_url="https://example.invalid/feed",
            publisher_group="Fixture",
            region="SC",
            rights_notes="Synthetic only",
        )
        t = Trend(
            title="Synthetic source title",
            category="Geral",
            region="SC",
            verification="confirmed",
            reviewed_by=user.id,
        )
        db.add_all([s, t])
        db.flush()
        a = Article(
            source_id=s.id,
            trend_id=t.id,
            url="https://example.invalid/article",
            title="Synthetic source title",
            excerpt="O laboratório apresentou uma demonstração técnica com gráficos originais.",
            content_hash="a" * 64,
        )
        db.add(a)
        db.flush()
        f = fingerprint(evidence(db, t.id))
        t.review_fingerprint = f
        p = Production(
            trend_id=t.id,
            created_by=user.id,
            source_fingerprint=f,
            source_snapshot=[
                {
                    "id": a.id,
                    "title": a.title,
                    "excerpt": a.excerpt,
                    "url": a.url,
                    "source": s.name,
                }
            ],
        )
        db.add(p)
        db.commit()
        return p.id, a.id, a.excerpt, t.id


@pytest.mark.parametrize(
    "tone", ["informativo", "investigativo", "explicativo", "entretenimento"]
)
def test_tones_grounded_script_and_versions(enabled, tone):
    p, a, text, t = verified_production()
    data = {
        "production_id": p,
        "tone": tone,
        "duration": 30,
        "claims": [{"id": "c1", "text": text, "kind": "fact", "evidence_id": a}],
    }
    first = enabled.post("/api/production35/scripts", json=data)
    assert first.status_code == 201, first.text
    content = first.json()["content"]
    assert content["tone"] == tone and content["sources"][0]["id"] == a
    assert (
        content["sections"][0]["role"] == "hook"
        and content["sections"][-1]["role"] == "closing"
    )
    assert content["human_review_required"] and not content["semantic_truth_guaranteed"]
    assert enabled.post("/api/production35/scripts", json=data).json()["revision"] == 2
    with SessionLocal() as db:
        db.get(Trend, t).verification = "unverified"
        db.commit()
    assert enabled.post("/api/production35/scripts", json=data).status_code == 409


@pytest.mark.parametrize("kind", ["allegation", "opinion"])
def test_types_are_attributed_not_asserted_as_fact(kind):
    text = "A fonte alega que o resultado ainda depende de revisão."
    content = proposal(
        [{"id": "c1", "text": text, "kind": kind, "evidence_id": "s1"}],
        [
            {
                "id": "s1",
                "excerpt": text,
                "url": "https://example.invalid",
                "source": "fixture",
            }
        ],
        "investigativo",
        30,
        "Fixture title",
    )
    assert content["sections"][1]["kind"] == kind
    assert ("Alegação" if kind == "allegation" else "Opinião") in content["sections"][
        1
    ]["text"]


@pytest.mark.parametrize(
    "text",
    [
        "Invented quote outside any excerpt.",
        "A fonte alega que o resultado ainda depende de revisão.",
        'O autor disse "uma frase".',
    ],
)
def test_unknown_speculative_or_quoted_fact_rejected(text):
    source = 'A fonte alega que o resultado ainda depende de revisão. O autor disse "uma frase".'
    with pytest.raises(ProductionError):
        proposal(
            [{"id": "c1", "text": text, "kind": "fact", "evidence_id": "s1"}],
            [{"id": "s1", "excerpt": source, "url": "https://example.invalid"}],
            "informativo",
            30,
            "title",
        )


@pytest.mark.parametrize(
    "body",
    [
        {"claim_ids": ["unknown"]},
        {"claim_ids": ["c1", "c1"]},
        {"claim_ids": ["c1"], "invented_quote": "fabrication"},
        {},
    ],
)
def test_qwen_invalid_ids_or_generated_text_rejected(enabled, monkeypatch, body):
    monkeypatch.setattr(settings(), "av_qwen_enabled", True)

    def handle(r):
        return httpx.Response(
            200,
            json={"data": [{"id": "existing-local-qwen"}]}
            if r.url.path.endswith("/models")
            else {"choices": [{"message": {"content": json.dumps(body)}}]},
        )

    with pytest.raises(ProductionError):
        selection(
            [
                {
                    "id": "c1",
                    "text": "Exact source span",
                    "kind": "fact",
                    "evidence_id": "s1",
                }
            ],
            "informativo",
            httpx.MockTransport(handle),
        )


def test_qwen_mock_contract_timeout_and_real_gate(enabled, monkeypatch):
    claims = [
        {"id": "c1", "text": "Exact source text", "kind": "fact", "evidence_id": "s1"}
    ]
    monkeypatch.setattr(settings(), "av_qwen_enabled", False)
    monkeypatch.setattr(settings(), "av_qwen_real_authorized", False)
    with pytest.raises(ProductionError, match="not_authorized"):
        selection(claims, "informativo")
    seen = []

    def handle(r):
        seen.append(r)
        return httpx.Response(
            200,
            json={"data": [{"id": "local-model-existing"}]}
            if r.url.path.endswith("/models")
            else {
                "choices": [{"message": {"content": '{"claim_ids":["c1"]}'}}],
                "usage": {"prompt_tokens": 50, "completion_tokens": 10},
            },
        )

    order, metrics = selection(claims, "explicativo", httpx.MockTransport(handle))
    assert order == ["c1"] and metrics["mock"] and metrics["prompt_tokens"] == 50
    assert json.loads(seen[1].content)["max_tokens"] <= 256

    def timeout(r):
        raise httpx.ReadTimeout("fixture only")

    with pytest.raises(ProductionError):
        selection(claims, "informativo", httpx.MockTransport(timeout))
    with pytest.raises(ProductionError, match="mock_transport_required"):
        selection(claims, "informativo", httpx.HTTPTransport())


@pytest.mark.parametrize("name", ["openai", "image-generation", "video-generation"])
def test_paid_provider_cannot_be_enabled_by_flag(name):
    with pytest.raises(ProductionError, match="not_enabled"):
        PaidAdapter(name).generate(authorized=True, paid_enabled=True)


def test_permission_csrf_environment_and_explicit_tts(enabled, monkeypatch):
    assert (
        enabled.post(
            "/api/production35/demos", json={"key": "fixture-no-consent"}
        ).status_code
        == 409
    )
    assert (
        enabled.post(
            "/api/production35/demos",
            json={"key": "fixture-good-consent", "authorize_local_tts": True},
            headers={"Origin": "https://evil.invalid"},
        ).status_code
        == 403
    )
    monkeypatch.setattr(settings(), "environment", "production")
    assert (
        enabled.post(
            "/api/production35/demos",
            json={"key": "fixture-disabled", "authorize_local_tts": True},
        ).status_code
        == 409
    )
    monkeypatch.setattr(settings(), "environment", "test")
    with SessionLocal() as db:
        db.scalar(select(User)).role = "viewer"
        db.commit()
    assert (
        enabled.post(
            "/api/production35/demos",
            json={"key": "fixture-viewer", "authorize_local_tts": True},
        ).status_code
        == 403
    )
    enabled.cookies.clear()
    assert enabled.get("/api/production35/status").status_code == 401


def test_idempotency_claim_once_cancel_and_recovery(enabled):
    identifier = demo(enabled)
    assert demo(enabled) == identifier
    assert (
        enabled.post(
            "/api/production35/demos",
            json={
                "key": "fixture-demo-key",
                "duration": 30,
                "authorize_local_tts": True,
            },
        ).status_code
        == 409
    )
    with SessionLocal() as db:
        lease = service.claim(db, identifier)
        assert lease
    with SessionLocal() as db:
        assert service.claim(db, identifier) is None
    assert (
        enabled.post(
            "/api/production35/jobs/" + identifier + "/cancel", json={}
        ).json()["state"]
        == "cancelled"
    )
    assert service.execute(identifier)["state"] == "not_claimed"
    other = demo(enabled, "fixture-recovery-key")
    with SessionLocal() as db:
        old = service.claim(db, other)
        row = db.get(DemoJob35, other)
        row.heartbeat_at = now() - timedelta(minutes=5)
        db.commit()
    recovered = enabled.post("/api/production35/jobs/" + other + "/recover", json={})
    assert recovered.status_code == 200
    with SessionLocal() as db:
        new = service.claim(db, other)
        assert new[1] > old[1]


def test_preview_integrity_human_review_and_no_auto_approval(enabled, monkeypatch):
    identifier = demo(enabled)
    monkeypatch.setattr(render, "render", fake_render)
    assert service.execute(identifier)["state"] == "awaiting_review"
    row = enabled.get("/api/production35/jobs").json()[0]
    assert not row["output"]["human_approval"] and not row["publish_enabled"]
    url = "/api/production35/jobs/" + identifier
    assert enabled.get(url + "/preview").status_code == 200
    wrong = enabled.post(
        url + "/review",
        json={
            "action": "approve_demo",
            "watched": True,
            "sha256": "0" * 64,
            "notes": "Synthetic human review only; not publication.",
        },
    )
    assert wrong.status_code == 409
    result = enabled.post(
        url + "/review",
        json={
            "action": "approve_demo",
            "watched": True,
            "sha256": row["output"]["sha256"],
            "notes": "Synthetic human review only; no actual publication.",
        },
    )
    assert result.status_code == 200 and result.json()["state"] == "demo_approved"
    assert not result.json()["publish_enabled"]
    with SessionLocal() as db:
        item = db.get(DemoJob35, identifier)
        service.file_for(item).write_bytes(b"altered")
    assert enabled.get(url + "/preview").status_code == 409


def test_failure_redacted_and_retry_has_cap(enabled, monkeypatch):
    identifier = demo(enabled)

    def fail(*a):
        raise RuntimeError("private upstream detail not for UI")

    monkeypatch.setattr(render, "render", fail)
    assert service.execute(identifier)["error"] == "demo_processing_failed"
    row = enabled.get("/api/production35/jobs").json()[0]
    assert row["error"] == "demo_processing_failed" and "private" not in str(row)
    with SessionLocal() as db:
        db.get(DemoJob35, identifier).attempts = 3
        db.commit()
    assert (
        enabled.post(
            "/api/production35/jobs/" + identifier + "/recover", json={}
        ).status_code
        == 409
    )


def test_caption_cues_within_measured_speech_and_authorization(tmp_path):
    cues = render.measured_cues(
        "Uma frase sintética com palavras para medir legendas.", 5, 2, 4
    )
    assert (
        cues[0]["start"] == 5
        and cues[-1]["end"] == 7
        and all(c["start"] < c["end"] for c in cues)
    )
    with pytest.raises(ProductionError):
        render.LocalTTS().synthesize("Texto sintético.", tmp_path, False)


def test_invalid_media_file_and_path_never_accepted(enabled):
    identifier = demo(enabled)
    with SessionLocal() as db:
        item = db.get(DemoJob35, identifier)
        item.output = {"file": "../../secret", "sha256": "0" * 64}
        with pytest.raises(ProductionError):
            service.file_for(item)


def test_child_cancel_and_timeout_kill_own_process(tmp_path):
    import sys
    import time

    started = time.monotonic()

    def cancel():
        raise ProductionError("job_cancelled_or_lease_lost")

    with pytest.raises(ProductionError, match="cancelled"):
        render.run(
            [sys.executable, "-c", "import time;time.sleep(10)"], tmp_path, 5, cancel
        )
    assert time.monotonic() - started < 3
    with pytest.raises(ProductionError, match="timeout"):
        render.run([sys.executable, "-c", "import time;time.sleep(10)"], tmp_path, 0.1)


def test_sqlite_concurrent_admission_unique_key(enabled):
    from concurrent.futures import ThreadPoolExecutor
    from app.production35.contracts import DemoRequest

    with SessionLocal() as db:
        actor_id = db.scalar(select(User)).id

    def enqueue(_):
        with SessionLocal() as db:
            return service.create_demo(
                db,
                db.get(User, actor_id),
                DemoRequest(key="same-concurrent-fixture", authorize_local_tts=True),
            ).id

    with ThreadPoolExecutor(max_workers=4) as pool:
        ids = list(pool.map(enqueue, range(4)))
    assert len(set(ids)) == 1
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(DemoJob35)) == 1


def test_expired_lease_fenced_before_reclaim(enabled):
    identifier = demo(enabled)
    with SessionLocal() as db:
        first = service.claim(db, identifier)
        db.get(DemoJob35, identifier).heartbeat_at = now() - timedelta(minutes=5)
        db.commit()
    with SessionLocal() as db:
        second = service.claim(db, identifier)
        assert second[1] > first[1]


def test_automatic_recovery_is_bounded_and_gated(enabled, monkeypatch):
    identifier = demo(enabled)
    with SessionLocal() as db:
        service.claim(db, identifier)
        db.get(DemoJob35, identifier).heartbeat_at = now() - timedelta(minutes=5)
        db.commit()
    sent = []
    monkeypatch.setattr(service, "dispatch_recovery", sent.append)
    assert service.maintenance()["requeued"] == 1 and sent == [identifier]
    assert service.maintenance()["requeued"] == 0
    with SessionLocal() as db:
        item = db.get(DemoJob35, identifier)
        item.state = "running"
        item.attempts = 3
        item.heartbeat_at = now() - timedelta(minutes=5)
        db.commit()
    assert service.maintenance()["requeued"] == 0
    with SessionLocal() as db:
        assert db.get(DemoJob35, identifier).state == "failed"
    monkeypatch.setattr(settings(), "environment", "production")
    assert service.maintenance()["state"] == "disabled"


def test_revoked_actor_cannot_start_render(enabled):
    identifier = demo(enabled)
    with SessionLocal() as db:
        db.scalar(select(User)).active = False
        db.commit()
    assert service.execute(identifier)["state"] == "not_claimed"
    with SessionLocal() as db:
        assert db.get(DemoJob35, identifier).state == "cancelled"
