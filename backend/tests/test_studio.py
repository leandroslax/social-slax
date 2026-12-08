import json
from pathlib import Path
from types import SimpleNamespace
from datetime import timedelta
import os

import httpx
import pytest
from sqlalchemy import select, func

from app.db import SessionLocal
from app.models import now
from app.config import settings
from app.intelligence.models import Source, Trend
from app.intelligence.feeds import parse_feed
from app.intelligence.service import ingest, RIGHTS
from app.studio import ai, router, tasks
from app.studio.models import Production, VideoJob
from app.studio.render import chunks, stamp, RenderError
from app.studio.service import safe_file

NARRATION = (
    "Segundo a fonte consultada, a universidade divulgou informações sobre atividades abertas à comunidade. "
    "O comunicado apresenta uma oportunidade para acompanhar iniciativas locais e conhecer os canais oficiais de informação. "
    "Este resumo usa apenas o trecho disponível na notícia e não confirma detalhes que não foram publicados. "
    "Antes de decidir participar, consulte a reportagem original para conferir datas, condições e eventuais atualizações. "
    "A equipe editorial deve revisar o contexto, as fontes e a narração antes de aprovar qualquer versão deste conteúdo."
)


@pytest.fixture
def studio(admin, monkeypatch, tmp_path):
    monkeypatch.setattr(settings(), "media_root", str(tmp_path / "media"))
    monkeypatch.setattr(router, "dispatch", lambda job: None)
    with SessionLocal() as db:
        s = Source(
            id="studio-source",
            name="Fonte de teste",
            feed_url="https://news.example.com/feed/",
            publisher_group="Universidade de teste",
            region="Santa Catarina",
            rights_notes=RIGHTS,
        )
        db.add(s)
        db.flush()
        xml = b"<rss><channel><item><title>Florianopolis recebe atividades culturais abertas</title><link>https://news.example.com/cultura</link><description>Comunicado original de teste local.</description></item></channel></rss>"
        ingest(db, s, parse_feed(xml, s.feed_url))
        db.commit()
        tid = db.scalar(select(Trend.id))
    p = admin.post("/api/studio/productions", json={"trend_id": tid})
    assert p.status_code == 201
    return admin, p.json()


def content(p):
    return {
        "title": "Atividades culturais na universidade",
        "description": "Descrição para revisão editorial.",
        "presentation": "Conheça o contexto na fonte original.",
        "hashtags": ["#SantaCatarina"],
        "narration": NARRATION,
        "evidence_ids": [p["sources"][0]["id"]],
    }


def save(client, p, **kwargs):
    response = client.put(
        "/api/studio/productions/" + p["id"] + "/script",
        json={
            "version": p["version"],
            "content": content(p),
            "duration_seconds": 45,
            "watermark": "Social SLAX",
            **kwargs,
        },
    )
    assert response.status_code == 200, response.json()
    return response.json()


def test_creation_dedup_versions_and_stale(studio):
    client, p = studio
    assert p["state"] == "PENDENTE" and not p["source_verified"]
    assert (
        client.post("/api/studio/productions", json={"trend_id": p["trend_id"]}).json()[
            "id"
        ]
        == p["id"]
    )
    changed = save(client, p)
    assert changed["state"] == "ROTEIRO"
    assert (
        client.put(
            "/api/studio/productions/" + p["id"] + "/script",
            json={"version": p["version"], "content": content(p)},
        ).status_code
        == 409
    )
    again = save(client, changed)
    assert (
        len(again["scripts"]) == 2 and again["script"]["id"] != changed["script"]["id"]
    )
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(Production)) == 1


def test_script_validation_and_evidence(studio):
    client, p = studio
    data = content(p)
    data["evidence_ids"] = ["invented"]
    assert (
        client.put(
            "/api/studio/productions/" + p["id"] + "/script",
            json={"version": p["version"], "content": data},
        ).status_code
        == 422
    )
    data = content(p)
    data["narration"] = "Muito curto."
    assert (
        client.put(
            "/api/studio/productions/" + p["id"] + "/script",
            json={"version": p["version"], "content": data},
        ).status_code
        == 422
    )
    assert (
        client.put(
            "/api/studio/productions/" + p["id"] + "/script",
            json={
                "version": p["version"],
                "content": content(p),
                "duration_seconds": 100,
            },
        ).status_code
        == 422
    )


