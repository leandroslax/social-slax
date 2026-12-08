import base64
import json
from types import SimpleNamespace
import httpx
import pytest
from sqlalchemy import select
from app.db import SessionLocal
from app.config import settings
from app.audiovisual.adapters import DocumentedAdapter, GenerationRequest
from app.audiovisual.providers import ProviderError
from app.audiovisual.storyboard import build, providers
from app.audiovisual.contracts import ScenePlan
from app.audiovisual.models import AudiovisualRun, SceneArtifact, SimulationBudgetMonth
from app.audiovisual.budget import reserve, reconcile, BudgetRejected
from app.audiovisual import tasks
from app.audiovisual.compositor import managed, captions, render, RenderError
from test_studio import studio as studio
from test_audiovisual import prepared as base_prepared  # noqa: F401


@pytest.fixture
def prepared(request):
    return request.getfixturevalue("base_prepared")


def authorize(client, plan, mode="mock"):
    quote = client.get("/api/audiovisual/plans/" + plan["id"] + "/storyboard").json()
    response = client.post(
        "/api/audiovisual/plans/" + plan["id"] + "/generation-consent",
        json={
            "quote_hash": quote["quote_hash"],
            "mode": mode,
            "acknowledged": True,
            "notes": "Autorização de teste isolado; sem gasto ou aprovação editorial.",
        },
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


def start(client, plan, consent, key="generation-test-key"):
    return client.post(
        "/api/audiovisual/plans/" + plan["id"] + "/generation",
        json={"consent_id": consent, "mode": "mock", "idempotency_key": key},
    )


@pytest.mark.parametrize("seconds", [15, 30, 45, 60])
def test_four_durations_storyboards(prepared, seconds):
    client, p, _ = prepared
    row = client.post(
        "/api/audiovisual/productions/" + p["id"] + "/plans",
        json={
            "production_version": p["version"],
            "duration_seconds": seconds,
            "style": "dynamic",
        },
    ).json()
    story = build(ScenePlan.model_validate(row["content"]))
    assert story["scenes"][0]["start"] == 0 and story["scenes"][-1]["end"] == seconds
    assert (
        story["authorized_paid_micro_usd"] == 0 and not story["external_calls_enabled"]
    )
    assert story["quote_hash"] != story["plan_hash"]


def test_documented_provider_status_no_fabricated_availability():
    rows = {p["id"]: p for p in providers()}
    assert rows["openai-video"]["integration"] == "unavailable_retired"
    assert rows["openai-image"]["rate_micro_usd"] is None
    assert rows["runway-video"]["availability"] == "not_account_verified"


@pytest.mark.parametrize(
    "provider,task",
    [
        ("openai-image", "image"),
        ("openai-voice", "voice"),
        ("runway-video", "video"),
        ("elevenlabs-voice", "voice"),
    ],
)
def test_live_transports_always_blocked(provider, task):
    adapter = DocumentedAdapter(provider)
    with pytest.raises(ProviderError, match="live_transport_blocked"):
        adapter.call("POST", "/v1/any", {})
    assert adapter.events == []


def test_openai_image_and_voice_http_codecs_mocked():
    seen = []

    def response(request):
        seen.append((request.url.path, json.loads(request.content)))
        return (
            httpx.Response(
                200,
                json={
                    "data": [{"b64_json": base64.b64encode(b"fixture-png").decode()}]
                },
            )
            if request.url.path.endswith("generations")
            else httpx.Response(200, content=b"RIFFfixture-audio")
        )

    transport = httpx.MockTransport(response)
    assert (
        DocumentedAdapter("openai-image", transport)
        .submit(
            GenerationRequest(
                task="image", prompt="Fixture visual", key="image-test-key"
            )
        )
        .data
        == b"fixture-png"
    )
    assert (
        DocumentedAdapter("openai-voice", transport)
        .submit(
            GenerationRequest(
                task="voice",
                prompt="Teste em português brasileiro.",
                key="voice-test-key",
            )
        )
        .data.startswith(b"RIFF")
    )
    assert (
        seen[0][0] == "/v1/images/generations"
        and seen[1][1]["response_format"] == "wav"
    )


def test_runway_async_poll_backoff_cancel_and_untrusted_url():
    calls = []
    waits = []

    def response(request):
        calls.append(request.method)
        if request.method == "POST":
            return httpx.Response(200, json={"id": "fixture-task"})
        if request.method == "DELETE":
            return httpx.Response(204)
        if calls.count("GET") == 1:
            return httpx.Response(429)
        return httpx.Response(
            200,
            json={
                "status": "SUCCEEDED",
                "output": ["https://cdn.example.com/fixture.mp4"],
            },
        )

    adapter = DocumentedAdapter(
        "runway-video", httpx.MockTransport(response), sleep=waits.append
    )
    pending = adapter.submit(
        GenerationRequest(
            task="video",
            prompt="Fixture visual",
            key="video-test-key",
            source_image="https://cdn.example.com/frame.png",
        )
    )
    assert pending.status == "pending" and adapter.poll(
        pending.remote_id
    ).reference.endswith(".mp4")
    assert (
        waits
        and adapter.cancel(pending.remote_id).status == "cancelled"
        and calls.count("POST") == 1
    )
    with pytest.raises(ProviderError):
        adapter.poll("../credentials")


def test_submission_timeout_not_retried_and_circuit_opens():
    requests = []

    def timeout(request):
        requests.append(request)
        raise httpx.ReadTimeout("SENSITIVE ERROR SHOULD NOT LEAK")

    adapter = DocumentedAdapter("openai-voice", httpx.MockTransport(timeout))
    for _ in range(3):
        with pytest.raises(ProviderError, match="submission_uncertain"):
            adapter.call("POST", "/v1/audio/speech", {})
    with pytest.raises(ProviderError, match="circuit_open"):
        adapter.call("POST", "/v1/audio/speech", {})
    assert len(requests) == 3 and not adapter.events


def test_elevenlabs_alignment_and_invalid_timing():
    data = {
        "audio_base64": base64.b64encode(b"fixture").decode(),
        "alignment": {
            "characters": ["O", "i"],
            "character_start_times_seconds": [0, 0.1],
            "character_end_times_seconds": [0.1, 0.2],
        },
    }
    adapter = DocumentedAdapter(
        "elevenlabs-voice",
        httpx.MockTransport(lambda _: httpx.Response(200, json=data)),
    )
    request = GenerationRequest(
        task="voice", prompt="Teste da voz", key="eleven-test-key"
    )
    assert adapter.submit(request).alignment["characters"] == ["O", "i"]
    data["alignment"]["character_end_times_seconds"] = [-1, 0.2]
    with pytest.raises(ProviderError, match="invalid_alignment"):
        adapter.submit(request)


def test_mock_generation_requires_human_consent_and_is_idempotent(prepared):
    client, p, plan = prepared
    assert start(client, plan, "no-consent").status_code == 422
    consent = authorize(client, plan)
    run = start(client, plan, consent).json()["run_id"]
    tasks.execute(SimpleNamespace(request=SimpleNamespace(retries=0)), run)
    repeat = start(client, plan, consent)
    assert repeat.status_code == 202 and repeat.json()["reused"]
    with SessionLocal() as db:
        row = db.get(AudiovisualRun, run)
        assert row.state == "simulated", row.error
        assert (
            all(s["execution"] == "mock" for s in row.output["scenes"])
            and not row.output["files"]
            and not row.output["human_approval"]
        )
        assert db.scalar(select(SimulationBudgetMonth)).consumed == 0


def test_scene_cache_reuses_unchanged_scenes_across_revisions(prepared):
    client, p, plan = prepared
    consent = authorize(client, plan)
    run = start(client, plan, consent).json()["run_id"]
    task = SimpleNamespace(request=SimpleNamespace(retries=0))
    tasks.execute(task, run)
    content = plan["content"]
    content["scenes"][1]["visual_brief"] = (
        "Outra proposta visual apenas para a segunda cena."
    )
    revision = client.put(
        "/api/audiovisual/plans/" + plan["id"], json={"plan": content}
    ).json()
    next_run = start(
        client, revision, authorize(client, revision), "generation-second-key"
    ).json()["run_id"]
    tasks.execute(task, next_run)
    with SessionLocal() as db:
        output = db.get(AudiovisualRun, next_run).output
        assert sum(s["reused"] for s in output["scenes"]) == len(content["scenes"]) - 1
        assert (
            len(list(db.scalars(select(SceneArtifact)))) == len(content["scenes"]) + 1
        )


def test_generation_cancellation_prevents_work_and_releases_budget(prepared):
    client, _, plan = prepared
    run = start(client, plan, authorize(client, plan)).json()["run_id"]
    assert (
        client.post(
            "/api/audiovisual/runs/" + run + "/cancel",
            json={"notes": "Cancelar o teste isolado sem processar."},
        ).status_code
        == 200
    )
    tasks.execute(SimpleNamespace(request=SimpleNamespace(retries=0)), run)
    with SessionLocal() as db:
        assert db.get(AudiovisualRun, run).state == "cancelled" and not list(
            db.scalars(select(SceneArtifact))
        )


def test_monthly_budget_atomic_reconcile_and_zero_guard(prepared):
    _, p, plan = prepared
    with SessionLocal() as db:
        actor = db.get(
            __import__(
                "app.audiovisual.models", fromlist=["AudiovisualPlan"]
            ).AudiovisualPlan,
            plan["id"],
        ).created_by
        one = AudiovisualRun(
            plan_id=plan["id"], requested_by=actor, idempotency_key="month-first-key"
        )
        db.add(one)
        db.flush()
        reserve(db, one, p["id"], 60, 1000, 1000, monthly_limit=100)
        db.commit()
        two = AudiovisualRun(
            plan_id=plan["id"], requested_by=actor, idempotency_key="month-second-key"
        )
        db.add(two)
        db.flush()
        with pytest.raises(BudgetRejected, match="monthly"):
            reserve(db, two, p["id"], 60, 1000, 1000, monthly_limit=100)
        db.rollback()
        reconcile(db, one.id, 40)
        db.commit()
        month = db.scalar(select(SimulationBudgetMonth))
        assert month.consumed == 40 and month.reserved == 0


def test_local_renderer_gate_and_file_path_rights_checks(tmp_path):
    with pytest.raises(RenderError):
        managed(tmp_path, "../outside")
    assets = tmp_path / "assets"
    assets.mkdir()
    (assets / "bad.json").write_text(json.dumps({"commercial_use": False}))
    with pytest.raises(RenderError, match="unverified_media_rights"):
        managed(tmp_path, "bad")
    with pytest.raises(RenderError, match="local_render_not_authorized"):
        render(None, tmp_path, "a" * 64)


def test_caption_timing_sanitizes_ass_and_fits_scene(prepared):
    _, _, row = prepared
    plan = ScenePlan.model_validate(row["content"])
    plan.scenes[0].caption_text = r"{\pos(0,0)} conteúdo"
    text, cues = captions(plan, [s.end - s.start for s in plan.scenes])
    assert r"\pos(" not in text
    assert all(0 <= c["start"] < c["end"] <= plan.duration_seconds for c in cues)


def test_local_endpoints_cannot_enable_paid_calls_or_fake_consent(
    prepared, monkeypatch
):
    client, _, plan = prepared
    monkeypatch.setattr(settings(), "av_local_fixture_render", False)
    q = client.get("/api/audiovisual/plans/" + plan["id"] + "/storyboard").json()
    assert (
        client.post(
            "/api/audiovisual/plans/" + plan["id"] + "/generation-consent",
            json={
                "quote_hash": q["quote_hash"],
                "mode": "local_fixture",
                "acknowledged": True,
                "notes": "Teste não deve ser autorizado neste ambiente.",
            },
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/audiovisual/plans/" + plan["id"] + "/generation",
            json={
                "consent_id": "none",
                "mode": "paid",
                "idempotency_key": "paid-test-key",
            },
        ).status_code
        == 422
    )
    assert client.get("/api/audiovisual/runs/missing/preview").status_code == 403


def test_invalid_provider_json_is_sanitized():
    adapter = DocumentedAdapter(
        "openai-image",
        httpx.MockTransport(
            lambda _: httpx.Response(200, text="SECRET invalid provider response")
        ),
    )
    with pytest.raises(ProviderError, match="invalid_provider_response") as error:
        adapter.submit(
            GenerationRequest(
                task="image", prompt="Fixture visual", key="invalid-json-test"
            )
        )
    assert "SECRET" not in str(error.value)


def test_new_consent_endpoints_preserve_reader_permissions(prepared):
    from app.models import User

    client, _, plan = prepared
    with SessionLocal() as db:
        user = db.scalar(select(User))
        user.role = "viewer"
        db.commit()
    assert (
        client.get("/api/audiovisual/plans/" + plan["id"] + "/storyboard").status_code
        == 200
    )
    response = client.post(
        "/api/audiovisual/plans/" + plan["id"] + "/generation-consent",
        json={
            "quote_hash": "a" * 64,
            "mode": "mock",
            "acknowledged": True,
            "notes": "Leitor não pode registrar consentimento.",
        },
    )
    assert response.status_code == 403
    assert start(client, plan, "missing").status_code == 403


def test_production_environment_never_renders_fixture_even_when_flag_true(
    prepared, monkeypatch
):
    client, _, plan = prepared
    monkeypatch.setattr(settings(), "environment", "production")
    monkeypatch.setattr(settings(), "av_local_fixture_render", True)
    q = client.get("/api/audiovisual/plans/" + plan["id"] + "/storyboard").json()
    assert (
        client.post(
            "/api/audiovisual/plans/" + plan["id"] + "/generation-consent",
            json={
                "quote_hash": q["quote_hash"],
                "mode": "local_fixture",
                "acknowledged": True,
                "notes": "Flag não autoriza renderização sintética em produção.",
            },
        ).status_code
        == 403
    )
    assert client.get("/api/audiovisual/runs/anything/preview").status_code == 403


def test_cancellation_terminates_only_the_owned_render_process(tmp_path, monkeypatch):
    import subprocess
    import sys
    import time
    from app.audiovisual.compositor import run
    from app.audiovisual.orchestrator import Cancelled

    original = subprocess.Popen
    children = []

    def spawn(*args, **kwargs):
        child = original(*args, **kwargs)
        children.append(child)
        return child

    monkeypatch.setattr(subprocess, "Popen", spawn)

    def stop():
        raise Cancelled()

    started = time.monotonic()
    with pytest.raises(Cancelled):
        run([sys.executable, "-c", "import time; time.sleep(10)"], tmp_path, 20, stop)
    assert (
        time.monotonic() - started < 3
        and len(children) == 1
        and children[0].poll() is not None
    )


def test_generation_recovers_completed_scene_after_failure(prepared, monkeypatch):
    from app.audiovisual import generation

    client, _, plan = prepared
    consent = authorize(client, plan)
    first = start(client, plan, consent, "first-interrupted-generation").json()[
        "run_id"
    ]
    original = generation.prepare

    def interrupted(db, production, script, item, run_id, checkpoint):
        def step(name, state="started", duration_ms=0):
            checkpoint(name, state, duration_ms)
            if name == "scene_scene-2" and state == "started":
                raise ValueError("fixture interruption")

        return original(db, production, script, item, run_id, step)

    monkeypatch.setattr(generation, "prepare", interrupted)
    task = SimpleNamespace(request=SimpleNamespace(retries=0))
    tasks.execute(task, first)
    with SessionLocal() as db:
        assert (
            db.get(AudiovisualRun, first).state == "failed"
            and len(list(db.scalars(select(SceneArtifact)))) == 1
        )
    monkeypatch.setattr(generation, "prepare", original)
    second = start(client, plan, consent, "second-recovered-generation").json()[
        "run_id"
    ]
    tasks.execute(task, second)
    with SessionLocal() as db:
        run = db.get(AudiovisualRun, second)
        assert (
            run.state == "simulated"
            and sum(s["reused"] for s in run.output["scenes"]) == 1
        )
