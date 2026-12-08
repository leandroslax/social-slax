import hashlib
import json
from datetime import timedelta
import httpx
import pytest
from sqlalchemy import select, func
from app.db import SessionLocal
from app.models import now, User
from app.config import settings
from app.intelligence.models import Trend
from app.platform.models import Asset
from app.audiovisual.models import AudiovisualPlan
from app.professional.models import (
    Account,
    FinancialGrant,
    PaidOperation,
    SpendingPeriod,
    ProviderLicense,
    VideoVersion,
)
from app.professional.finance import reserve, reconcile, digest, FinanceError
from app.professional.clients import (
    LiveClient,
    ProviderRequest,
    ProviderFailure,
    alignment_cues,
    credential,
)
from app.professional.execution import submit, poll
from app.professional.render import subtitles, RenderError
from test_studio import studio as studio  # noqa: F401
from test_audiovisual import prepared as base_prepared  # noqa: F401


@pytest.fixture
def prepared(request):
    return request.getfixturevalue("base_prepared")


@pytest.fixture
def financial(prepared, monkeypatch, tmp_path):
    client, p, plan = prepared
    monkeypatch.setattr(settings(), "pro_paid_enabled", True)
    monkeypatch.setattr(settings(), "pro_media_root", str(tmp_path / "professional"))
    with SessionLocal() as db:
        user = db.scalar(select(User))
        plan["source_fingerprint"] = db.get(
            AudiovisualPlan, plan["id"]
        ).source_fingerprint
        import json

        changed_content = json.loads(json.dumps(plan["content"]))
        changed_content["scenes"][0]["visual_brief"] = (
            "Original illustration for internal test"
        )
        changed_content["scenes"][1]["visual_brief"] = (
            "Second authorized visual for internal test"
        )
        plan["content"] = changed_content
        db.get(AudiovisualPlan, plan["id"]).content = changed_content
        trend = db.get(Trend, p["trend_id"])
        trend.verification = "confirmed"
        trend.reviewed_by = user.id
        trend.review_fingerprint = plan["source_fingerprint"]
        db.add(
            Account(id=1, enabled=True, daily_limit=2_000_000, monthly_limit=3_000_000)
        )
        license_path = tmp_path / "professional" / "test-license.pdf"
        license_path.parent.mkdir(exist_ok=True)
        license_path.write_bytes(b"%PDF-1.4 Test license fixture, not legal evidence")
        import hashlib

        proof = Asset(
            created_by=user.id,
            origin="manual_own",
            kind="proof",
            title="Test license",
            filename=license_path.name,
            sha256=hashlib.sha256(license_path.read_bytes()).hexdigest(),
            metadata_json={},
        )
        db.add(proof)
        db.flush()
        db.add(
            ProviderLicense(
                provider="runway",
                verified_by=user.id,
                proof_asset_id=proof.id,
                reference="Synthetic test license evidence",
                expires_at=now() + timedelta(days=1),
                commercial_use=True,
            )
        )
        grant = FinancialGrant(
            plan_id=plan["id"],
            created_by=user.id,
            reference="Explicit test-only financial authorization",
            plan_hash=digest(plan["content"]),
            source_fingerprint=plan["source_fingerprint"],
            providers=["runway"],
            cap=1_000_000,
            max_calls=7,
            state="authorized",
            expires_at=now() + timedelta(hours=1),
        )
        db.add(grant)
        db.commit()
        return client, p, plan, grant.id, user.id


def request(key="paid-test-key-1"):
    return ProviderRequest(
        provider="runway",
        kind="image",
        prompt="Original illustration for internal test",
        key=key,
    )


def test_default_gates_and_authentication(admin, client):
    status = admin.get("/api/professional/status").json()
    assert not status["paid_enabled"] and not status["publication_enabled"]
    assert all(not x for x in status["credentials_configured"].values())
    client.cookies.clear()
    assert client.get("/api/professional/status").status_code == 401
    assert client.get("/api/platform/assets").status_code == 401