def test_render_queue_and_no_implicit_approval(studio, monkeypatch):
    client, p = studio
    p = save(client, p)
    response = client.post(
        f"/api/studio/productions/{p['id']}/render", json={"version": p["version"]}
    )
    assert response.status_code == 202

    def render(*args, **kwargs):
        return {"video": "artifacts/test/video.mp4"}, {
            "verified_at_render": False,
            "duration_seconds": 45,
        }

    monkeypatch.setattr(tasks, "render", render)
    tasks.produce(
        SimpleNamespace(request=SimpleNamespace(retries=0)), response.json()["job_id"]
    )
    p = client.get("/api/studio/productions/" + p["id"]).json()
    assert p["state"] == "REVISAO"
    assert (
        client.post(
            f"/api/studio/productions/{p['id']}/decision/approve",
            json={
                "version": p["version"],
                "watched": True,
                "notes": "Revisei toda a prévia e os metadados de teste.",
            },
        ).status_code
        == 422
    )
    response = client.post(
        f"/api/studio/productions/{p['id']}/decision/reject",
        json={
            "version": p["version"],
            "notes": "A fonte ainda não foi confirmada pela equipe.",
        },
    )
    assert response.json()["state"] == "REJEITADO"


def test_explicit_approval_and_edits_revoke_current_status(studio, monkeypatch):
    client, p = studio
    p = save(client, p)
    with SessionLocal() as db:
        prod = db.get(Production, p["id"])
        j = VideoJob(
            production_id=p["id"],
            script_id=prod.script_id,
            kind="render",
            state="succeeded",
            files={"video": "artifacts/test/video.mp4"},
            metrics={"verified_at_render": True},
        )
        db.add(j)
        db.flush()
        prod.state = "REVISAO"
        prod.artifact_job_id = j.id
        db.commit()
    monkeypatch.setattr(router, "source_verified", lambda *a: True)
    assert (
        client.post(
            f"/api/studio/productions/{p['id']}/decision/approve",
            json={
                "version": p["version"],
                "watched": False,
                "notes": "Exemplo de revisão humana em transação local.",
            },
        ).status_code
        == 422
    )
    p = client.post(
        f"/api/studio/productions/{p['id']}/decision/approve",
        json={
            "version": p["version"],
            "watched": True,
            "notes": "Exemplo de revisão humana em transação local.",
        },
    ).json()
    assert p["state"] == "APROVADO" and len(p["decisions"]) == 1
    p = save(client, p)
    assert (
        p["state"] == "ROTEIRO"
        and len(p["decisions"]) == 1
        and p["artifact_job_id"] is None
    )


def test_media_files_auth_path_and_ranges(studio):
    client, p = studio
    root = Path(settings().media_root)
    folder = root / "artifacts" / "test"
    folder.mkdir(parents=True)
    (folder / "video.mp4").write_bytes(b"0123456789")
    with SessionLocal() as db:
        j = VideoJob(
            production_id=p["id"],
            kind="render",
            state="succeeded",
            files={"video": "artifacts/test/video.mp4", "audio": "../../outside"},
        )
        db.add(j)
        db.commit()
        jid = j.id
    response = client.get(
        f"/api/studio/files/{jid}/video", headers={"Range": "bytes=2-4"}
    )
    assert response.status_code == 206 and response.content == b"234"
    assert client.get(f"/api/studio/files/{jid}/audio").status_code == 404
    assert client.get(f"/api/studio/files/{jid}/unknown").status_code == 404
    client.post("/api/auth/logout", json={})
    assert client.get(f"/api/studio/files/{jid}/video").status_code == 401


def test_rbac(studio):
    client, p = studio
    client.post(
        "/api/users",
        json={
            "name": "Leitor",
            "email": "reader@example.com",
            "password": "reader-password-long",
            "role": "viewer",
        },
    )
    client.post("/api/auth/logout", json={})
    client.post(
        "/api/auth/login",
        json={"email": "reader@example.com", "password": "reader-password-long"},
    )
    assert client.get("/api/studio/productions").status_code == 200
    assert (
        client.post(
            "/api/studio/productions", json={"trend_id": p["trend_id"]}
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/api/studio/productions/{p['id']}/script", json={"version": p["version"]}
        ).status_code
        == 403
    )


