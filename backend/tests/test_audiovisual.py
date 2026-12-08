import json
from types import SimpleNamespace
import pytest
from sqlalchemy import select, func
from pydantic import ValidationError
from app.db import SessionLocal
from app.models import User, Audit
from app.audiovisual import router, tasks
from app.audiovisual.contracts import Capability, ProviderRequest, ScenePlan
from app.audiovisual.providers import (
    Budget,
    MockProvider,
    PreparedProvider,
    ProviderRouter,
    ProviderError,
)
from app.audiovisual.planning import plan_scenes, composition_spec
from app.audiovisual.pipeline import simulate
from app.audiovisual.quality import inspect
from app.audiovisual.costs import scenarios
from app.audiovisual.models import AudiovisualPlan, AudiovisualRun, ProviderUsage
from app.studio.models import Production
from test_studio import studio as studio, save


@pytest.fixture
def prepared(request, monkeypatch):
    client, p = request.getfixturevalue("studio")
    p = save(client, p)
    monkeypatch.setattr(router, "dispatch", lambda run: None)
    response = client.post(
        f"/api/audiovisual/productions/{p['id']}/plans",
        json={"production_version": p["version"]},
    )
    assert response.status_code == 201, response.text
    return client, p, response.json()


def test_plan_reuses_script_and_versions_without_altering_legacy(prepared):
    client, p, plan = prepared
    content = ScenePlan.model_validate(plan["content"])
    assert (
        " ".join(s.narration for s in content.scenes)
        == p["script"]["content"]["narration"]
    )
    assert content.scenes[0].end == 3 and content.scenes[-1].end == 45
    legacy = client.get("/api/studio/productions/" + p["id"]).json()
    assert (
        legacy["version"] == p["version"]
        and legacy["script"]["id"] == p["script"]["id"]
    )
    content.scenes[
        1
    ].visual_brief = "Preparar imagens com licença e pertinência revisadas."
    result = client.put(
        "/api/audiovisual/plans/" + plan["id"], json={"plan": content.model_dump()}
    )
    assert (
        result.status_code == 200
        and result.json()["parent_id"] == plan["id"]
        and result.json()["revision"] == 2
    )
    rows = client.get(f"/api/audiovisual/productions/{p['id']}/plans").json()
    assert (
        len(rows) == 2
        and rows[1]["content"]["scenes"][1]["visual_brief"]
        != content.scenes[1].visual_brief
    )


def test_mock_pipeline_is_explicit_and_does_not_make_media(prepared):
    _, p, plan = prepared
    result = simulate(
        plan["content"], p["script"]["content"]["evidence_ids"], "mock-run-12345"
    )
    assert (
        result["simulation"]
        and not result["real_video_created"]
        and result["files"] == []
    )
    assert not result["publish_enabled"] and not result["human_approval"]
    assert result["metrics"]["billed_micro_usd"] == 0
    assert {s["capability"] for s in result["stages"]} == {c.value for c in Capability}
    assert result["quality"]["status"] == "blocked"
    assert (
        "simulated_media" in result["quality"]["issues"]
        and "unverified_usage_rights" in result["quality"]["issues"]
    )
    assert "actual_media_not_measured" in result["quality"]["issues"]
    assert result["composition"]["execution"] == "disabled_phase31"


def test_quality_blocks_text_only_and_unverified_sources(prepared):
    _, p, row = prepared
    plan = ScenePlan.model_validate(row["content"])
    result = inspect(plan, p["script"]["content"]["evidence_ids"])
    assert {
        "sources_not_human_verified",
        "text_only_composition",
        "insufficient_visual_coverage",
        "actual_media_not_measured",
    } <= set(result["issues"])
    plan.scenes[1].evidence_ids = ["invented"]
    assert (
        "unknown_evidence"
        in inspect(plan, p["script"]["content"]["evidence_ids"], True)["issues"]
    )
    assert not result["auto_approval"]


def test_provider_fallback_retries_and_hard_phase_gate():
    calls = []

    class Paid:
        name = "external"
        simulated = False
        capabilities = frozenset(Capability)

        def execute(self, request):
            calls.append("PAID")
            raise RuntimeError("Must not execute")

    class Failing(MockProvider):
        name = "failing-mock"

        def execute(self, request):
            calls.append("mock")
            raise ProviderError("provider_timeout", retryable=True)

    request = ProviderRequest(
        capability=Capability.VOICE, idempotency_key="test-request-001"
    )
    engine = ProviderRouter([Paid(), Failing(), MockProvider()], attempts=99)
    result = engine.execute(request)
    assert result.simulated and calls == ["mock", "mock"]
    assert any(e.get("code") == "real_calls_blocked" for e in engine.events)
    with pytest.raises(ProviderError, match="integration_not_enabled"):
        PreparedProvider("external", frozenset(Capability)).execute(request)