def test_real_client_cannot_call_network_when_disabled(monkeypatch):
    monkeypatch.setattr(settings(), "pro_paid_enabled", False)
    monkeypatch.setattr(
        httpx, "Client", lambda **kw: pytest.fail("network client constructed")
    )
    with pytest.raises(ProviderFailure, match="paid_execution_disabled"):
        LiveClient("runway").call("POST", "/v1/text_to_image", {})


def test_credential_files_private_no_symlinks(monkeypatch, tmp_path):
    monkeypatch.setattr(settings(), "pro_secret_dir", str(tmp_path))
    path = tmp_path / "runway_api_key"
    path.write_text("fixture-value-not-a-real-secret")
    path.chmod(0o600)
    assert credential("runway").startswith("fixture-")
    path.chmod(0o644)
    with pytest.raises(ProviderFailure):
        credential("runway")
    path.unlink()
    target = tmp_path / "other"
    target.write_text("fixture-value-not-a-real-secret")
    path.symlink_to(target)
    with pytest.raises(ProviderFailure):
        credential("runway")


def test_submit_replay_exactly_one_post_and_conflict(financial):
    _, _, _, grant, _ = financial
    calls = []
    transport = httpx.MockTransport(
        lambda req: (calls.append(req), httpx.Response(200, json={"id": "task-123"}))[1]
    )
    with SessionLocal() as db:
        first = submit(db, grant, request(), transport)
        replay = submit(db, grant, request(), transport)
        assert first.id == replay.id and len(calls) == 1 and first.state == "pending"
        changed = request()
        changed.prompt = "Second authorized visual for internal test"
        with pytest.raises(FinanceError, match="idempotency_conflict"):
            submit(db, grant, changed, transport)
        db.rollback()
        assert db.scalar(select(func.count()).select_from(PaidOperation)) == 1


def test_timeout_never_reposts_and_preserves_reservation(financial):
    _, _, _, grant, _ = financial
    calls = []

    def fail(req):
        calls.append(req)
        raise httpx.ReadTimeout("sensitive provider text must not escape")

    with SessionLocal() as db:
        item = submit(db, grant, request(), httpx.MockTransport(fail))
        assert (
            item.state == "uncertain"
            and item.reserved == 50_000
            and item.actual is None
        )
        assert "sensitive" not in item.error
        replay = submit(db, grant, request(), httpx.MockTransport(fail))
        assert replay.id == item.id and len(calls) == 1
        with pytest.raises(FinanceError, match="concurrency_limit"):
            reserve(db, grant, "another-key", "runway", "image", {}, 50_000)


@pytest.mark.parametrize("status", [400, 401, 429, 500])
def test_post_failures_are_not_automatically_retried(financial, status):
    _, _, _, grant, _ = financial
    calls = []
    transport = httpx.MockTransport(
        lambda req: (
            calls.append(req),
            httpx.Response(status, json={"secret": "must not escape"}),
        )[1]
    )
    with SessionLocal() as db:
        item = submit(db, grant, request(), transport)
        assert item.state == "uncertain" and len(calls) == 1 and item.reserved == 50_000


def test_failed_task_retains_money_until_evidenced_reconciliation(financial):
    _, _, _, grant, actor = financial
    with SessionLocal() as db:
        item = submit(
            db,
            grant,
            request(),
            httpx.MockTransport(lambda r: httpx.Response(200, json={"id": "task-123"})),
        )
        item = poll(
            db,
            item,
            httpx.MockTransport(
                lambda r: httpx.Response(200, json={"status": "FAILED"})
            ),
        )
        assert item.state == "failed" and item.reserved == 50_000
        reconcile(db, item.id, 5_000, actor, "Provider invoice reference test-123")
        again = reconcile(
            db, item.id, 5_000, actor, "Provider invoice reference test-123"
        )
        assert again.reserved == 0 and again.actual == 5_000
        g = db.get(FinancialGrant, grant)
        assert g.consumed == 5_000 and g.reserved == 0
        assert db.get(SpendingPeriod, now().strftime("%Y-%m-%d")).consumed == 5_000
        with pytest.raises(FinanceError, match="reconciliation_conflict"):
            reconcile(db, item.id, 6_000, actor, "Different invoice reference test-123")