def test_failures_recovery_and_storage_retention(studio, monkeypatch):
    client, p = studio
    p = save(client, p)
    monkeypatch.setattr(
        tasks,
        "render",
        lambda *a, **k: (_ for _ in ()).throw(RenderError("media_timeout")),
    )
    jid = client.post(
        f"/api/studio/productions/{p['id']}/render", json={"version": p["version"]}
    ).json()["job_id"]
    tasks.produce(SimpleNamespace(request=SimpleNamespace(retries=0)), jid)
    p = client.get("/api/studio/productions/" + p["id"]).json()
    assert p["state"] == "ERRO" and p["last_error"] == "media_timeout"
    assert (
        client.post(
            f"/api/studio/productions/{p['id']}/render", json={"version": p["version"]}
        ).status_code
        == 202
    )
    root = Path(settings().media_root)
    expired = root / "tmp" / "expired"
    expired.mkdir(parents=True)
    (expired / "temp").write_text("temporary")
    old = (now() - timedelta(days=5)).timestamp()
    os.utime(expired, (old, old))
    approved = root / "artifacts" / "approved"
    approved.mkdir(parents=True)
    (approved / "video.mp4").write_bytes(b"approved")
    tasks.maintenance()
    assert not expired.exists() and (approved / "video.mp4").exists()


def test_script_qwen_contract(studio, monkeypatch):
    _, p = studio
    result = content(p)

    def reply(request):
        if request.url.path == "/v1/models":
            return httpx.Response(200, json={"data": [{"id": "Qwen-existing"}]})
        return httpx.Response(
            200,
            json={
                "choices": [{"message": {"content": json.dumps(result)}}],
                "usage": {"prompt_tokens": 100, "completion_tokens": 200},
            },
        )

    monkeypatch.setattr(
        ai.qwen,
        "client",
        lambda: httpx.Client(
            transport=httpx.MockTransport(reply), base_url="http://local"
        ),
    )
    generated, model, usage, _ = ai.generate_script(p["sources"])
    assert (
        generated["narration"] == NARRATION
        and model == "Qwen-existing"
        and usage["completion_tokens"] == 200
    )
    result["evidence_ids"] = ["invented"]
    with pytest.raises(ai.qwen.QwenError, match="qwen_invalid_script"):
        ai.generate_script(p["sources"])


def test_subtitle_chunking_and_path_isolation(studio):
    assert stamp(65.234) == "00:01:05,234"
    assert all(len(part.split()) <= 8 for part in chunks(NARRATION))
    with pytest.raises(ValueError):
        safe_file("/etc/passwd")


def test_resource_wait_remains_queued(studio, monkeypatch):
    client, p = studio
    p = save(client, p)
    jid = client.post(
        f"/api/studio/productions/{p['id']}/render", json={"version": p["version"]}
    ).json()["job_id"]
    from app import security

    security.cache.set("radar:qwen-lock", "another-job", ex=900)

    class Retry(Exception):
        pass

    def retry(**kwargs):
        raise Retry()

    with pytest.raises(Retry):
        tasks.produce(
            SimpleNamespace(request=SimpleNamespace(retries=0), retry=retry), jid
        )
    with SessionLocal() as db:
        j = db.get(VideoJob, jid)
        assert j.state == "queued" and j.error == "waiting_capacity"


def test_old_brief_approval_does_not_verify_updated_sources(studio):
    from app.models import Brief, User
    from app.studio.service import source_verified

    client, p = studio
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.role == "admin"))
        prod = db.get(Production, p["id"])
        trend = db.get(Trend, prod.trend_id)
        brief = Brief(
            title="Revisão editorial anterior",
            category="Geral",
            status="approved",
            created_by=user.id,
            verified_by=user.id,
            reviewed_by=user.id,
            sources=[s["url"] for s in prod.source_snapshot],
            updated_at=now() - timedelta(days=1),
        )
        db.add(brief)
        db.flush()
        trend.brief_id = brief.id
        db.flush()
        assert not source_verified(db, prod)
        brief.updated_at = now() + timedelta(seconds=1)
        db.flush()
        assert source_verified(db, prod)
        trend.verification = "contradictory"
        assert not source_verified(db, prod)


def test_qwen_rejects_long_verbatim_excerpt(studio, monkeypatch):
    _, p = studio
    sources = [dict(p["sources"][0], excerpt=NARRATION[:300])]
    result = content(p)

    def reply(request):
        if request.url.path == "/v1/models":
            return httpx.Response(200, json={"data": [{"id": "Qwen-existing"}]})
        return httpx.Response(
            200, json={"choices": [{"message": {"content": json.dumps(result)}}]}
        )

    monkeypatch.setattr(
        ai.qwen,
        "client",
        lambda: httpx.Client(
            transport=httpx.MockTransport(reply), base_url="http://local"
        ),
    )
    with pytest.raises(ai.qwen.QwenError, match="qwen_invalid_script"):
        ai.generate_script(sources)