def test_budget_and_unverified_cost_scenarios():
    with pytest.raises(ProviderError, match="unknown_cost"):
        Budget(10, 10).check(None)
    with pytest.raises(ProviderError, match="budget_exceeded"):
        Budget(10, 15, 10).check(6)
    with pytest.raises(ProviderError, match="budget_exceeded"):
        Budget(10, 100).check(11)
    Budget().check(0)
    costs = scenarios()
    assert costs[0]["estimated_micro_usd"] == 0
    assert (
        costs[1]["estimated_micro_usd"] is None
        and costs[2]["estimated_micro_usd"] is None
    )
    assert all(
        not c["rates_verified"] and c["actual_billed_micro_usd"] == 0 for c in costs
    )


def test_durable_mock_job_and_idempotency(prepared):
    client, p, plan = prepared
    path = "/api/audiovisual/plans/" + plan["id"] + "/simulate"
    first = client.post(path, json={"idempotency_key": "dedupe-simulation-001"})
    assert first.status_code == 202
    identifier = first.json()["run_id"]
    same = client.post(path, json={"idempotency_key": "dedupe-simulation-001"})
    assert same.json()["reused"] and same.json()["run_id"] == identifier
    assert (
        client.post(path, json={"idempotency_key": "different-key-002"}).status_code
        == 409
    )
    task = SimpleNamespace(request=SimpleNamespace(retries=0))
    tasks.execute(task, identifier)
    with SessionLocal() as db:
        run = db.get(AudiovisualRun, identifier)
        assert (
            run.state == "simulated" and run.output["metrics"]["billed_micro_usd"] == 0
        )
        usages = db.scalar(select(func.count()).select_from(ProviderUsage))
        assert usages == len(run.output["provider_events"]) and usages > 0
        assert db.scalar(select(Audit).where(Audit.action == "audiovisual.simulated"))
        assert db.get(Production, p["id"]).state == "ROTEIRO"
    tasks.execute(task, identifier)
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(ProviderUsage)) == usages


def test_auth_rbac_csrf_and_stale_plan(prepared):
    client, p, plan = prepared
    url = "/api/audiovisual/productions/" + p["id"] + "/plans"
    assert (
        client.post(
            url,
            json={"production_version": p["version"]},
            headers={"Origin": "https://other.example"},
        ).status_code
        == 403
    )
    with SessionLocal() as db:
        user = db.scalar(select(User))
        user.role = "viewer"
        db.commit()
    assert client.get(url).status_code == 200
    assert (
        client.post(url, json={"production_version": p["version"]}).status_code == 403
    )
    assert (
        client.put(
            "/api/audiovisual/plans/" + plan["id"], json={"plan": plan["content"]}
        ).status_code
        == 403
    )
    with SessionLocal() as db:
        user = db.scalar(select(User))
        user.role = "admin"
        db.commit()
    save(client, p)
    assert (
        client.post(
            "/api/audiovisual/plans/" + plan["id"] + "/simulate",
            json={"idempotency_key": "stale-test-key"},
        ).status_code
        == 409
    )
    client.post("/api/auth/logout", json={})
    assert client.get("/api/audiovisual/capabilities").status_code == 401


def test_scene_contract_rejects_invalid_hook_and_voice(prepared):
    _, _, row = prepared
    data = json.loads(json.dumps(row["content"]))
    data["scenes"][0]["end"] = 4
    with pytest.raises(ValidationError):
        ScenePlan.model_validate(data)
    data = row["content"]
    data["voice"] = "unknown-external-voice"
    with pytest.raises(ValidationError):
        ScenePlan.model_validate(data)


def test_provider_exception_is_sanitized():
    class Broken(MockProvider):
        def execute(self, request):
            raise RuntimeError("secret-token-must-not-appear")

    engine = ProviderRouter([Broken()])
    with pytest.raises(ProviderError, match="no_simulated_provider_available"):
        engine.execute(
            ProviderRequest(
                capability=Capability.IMAGE, idempotency_key="safe-output-test"
            )
        )
    assert "secret-token" not in json.dumps(engine.events)


def test_queue_failure_is_visible_without_changing_legacy(prepared, monkeypatch):
    client, p, plan = prepared
    monkeypatch.setattr(
        router,
        "dispatch",
        lambda run: (_ for _ in ()).throw(RuntimeError("private-broker-secret")),
    )
    response = client.post(
        "/api/audiovisual/plans/" + plan["id"] + "/simulate",
        json={"idempotency_key": "queue-failure-001"},
    )
    assert response.status_code == 503 and "private-broker-secret" not in response.text
    with SessionLocal() as db:
        run = db.scalar(select(AudiovisualRun))
        assert run.state == "failed" and run.error == "queue_unavailable"
        assert db.get(Production, p["id"]).state == "ROTEIRO"