def test_billing_overrun_disables_admission(financial):
    _, _, _, grant, actor = financial
    with SessionLocal() as db:
        item = submit(
            db,
            grant,
            request(),
            httpx.MockTransport(
                lambda r: (_ for _ in ()).throw(httpx.ReadTimeout("timeout"))
            ),
        )
        reconcile(db, item.id, 60_000, actor, "Provider invoice reference test-123")
        assert not db.get(Account, 1).enabled


@pytest.mark.parametrize(
    "case",
    [
        "expired",
        "revoked",
        "budget",
        "daily",
        "monthly",
        "calls",
        "stale",
        "unverified",
    ],
)
def test_admission_limits(financial, case):
    _, p, plan, grant, _ = financial
    with SessionLocal() as db:
        g = db.get(FinancialGrant, grant)
        account = db.get(Account, 1)
        if case == "expired":
            g.expires_at = now() - timedelta(seconds=1)
        elif case == "revoked":
            g.state = "revoked"
        elif case == "budget":
            g.cap = 1
        elif case == "daily":
            account.daily_limit = 1
        elif case == "monthly":
            account.monthly_limit = 1
        elif case == "calls":
            g.calls = g.max_calls
        elif case == "stale":
            g.plan_hash = "0" * 64
        elif case == "unverified":
            db.get(Trend, p["trend_id"]).reviewed_by = None
        db.commit()
        with pytest.raises(FinanceError):
            reserve(db, grant, "limit-test-key", "runway", "image", {}, 50_000)
        db.rollback()
        assert db.scalar(select(func.count()).select_from(PaidOperation)) == 0


def test_cancel_remote_error_keeps_tracking_and_budget(financial):
    from app.professional.execution import cancel

    _, _, _, grant, actor = financial
    with SessionLocal() as db:
        item = submit(
            db,
            grant,
            request(),
            httpx.MockTransport(lambda r: httpx.Response(200, json={"id": "task-123"})),
        )
        cancel(db, item, actor, httpx.MockTransport(lambda r: httpx.Response(500)))
        assert (
            item.state == "cancel_pending"
            and item.remote_id == "task-123"
            and item.reserved == 50_000
        )


@pytest.mark.parametrize(
    "corruption", ["nan", "mismatch", "backward", "too_long", "empty"]
)
def test_invalid_alignment_never_becomes_captions(corruption):
    a = {
        "characters": list("Olá mundo"),
        "character_start_times_seconds": [i * 0.1 for i in range(9)],
        "character_end_times_seconds": [(i + 1) * 0.1 for i in range(9)],
    }
    if corruption == "nan":
        a["character_start_times_seconds"][0] = float("nan")
    if corruption == "mismatch":
        a["characters"][0] = "X"
    if corruption == "backward":
        a["character_start_times_seconds"][3] = 0
    if corruption == "too_long":
        a["character_end_times_seconds"][-1] = 61
    if corruption == "empty":
        a["characters"] = []
    with pytest.raises(ProviderFailure):
        alignment_cues(a, "Olá mundo")


def test_valid_alignment_and_caption_injection_sanitized():
    text = "Olá mundo"
    a = {
        "characters": list(text),
        "character_start_times_seconds": [i * 0.1 for i in range(len(text))],
        "character_end_times_seconds": [(i + 1) * 0.1 for i in range(len(text))],
    }
    cues = alignment_cues(a, text)
    assert cues[0]["start"] == 0 and cues[0]["end"] == 0.9
    srt = subtitles(
        [{"start": 0, "end": 1, "text": "{\\pos(0,0)}<b>Texto</b>\ninjetado"}], 45
    )
    assert "{" not in srt and "\\" not in srt and "<" not in srt
    with pytest.raises(RenderError):
        subtitles([{"start": 1, "end": 46, "text": "invalid"}], 45)