def test_qwen_diagnostics_do_not_disclose_output(studio, monkeypatch):
    _, p = studio
    result = content(p)
    result["narration"] = " ".join(["palavra"] * 56)

    def reply(request):
        if request.url.path == "/v1/models":
            return httpx.Response(200, json={"data": [{"id": "Qwen-existing"}]})
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {"content": json.dumps(result)},
                        "finish_reason": "stop",
                    }
                ],
                "usage": {"prompt_tokens": 100, "completion_tokens": 200},
            },
        )

    monkeypatch.setattr(
        ai.qwen,
        "client",
        lambda: httpx.Client(
            transport=httpx.MockTransport(reply), base_url="http://local"
        ),
    )
    with pytest.raises(ai.ScriptValidationError) as caught:
        ai.generate_script(p["sources"])
    metrics = caught.value.metrics
    assert metrics["validation_rule"] == "schema"
    assert metrics["narration_words"] == 56
    assert metrics["schema_errors"] == [{"field": "narration", "type": "value_error"}]
    assert result["narration"] not in json.dumps(metrics)
    result["narration"] = NARRATION
    result["evidence_ids"] = ["invented"]
    with pytest.raises(ai.ScriptValidationError) as caught:
        ai.generate_script(p["sources"])
    assert caught.value.metrics["validation_rule"] == "unknown_evidence"


def test_media_manifest_counts_its_final_size(studio, monkeypatch):
    from app.studio import render as media

    root = Path(settings().media_root)
    directory = root / "artifacts" / "metrics-test"
    directory.mkdir(parents=True)
    (directory / "video.mp4").write_bytes(b"media-test-data")
    (directory / "manifest.json").write_text(json.dumps({"metrics": {}, "sources": []}))
    files = {
        "video": "artifacts/metrics-test/video.mp4",
        "manifest": "artifacts/metrics-test/manifest.json",
    }
    monkeypatch.setattr(
        media, "_render", lambda *a, **k: (files, {"processing_ms": 100})
    )
    returned, metrics = media.render()
    assert metrics["artifact_bytes"] == sum(
        (root / p).stat().st_size for p in returned.values()
    )
    assert json.loads((directory / "manifest.json").read_text())["metrics"] == metrics


def test_invalid_qwen_job_preserves_safe_diagnostics(studio, monkeypatch):
    client, p = studio
    monkeypatch.setattr(settings(), "editor_chat_qwen_authorized", True)
    monkeypatch.setattr(router.provider, "readiness", lambda: True)
    diagnostic = {
        "validation_rule": "schema",
        "narration_words": 56,
        "schema_errors": [{"field": "narration", "type": "value_error"}],
    }

    def invalid(*args, **kwargs):
        raise ai.ScriptValidationError("schema", diagnostic)

    monkeypatch.setattr(tasks, "generate_script", invalid)
    response = client.post(
        f"/api/studio/productions/{p['id']}/script", json={"version": p["version"]}
    )
    assert response.status_code == 202
    identifier = response.json()["job_id"]
    tasks.produce(SimpleNamespace(request=SimpleNamespace(retries=0)), identifier)
    with SessionLocal() as db:
        job = db.get(VideoJob, identifier)
        production = db.get(Production, p["id"])
        assert job.state == "failed" and job.error == "qwen_invalid_script"
        assert job.metrics == diagnostic
        assert production.state == "ERRO" and production.script_id is None


@pytest.mark.parametrize("authorized,ready", [(False, True), (True, False)])
def test_script_blocked_before_mutation_or_job(studio, monkeypatch, authorized, ready):
    client, p = studio
    p = save(client, p)
    before = client.get(f"/api/studio/productions/{p['id']}").json()
    monkeypatch.setattr(settings(), "editor_chat_qwen_authorized", authorized)
    def readiness():
        assert authorized, "Unauthorized Qwen must not be contacted"
        return ready
    monkeypatch.setattr(router.provider, "readiness", readiness)
    status = client.get("/api/studio/status").json()
    assert status == {"qwen_authorized": authorized, "qwen_available": False,
                      "manual_script_available": True, "publishing_enabled": False}
    response = client.post(f"/api/studio/productions/{p['id']}/script", json={"version": p["version"]})
    assert response.status_code == 409
    assert client.get(f"/api/studio/productions/{p['id']}").json() == before
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(VideoJob)) == 0


def link_reviewed_brief(p, status="approved"):
    from app.models import Brief, User
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.role == "admin"))
        brief = Brief(title="Pauta aprovada vinculada", summary="Resumo curto sem complementos.",
                      category="Geral", status=status, verified_by=user.id, reviewed_by=user.id,
                      created_by=user.id, sources=[s["url"] for s in p["sources"]],
                      updated_at=now() + timedelta(seconds=1))
        db.add(brief)
        db.flush()
        db.get(Trend, p["trend_id"]).brief_id = brief.id
        db.commit()
        return brief.id