def test_modes_and_resolution_are_declarative(prepared):
    _, p, _ = prepared
    for mode in ["economic", "hybrid", "premium"]:
        for duration in [30, 45, 60]:
            plan = plan_scenes(p["script"]["content"], duration, mode)
            spec = composition_spec(plan)
            assert (
                spec["width"] == 1080
                and spec["height"] == 1920
                and spec["duration_seconds"] == duration
            )
            assert (
                not spec["publish_enabled"] and spec["execution"] == "disabled_phase31"
            )
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(AudiovisualPlan)) == 1


def test_scene_regeneration_is_versioned_without_real_generation(prepared):
    client, _, plan = prepared
    scene = plan["content"]["scenes"][1]
    response = client.post(
        f"/api/audiovisual/plans/{plan['id']}/scenes/{scene['id']}/regenerate",
        json={
            "notes": "Ajustar composição com imagem da fonte licenciada e revisada.",
            "visual_brief": "Usar enquadramento de contexto jornalístico, sem fabricar fatos.",
        },
    )
    assert response.status_code == 201
    result = response.json()
    assert result["parent_id"] == plan["id"] and result["revision"] == 2
    assert result["content"]["scenes"][0] == plan["content"]["scenes"][0]
    assert result["content"]["scenes"][1]["visual_brief"] != scene["visual_brief"]
    assert result["runs"] == []


def test_interrupted_run_expires_and_can_be_requested_again(prepared):
    client, _, plan = prepared
    path = "/api/audiovisual/plans/" + plan["id"] + "/simulate"
    identifier = client.post(
        path, json={"idempotency_key": "interruption-test-1"}
    ).json()["run_id"]
    with SessionLocal() as db:
        run = db.get(AudiovisualRun, identifier)
        run.state = "running"
        db.commit()
    tasks.execute(SimpleNamespace(request=SimpleNamespace(retries=3)), identifier)
    with SessionLocal() as db:
        assert db.get(AudiovisualRun, identifier).error == "worker_interrupted"
    assert (
        client.post(path, json={"idempotency_key": "interruption-test-2"}).status_code
        == 202
    )


def test_environment_cannot_enable_real_calls(prepared, monkeypatch):
    from app.config import settings

    _, p, plan = prepared
    monkeypatch.setattr(settings(), "av_llm_provider", "external-selected")
    monkeypatch.setattr(settings(), "av_visual_provider", "external-selected")
    monkeypatch.setattr(settings(), "av_voice_provider", "external-selected")
    monkeypatch.setattr(settings(), "av_per_video_budget_micro_usd", 1000000)
    result = simulate(
        plan["content"], p["script"]["content"]["evidence_ids"], "external-config-check"
    )
    assert (
        result["metrics"]["billed_micro_usd"] == 0 and not result["real_video_created"]
    )
    assert all(s["provider"] == "mock-local" for s in result["stages"])
    assert any(e.get("code") == "real_calls_blocked" for e in result["provider_events"])


def test_media_reference_and_rights_cannot_be_forged(prepared):
    from app.audiovisual.contracts import MediaAsset

    client, _, plan = prepared
    asset = {
        "id": "media-test",
        "kind": "image",
        "reference": "mock://safe/asset",
        "evidence_ids": plan["content"]["scenes"][0]["evidence_ids"],
        "rights": {
            "origin": "Test fixture",
            "license": "unknown",
            "verified_by": "someone-else",
        },
    }
    for reference in [
        "file:///etc/passwd",
        "http://example.com/image",
        "https://127.0.0.1/image",
        "https://169.254.169.254/image",
        "https://user:password@example.com/image",
    ]:
        with pytest.raises(ValidationError):
            MediaAsset.model_validate({**asset, "reference": reference})
    plan["content"]["scenes"][0]["assets"] = [asset]
    assert (
        client.put(
            "/api/audiovisual/plans/" + plan["id"], json={"plan": plan["content"]}
        ).status_code
        == 422
    )


def test_orphan_cleanup_preserves_plans_and_can_recover(prepared):
    from datetime import timedelta
    from app.models import now

    client, _, plan = prepared
    path = "/api/audiovisual/plans/" + plan["id"] + "/simulate"
    identifier = client.post(
        path, json={"idempotency_key": "orphaned-test-001"}
    ).json()["run_id"]
    with SessionLocal() as db:
        run = db.get(AudiovisualRun, identifier)
        run.heartbeat_at = now() - timedelta(minutes=20)
        db.commit()
    tasks.maintenance()
    with SessionLocal() as db:
        assert db.get(AudiovisualRun, identifier).error == "simulation_expired"
        assert db.get(AudiovisualPlan, plan["id"])
    assert (
        client.post(path, json={"idempotency_key": "orphaned-test-002"}).status_code
        == 202
    )