def test_editorial_review_is_version_bound_and_never_publishes(financial):
    client, _, plan, _, actor = financial
    with SessionLocal() as db:
        asset = Asset(
            created_by=actor,
            origin="ai",
            kind="video",
            title="Synthetic review metadata only",
            metadata_json={},
        )
        db.add(asset)
        db.flush()
        v = VideoVersion(
            plan_id=plan["id"],
            revision=1,
            created_by=actor,
            source_fingerprint=plan["source_fingerprint"],
            plan_hash=digest(plan["content"]),
            artifact_id=asset.id,
            sha256="a" * 64,
            state="awaiting_review",
            metadata_json={},
        )
        db.add(v)
        db.commit()
        identifier = v.id
    endpoint = "/api/professional/versions/" + identifier + "/review"
    assert (
        client.post(
            endpoint,
            json={
                "action": "approve",
                "sha256": "b" * 64,
                "notes": "Review hash mismatch must be rejected.",
            },
        ).status_code
        == 409
    )
    response = client.post(
        endpoint,
        json={
            "action": "request_changes",
            "sha256": "a" * 64,
            "notes": "Human test asks to improve narration clarity.",
        },
    )
    assert (
        response.status_code == 200
        and response.json()["state"] == "changes_requested"
        and not response.json()["published"]
    )
    assert (
        client.post(
            endpoint,
            json={
                "action": "approve",
                "sha256": "a" * 64,
                "notes": "Cannot change a final review without a new version.",
            },
        ).status_code
        == 409
    )


def test_account_cannot_be_enabled_by_editorial_or_financial_form(admin):
    response = admin.post(
        "/api/professional/account/limits",
        json={
            "enabled": True,
            "daily_limit": 2000000,
            "monthly_limit": 2000000,
            "financial_reference": "A proposal is not owner financial authorization.",
        },
    )
    assert response.status_code == 409
    saved = admin.post(
        "/api/professional/account/limits",
        json={
            "enabled": False,
            "daily_limit": 0,
            "monthly_limit": 0,
            "financial_reference": "Keep all paid calls disabled in this phase.",
        },
    )
    assert saved.status_code == 200 and not saved.json()["enabled"]


def test_paid_prompt_must_belong_to_authorized_plan(financial):
    _, _, _, grant, _ = financial
    req = request()
    req.prompt = "Unrelated paid request outside this authorized news plan."
    with SessionLocal() as db:
        with pytest.raises(FinanceError, match="paid_prompt_outside_authorized_plan"):
            submit(
                db,
                grant,
                req,
                httpx.MockTransport(
                    lambda r: pytest.fail("Network not allowed for unrelated prompt")
                ),
            )
        assert db.scalar(select(func.count()).select_from(PaidOperation)) == 0


def test_openai_real_client_contract_is_mock_tested_only():
    seen = []

    def handle(req):
        seen.append(json.loads(req.content))
        return httpx.Response(
            200,
            json={
                "status": "completed",
                "output": [
                    {
                        "type": "message",
                        "content": [
                            {
                                "type": "output_text",
                                "text": "Rascunho sujeito a revisão humana.",
                            }
                        ],
                    }
                ],
                "usage": {"input_tokens": 20, "output_tokens": 10},
            },
        )

    req = ProviderRequest(
        provider="openai",
        kind="script",
        prompt="Fatos oficiais para revisão do roteiro.",
        key="editorial-test-key",
    )
    result = LiveClient("openai", httpx.MockTransport(handle)).submit(req)
    assert result["state"] == "completed" and seen[0]["max_output_tokens"] == 640
    assert seen[0]["store"] is False and seen[0]["tools"] == []