def test_brief_draft_is_linked_read_only_and_preserves_script(studio):
    client, p = studio
    p = save(client, p)
    bid = link_reviewed_brief(p)
    path = f"/api/studio/productions/{p['id']}"
    before = client.get(path).json()
    expected = {"brief_id": bid, "version": 1, "status": "approved",
                "production_version": p["version"], "title": "Pauta aprovada vinculada",
                "narration": "Resumo curto sem complementos."}
    assert client.get(path + "/brief-draft").json() == expected
    assert client.get(path + "/brief-draft").json() == expected
    assert client.get(path).json() == before
    assert before["linked_brief_id"] == bid
    assert client.get("/api/studio/productions").json()[0]["linked_brief_id"] == bid
    assert client.get("/api/studio/productions/unrelated/brief-draft").status_code == 404
    client.post("/api/auth/logout", json={})
    assert client.get(path + "/brief-draft").status_code == 401
    assert client.get("/api/studio/status").status_code == 401


@pytest.mark.parametrize("status", ["draft", "rejected"])
def test_brief_draft_requires_approved_brief(studio, status):
    client, p = studio
    link_reviewed_brief(p, status)
    assert client.get(f"/api/studio/productions/{p['id']}/brief-draft").status_code == 409


@pytest.mark.parametrize("change", ["fingerprint", "unverified", "incompatible", "stale", "contradictory", "missing"])
def test_brief_draft_rejects_changed_or_unreviewed_sources(studio, change):
    from app.models import Brief
    client, p = studio
    bid = link_reviewed_brief(p)
    with SessionLocal() as db:
        brief = db.get(Brief, bid)
        if change == "fingerprint":
            db.get(Production, p["id"]).source_fingerprint = "changed"
        elif change == "unverified":
            brief.verified_by = None
        elif change == "incompatible":
            brief.sources = ["https://unrelated.example.com/"]
        elif change == "stale":
            brief.updated_at = now() - timedelta(days=1)
        elif change == "contradictory":
            db.get(Trend, p["trend_id"]).verification = "contradictory"
        else:
            db.get(Trend, p["trend_id"]).brief_id = None
        db.commit()
    response = client.get(f"/api/studio/productions/{p['id']}/brief-draft")
    assert response.status_code == (404 if change == "missing" else 409)
    assert "Resumo curto" not in response.text


def test_brief_draft_editor_allowed_viewer_forbidden(studio):
    from app.models import User
    client, p = studio
    link_reviewed_brief(p)
    path = f"/api/studio/productions/{p['id']}/brief-draft"
    with SessionLocal() as db:
        db.scalar(select(User)).role = "editor"
        db.commit()
    assert client.get(path).status_code == 200
    with SessionLocal() as db:
        db.scalar(select(User)).role = "viewer"
        db.commit()
    assert client.get(path).status_code == 403


def test_poster_command_seeks_after_fade_and_limits_png_threads(monkeypatch, tmp_path):
    from app.studio import render as media
    calls = []
    monkeypatch.setattr(media, "command", lambda args, cwd: calls.append((args, cwd)))
    media.extract_poster(tmp_path)
    cmd, directory = calls[0]
    assert directory == tmp_path
    assert cmd[cmd.index("-ss") + 1] == "1"
    assert cmd[cmd.index("-frames:v") + 1] == "1"
    assert cmd[-3:] == ["-threads", "1", "poster.png"]


def test_real_poster_is_after_fade_without_changing_video(tmp_path):
    import hashlib
    import shutil
    import subprocess
    from app.studio import render as media
    if not shutil.which("ffmpeg"):
        pytest.skip("FFmpeg unavailable; real poster extraction not validated")
    video = tmp_path / "video.mp4"
    subprocess.run([
        "ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=white:s=160x90:r=10:d=2",
        "-vf", "fade=t=in:st=0:d=0.25", "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-threads", "1", "-filter_threads", "1", str(video),
    ], check=True, capture_output=True, timeout=30)
    before = hashlib.sha256(video.read_bytes()).digest()
    media.extract_poster(tmp_path)
    assert hashlib.sha256(video.read_bytes()).digest() == before
    # Decode the actual delivered PNG: frame zero would have near-zero luminance.
    pixels = subprocess.check_output([
        "ffmpeg", "-v", "error", "-threads", "1", "-i", str(tmp_path / "poster.png"),
        "-vf", "format=gray", "-frames:v", "1", "-threads", "1", "-f", "rawvideo", "pipe:1",
    ], timeout=30)
    assert pixels and sum(pixels) / len(pixels) > 200