def test_elevenlabs_voice_and_character_alignment_contract(monkeypatch):
    import base64

    monkeypatch.setattr(settings(), "pro_elevenlabs_voice_id", "test-voice-123")
    text = "Olá mundo"
    a = {
        "characters": list(text),
        "character_start_times_seconds": [i * 0.1 for i in range(len(text))],
        "character_end_times_seconds": [(i + 1) * 0.1 for i in range(len(text))],
    }
    seen = []

    def handle(req):
        seen.append(req)
        return httpx.Response(
            200,
            json={
                "audio_base64": base64.b64encode(
                    b"fixture audio, not real synthesis"
                ).decode(),
                "alignment": a,
            },
        )

    result = LiveClient("elevenlabs", httpx.MockTransport(handle)).submit(
        ProviderRequest(
            provider="elevenlabs", kind="voice", prompt=text, key="voice-test-key-123"
        )
    )
    assert (
        result["cues"][0]["end"] == 0.9 and result["model"] == "eleven_multilingual_v2"
    )
    assert "test-voice-123/with-timestamps" in str(seen[0].url)


def test_runway_get_retries_but_image_post_has_no_reference_requirement():
    seen = []

    def handle(req):
        seen.append(req)
        if req.method == "POST":
            assert json.loads(req.content)["model"] == "gen4_image"
            return httpx.Response(200, json={"id": "task-123"})
        return (
            httpx.Response(503)
            if len(seen) == 2
            else httpx.Response(200, json={"status": "RUNNING"})
        )

    client = LiveClient("runway", httpx.MockTransport(handle))
    assert client.submit(request())["remote_id"] == "task-123"
    assert client.poll("task-123")["status"] == "RUNNING" and len(seen) == 3


def test_remote_result_cannot_trigger_ssrf(financial, monkeypatch):
    from app.professional import execution

    _, _, _, grant, _ = financial
    monkeypatch.setattr(
        execution,
        "fetch",
        lambda *a, **kw: pytest.fail("Private URL must never be fetched"),
    )
    with SessionLocal() as db:
        item = submit(
            db,
            grant,
            request(),
            httpx.MockTransport(lambda r: httpx.Response(200, json={"id": "task-123"})),
        )
        item = poll(
            db,
            item,
            httpx.MockTransport(
                lambda r: httpx.Response(
                    200,
                    json={
                        "status": "SUCCEEDED",
                        "output": ["https://127.0.0.1/secret"],
                    },
                )
            ),
        )
        assert (
            item.error == "poll_or_download_failed"
            and item.state == "pending"
            and item.reserved == 50000
        )


def test_worker_registers_immutable_version_without_approving(
    financial, monkeypatch, tmp_path
):
    from app.professional import tasks
    from app.professional.models import RenderJob
    from app.platform.models import RightsRecord

    client, _, plan, grant, actor = financial
    text = " ".join(s["narration"] for s in plan["content"]["scenes"])
    with SessionLocal() as db:
        root = tmp_path / "professional"
        voice = root / "worker-voice.mp3"
        voice.write_bytes(b"fixture for mocked compositor only")
        audio = Asset(
            created_by=actor,
            origin="ai",
            kind="audio",
            filename=voice.name,
            sha256=hashlib.sha256(voice.read_bytes()).hexdigest(),
            title="Mock voice only",
            metadata_json={},
        )
        db.add(audio)
        db.flush()
        operation = PaidOperation(
            grant_id=grant,
            request_key="worker-audio-fixture",
            request_hash="1" * 64,
            provider="elevenlabs",
            operation="voice",
            state="completed",
            estimate=1,
            reserved=0,
            day=now().strftime("%Y-%m-%d"),
            month=now().strftime("%Y-%m"),
            result={
                "audio_asset_id": audio.id,
                "alignment": {
                    "characters": list(text),
                    "character_start_times_seconds": [
                        i * 0.01 for i in range(len(text))
                    ],
                    "character_end_times_seconds": [
                        (i + 1) * 0.01 for i in range(len(text))
                    ],
                },
            },
        )
        db.add(operation)
        db.flush()
        visuals = []
        proof = db.get(ProviderLicense, "runway").proof_asset_id
        for i in range(len(plan["content"]["scenes"])):
            path = root / f"worker-image-{i}.png"
            path.write_bytes(b"PNG fixture for mocked compositor only")
            asset = Asset(
                created_by=actor,
                origin="ai",
                kind="image",
                filename=path.name,
                sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                title="Mock image only",
                metadata_json={},
            )
            db.add(asset)
            db.flush()
            visuals.append(asset.id)
            record = RightsRecord(
                asset_id=asset.id,
                created_by=actor,
                holder="Fixture",
                granted_by="Fixture",
                granted_at=now(),
                networks=["production"],
                scope="Only synthetic test fixtures.",
                confirmation_reference="NOT real permission",
                proof_asset_id=proof,
                state="validated",
                reviewer_id=actor,
            )
            db.add(record)
            from rights_fixtures import bound_fixture

            bound_fixture(db, record, actor, ["production"])
        job = RenderJob(
            plan_id=plan["id"],
            created_by=actor,
            request_key="worker-test-job",
            spec={"audio_operation_id": operation.id, "visual_asset_ids": visuals},
        )
        db.add(job)
        db.commit()
        job_id = job.id

    def fake_compose(contract, audio, cues, visuals, identifier, checkpoint):
        checkpoint()
        path = root / (identifier + ".mp4")
        path.write_bytes(b"\x00\x00\x00\x18ftypisom" + b"0" * 20)
        return {
            "filename": path.name,
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "duration": 45,
            "width": 1080,
            "height": 1920,
            "test_only": True,
        }

    monkeypatch.setattr(tasks, "compose", fake_compose)
    tasks.render_job(job_id)
    tasks.render_job(job_id)
    with SessionLocal() as db:
        job = db.get(RenderJob, job_id)
        assert job.state == "completed"
        versions = list(
            db.scalars(select(VideoVersion).where(VideoVersion.plan_id == plan["id"]))
        )
        assert len(versions) == 1 and versions[0].state == "awaiting_review"
        assert (
            client.get(
                "/api/professional/versions/" + versions[0].id + "/preview"
            ).status_code
            == 200
        )


def test_stale_render_recovery_does_not_automatically_rerun(financial):
    from app.professional.models import RenderJob

    client, _, plan, _, actor = financial
    with SessionLocal() as db:
        job = RenderJob(
            plan_id=plan["id"],
            created_by=actor,
            request_key="recovery-test-job",
            spec={},
            state="running",
            updated_at=now() - timedelta(minutes=11),
        )
        db.add(job)
        db.commit()
        identifier = job.id
    r = client.post(
        "/api/professional/renders/" + identifier + "/recover",
        json={"reference": "Owner technical review of interrupted fixture job."},
    )
    assert r.status_code == 200 and r.json()["retry_requires_new_key"]
    assert r.json()["state"] == "failed"


def test_render_dispatch_uses_single_video_queue(financial, monkeypatch):
    from app.worker import celery

    client, _, plan, _, _ = financial
    sent = []
    monkeypatch.setattr(celery, "send_task", lambda name, **kw: sent.append((name, kw)))
    payload = {
        "plan_id": plan["id"],
        "audio_operation_id": "00000000-0000-0000-0000-000000000001",
        "visual_asset_ids": ["00000000-0000-0000-0000-000000000002"] * 3,
        "key": "queue-routing-test",
    }
    first = client.post("/api/professional/render", json=payload)
    assert first.status_code == 202, first.text
    assert (
        sent[0][0] == "slax.professional.render" and sent[0][1]["queue"] == "slax-video"
    )
    assert (
        client.post("/api/professional/render", json=payload).json()["id"]
        == first.json()["id"]
    )
    assert len(sent) == 1
