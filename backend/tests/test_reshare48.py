"""Phase 4.8: import, rights gate, render pipeline, approval and export."""

from pathlib import Path

import pytest

from sqlalchemy import select

from app.db import SessionLocal
from app.models import User

FIXTURE = Path(__file__).parent / "fixtures" / "sample.mp4"


def upload(client, rights_class="own", evidence="", title="Vídeo de teste"):
    return client.post(
        "/api/reshare48/sources",
        files={"file": ("sample.mp4", FIXTURE.read_bytes(), "video/mp4")},
        data={
            "title": title, "author": "@r4dar", "license": "autoral",
            "evidence": evidence, "rights_class": rights_class,
            "theme": "brasil", "caption": "Conteúdo de teste",
        },
    )


def make_job(client, source_id, config=None, template="reels"):
    return client.post(
        f"/api/reshare48/sources/{source_id}/jobs",
        json={"template": template, "config": config or {"subtitle": "Legenda de teste"}},
    )


def test_upload_own_is_confirmed(admin):
    body = upload(admin).json()
    assert body["rights_class"] == "own"
    assert body["rights_status"] == "confirmed"
    assert body["sha256"] and body["bytes"] > 0


def test_job_renders_in_test_mode(admin, monkeypatch):
    from app.reshare48 import service
    monkeypatch.setattr(service, "has_ffmpeg", lambda: False)
    source = upload(admin).json()
    job = make_job(admin, source["id"]).json()
    assert job["status"] == "done"
    assert job["state"] == "rendered"
    assert job["engine"].startswith("simulated")
    assert job["has_output"] is True


def test_preview_is_served(admin):
    source = upload(admin).json()
    job = make_job(admin, source["id"]).json()
    response = admin.get(f"/api/reshare48/jobs/{job['id']}/preview")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("video/mp4")


def test_editorial_suggestions(admin):
    source = upload(admin).json()
    job = make_job(admin, source["id"]).json()
    editorial = job["editorial"]
    assert editorial["engine"] == "local-heuristic"
    assert editorial["title"]
    assert editorial["hashtags"]
    assert "revisar" in editorial["disclaimer"].lower()
    assert isinstance(editorial["cuts"], list)


def test_own_content_approve_and_export(admin):
    source = upload(admin).json()
    job = make_job(admin, source["id"]).json()
    approved = admin.post(f"/api/reshare48/jobs/{job['id']}/approve", json={})
    assert approved.status_code == 200 and approved.json()["state"] == "approved"
    exported = admin.post(f"/api/reshare48/jobs/{job['id']}/export", json={})
    assert exported.status_code == 200 and exported.json()["state"] == "exported"
    assert exported.json()["published"] is False


def test_unauthorized_cannot_be_approved(admin):
    source = upload(admin, rights_class="third_party_unauthorized").json()
    job = make_job(admin, source["id"]).json()
    response = admin.post(f"/api/reshare48/jobs/{job['id']}/approve", json={})
    assert response.status_code == 409
    assert response.json()["detail"] == "rights_required_before_approval"


def test_authorized_requires_confirmation_and_evidence(admin):
    source = upload(admin, rights_class="authorized").json()
    job = make_job(admin, source["id"]).json()
    assert admin.post(f"/api/reshare48/jobs/{job['id']}/approve", json={}).status_code == 409
    patch = admin.patch(
        f"/api/reshare48/sources/{source['id']}/rights",
        json={"rights_status": "confirmed", "evidence": "Autorização escrita do criador, registrada em teste."},
    )
    assert patch.status_code == 200 and patch.json()["rights"]["ok"] is True
    assert admin.post(f"/api/reshare48/jobs/{job['id']}/approve", json={}).status_code == 200


def test_export_requires_approval(admin):
    source = upload(admin).json()
    job = make_job(admin, source["id"]).json()
    response = admin.post(f"/api/reshare48/jobs/{job['id']}/export", json={})
    assert response.status_code == 409
    assert response.json()["detail"] == "approval_required_before_export"


def test_invalid_watermark_config(admin):
    source = upload(admin).json()
    response = make_job(admin, source["id"], {"watermark": {"opacity": 2}})
    assert response.status_code == 409
    assert "invalid_watermark_opacity" in response.json()["detail"]


def test_invalid_template_rejected(admin):
    source = upload(admin).json()
    response = admin.post(f"/api/reshare48/sources/{source['id']}/jobs", json={"template": "orkut"})
    assert response.status_code == 422


def test_url_import_blocked(admin):
    response = admin.post("/api/reshare48/sources/url", json={"url": "https://mock.invalid/v/1"})
    assert response.status_code == 409
    assert "desabilitado" in response.json()["detail"]


def test_history_lists_jobs(admin):
    source = upload(admin).json()
    make_job(admin, source["id"], template="shorts")
    body = admin.get("/api/reshare48/jobs").json()
    assert body["jobs"] and body["jobs"][0]["template"] == "shorts"


def test_viewer_cannot_upload(admin):
    with SessionLocal() as db:
        db.scalar(select(User)).role = "viewer"
        db.commit()
    assert upload(admin).status_code == 403
    assert admin.get("/api/reshare48/sources").status_code == 403


def test_watermark_only_preserves_media_layout_and_audio(tmp_path):
    import shutil, subprocess, json
    from types import SimpleNamespace
    import pytest
    from app.reshare48.service import build_command
    if not shutil.which('ffmpeg') or not shutil.which('ffprobe'):
        pytest.skip('FFmpeg/ffprobe unavailable; cannot claim real watermark validation')
    source_file=tmp_path/'synthetic-original.mp4'
    subprocess.run(['ffmpeg','-v','error','-y','-f','lavfi','-i','color=c=navy:s=320x180:r=10:d=1','-f','lavfi','-i','sine=frequency=440:duration=1','-c:v','libx264','-pix_fmt','yuv420p','-threads','1','-c:a','aac','-shortest',str(source_file)],check=True,capture_output=True,timeout=30)
    source=SimpleNamespace(path=str(source_file))
    job=SimpleNamespace(id='synthetic-watermark-test',config={'mode':'watermark_only','watermark':{'position':'br','size':16,'opacity':0.6},'zoom':2,'subtitle':'must not appear','header':True,'footer':True})
    for preview in [False,True]:
        cmd,target=build_command(job,source,preview)
        graph=cmd[cmd.index('-vf')+1]
        assert 'Social SLAX' in graph and 'crop' not in graph and 'scale=' not in graph and 'must not appear' not in graph and '-t' not in cmd
        subprocess.run(cmd,check=True,capture_output=True,timeout=30)
        info=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(target)]))
        video=next(s for s in info['streams'] if s['codec_type']=='video')
        assert (video['width'],video['height'])==(320,180) and video['codec_name']=='h264'
        assert any(s['codec_type']=='audio' for s in info['streams'])
        assert abs(float(info['format']['duration'])-1)<0.2


def test_watermark_only_never_simulates_missing_ffmpeg(admin,monkeypatch):
    from app.reshare48 import service
    monkeypatch.setattr(service,'has_ffmpeg',lambda:False)
    source=upload(admin).json()
    r=make_job(admin,source['id'],{'mode':'watermark_only'})
    assert r.status_code==201 and r.json()['status']=='failed' and not r.json()['has_output']
    assert make_job(admin,source['id'],{'mode':'watermark_only','watermark':{'opacity':0}}).status_code==409


@pytest.mark.parametrize("status", ["pending", "refused"])
def test_own_rights_revocation_blocks_approval_export_download(admin, monkeypatch, status):
    from app.reshare48 import service
    monkeypatch.setattr(service, "has_ffmpeg", lambda: False)
    source = upload(admin).json()
    job = make_job(admin, source["id"]).json()
    base = f"/api/reshare48/jobs/{job['id']}"
    assert admin.post(base + "/approve", json={}).status_code == 200
    changed = admin.patch(f"/api/reshare48/sources/{source['id']}/rights", json={"rights_status": status})
    assert changed.status_code == 200 and changed.json()["rights"]["ok"] is False
    assert admin.post(base + "/approve", json={}).json()["detail"] == "rights_required_before_approval"
    assert admin.post(base + "/export", json={}).json()["detail"] == "rights_required_before_export"
    assert admin.get(base + "/download").json()["detail"] == "rights_required_before_download"
    assert admin.get(base).json()["download_url"] is None
    assert admin.get(base + "/preview").status_code == 200


def test_rights_updates_are_admin_only_and_audited_without_evidence(admin):
    from app.models import Audit
    source = upload(admin).json()
    path = f"/api/reshare48/sources/{source['id']}/rights"
    secret = "Sensitive evidence must not enter audit details"
    assert admin.patch(path, json={"rights_status": "refused", "evidence": secret}).status_code == 200
    with SessionLocal() as db:
        event = db.scalar(select(Audit).where(Audit.action == "reshare.rights_updated"))
        assert event.actor_id and event.target_id == source["id"]
        assert event.details["before"]["status"] == "confirmed"
        assert event.details["after"]["status"] == "refused"
        assert secret not in str(event.details)
        db.scalar(select(User)).role = "editor"
        db.commit()
    assert admin.patch(path, json={"rights_status": "confirmed"}).status_code == 403
    with SessionLocal() as db:
        assert len(list(db.scalars(select(Audit).where(Audit.action == "reshare.rights_updated")))) == 1


def test_simulated_export_has_no_final_download(admin, monkeypatch):
    from app.reshare48 import service
    monkeypatch.setattr(service, "has_ffmpeg", lambda: False)
    source = upload(admin).json()
    job = make_job(admin, source["id"]).json()
    base = f"/api/reshare48/jobs/{job['id']}"
    assert admin.post(base + "/approve", json={}).status_code == 200
    body = admin.post(base + "/export", json={}).json()
    assert body["simulated"] is True and body["published"] is False
    assert body["real_output"] is False and body["download_url"] is None
    assert admin.get(base + "/download").status_code == 409


def test_real_download_requires_valid_rights_and_safe_path(admin, monkeypatch, tmp_path):
    from app.reshare48 import service
    from app.reshare48.models import ReshareJob
    monkeypatch.setattr(service, "has_ffmpeg", lambda: False)
    source = upload(admin).json()
    job = make_job(admin, source["id"]).json()
    base = f"/api/reshare48/jobs/{job['id']}"
    # Reuse fixture bytes solely to exercise delivery; this does not validate a render.
    with SessionLocal() as db:
        row = db.get(ReshareJob, job["id"])
        row.engine = "ffmpeg"
        db.commit()
    assert admin.get(base + "/download").status_code == 409
    assert admin.post(base + "/approve", json={}).status_code == 200
    exported = admin.post(base + "/export", json={}).json()
    assert exported["simulated"] is False and exported["published"] is False
    assert exported["download_url"] == base + "/download"
    assert admin.get(base + "/download").status_code == 200
    admin.patch(f"/api/reshare48/sources/{source['id']}/rights", json={"rights_status": "refused"})
    assert admin.get(base + "/download").status_code == 409
    admin.patch(f"/api/reshare48/sources/{source['id']}/rights", json={"rights_status": "confirmed"})
    outside = tmp_path / "outside.mp4"
    outside.write_bytes(b"outside storage")
    from app.config import settings
    link = Path(settings().reshare_root) / "link.mp4"
    link.symlink_to(outside)
    inside = Path(settings().reshare_root) / "inside.mp4"
    inside.write_bytes(b"inside storage")
    inside_link = inside.with_name("inside-link.mp4")
    inside_link.symlink_to(inside)
    for unsafe in (str(outside), str(link), str(inside_link), "relative.mp4"):
        with SessionLocal() as db:
            db.get(ReshareJob, job["id"]).output_path = unsafe
            db.commit()
        assert admin.get(base + "/download").status_code == 409
        assert admin.get(base).json()["download_url"] is None
    admin.cookies.clear()
    assert admin.get(base + "/download").status_code == 401


def test_adapt_command_limits_decoder_filter_and_encoder_threads(tmp_path):
    from types import SimpleNamespace
    from app.reshare48.service import build_command, DEFAULT_CONFIG
    source = SimpleNamespace(path=str(tmp_path / "input.mp4"), author="Source", url="")
    job = SimpleNamespace(id="adapt-command", template="reels", config=DEFAULT_CONFIG)
    for preview in (False, True):
        cmd, _ = build_command(job, source, preview)
        inputs = [i for i, arg in enumerate(cmd) if arg == "-i"]
        assert len(inputs) == 2
        assert all(cmd[i - 2:i] == ["-threads", "1"] for i in inputs)
        assert cmd[cmd.index("-filter_complex_threads") + 1] == "1"
        encoder_threads = max(i for i, arg in enumerate(cmd) if arg == "-threads")
        assert encoder_threads > inputs[-1] and cmd[encoder_threads + 1] == "1"
        assert ("-t" in cmd) is preview
        assert ["-c:a", "aac"] == cmd[cmd.index("-c:a"):cmd.index("-c:a") + 2]
        assert "drawtext" in cmd[cmd.index("-filter_complex") + 1]


def test_adapt_real_render_has_branding_layout_audio_and_duration(tmp_path):
    import json
    import shutil
    import subprocess
    from types import SimpleNamespace
    from app.reshare48.service import build_command, DEFAULT_CONFIG, FONT, ASSET
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        pytest.skip("FFmpeg/ffprobe unavailable; real adapt render not validated")
    if not Path(FONT).is_file() or not ASSET.is_file():
        pytest.skip("Adapt branding font/asset unavailable on this platform")
    source_file = tmp_path / "synthetic-adapt.mp4"
    subprocess.run([
        "ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=navy:s=320x180:r=10:d=1",
        "-f", "lavfi", "-i", "sine=frequency=440:duration=1", "-c:v", "libx264",
        "-pix_fmt", "yuv420p", "-threads", "1", "-c:a", "aac", "-shortest", str(source_file),
    ], check=True, capture_output=True, timeout=30)
    source = SimpleNamespace(path=str(source_file), author="Synthetic test", url="")
    job = SimpleNamespace(id="real-adapt", template="reels", config=DEFAULT_CONFIG)
    for preview in (False, True):
        cmd, target = build_command(job, source, preview)
        graph = cmd[cmd.index("-filter_complex") + 1]
        assert "overlay=" in graph and "drawtext=" in graph
        assert (tmp_path / "header.txt").read_text() == "R4DAR"
        assert "Instagram" in (tmp_path / "footer.txt").read_text()
        subprocess.run(cmd, check=True, capture_output=True, timeout=90)
        info = json.loads(subprocess.check_output([
            "ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(target),
        ], timeout=30))
        video = next(s for s in info["streams"] if s["codec_type"] == "video")
        assert (video["width"], video["height"]) == ((540, 960) if preview else (1080, 1920))
        assert video["codec_name"] == "h264"
        assert int(video["nb_frames"]) == 10
        assert any(s["codec_type"] == "audio" for s in info["streams"])
        assert abs(float(info["format"]["duration"]) - 1) < 0.2


@pytest.mark.parametrize("timeout", [False, True])
def test_render_errors_are_bounded_and_do_not_disclose_paths(admin, monkeypatch, timeout):
    import subprocess
    from app.reshare48 import service
    monkeypatch.setattr(service, "has_ffmpeg", lambda: False)
    source = upload(admin).json()
    job = make_job(admin, source["id"]).json()
    monkeypatch.setattr(service, "has_ffmpeg", lambda: True)
    def fail(cmd, **kwargs):
        assert kwargs["timeout"] == service.RENDER_TIMEOUT_SECONDS
        if timeout:
            raise subprocess.TimeoutExpired(cmd, kwargs["timeout"])
        raise subprocess.CalledProcessError(1, cmd, stderr="secret/path/private.mp4")
    monkeypatch.setattr(service.subprocess, "run", fail)
    response = admin.post(f"/api/reshare48/jobs/{job['id']}/render", json={})
    assert response.status_code == 200
    assert response.json()["status"] == "failed"
    assert response.json()["error"] == ("render_timeout" if timeout else "render_failed")


def test_probe_timeout_is_bounded_and_sanitized(monkeypatch, tmp_path):
    import subprocess
    from app.reshare48 import service
    from app.reshare48.errors import ReshareError
    monkeypatch.setattr(service, "has_ffmpeg", lambda: True)
    monkeypatch.setattr(service.shutil, "which", lambda name: "/test/ffprobe")
    def fail(cmd, **kwargs):
        assert kwargs["timeout"] == service.PROBE_TIMEOUT_SECONDS
        raise subprocess.TimeoutExpired(cmd, kwargs["timeout"])
    monkeypatch.setattr(service.subprocess, "run", fail)
    with pytest.raises(ReshareError, match="^media_probe_timeout$"):
        service.probe(tmp_path / "private.mp4")


@pytest.mark.parametrize("duration,width,height,fmt", [
    ("0", 320, 180, "mov,mp4"), ("NaN", 320, 180, "mov,mp4"),
    ("inf", 320, 180, "mov,mp4"), ("7201", 320, 180, "mov,mp4"),
    ("1", 0, 180, "mov,mp4"), ("1", 320, 0, "mov,mp4"),
    ("1", 320, 180, "matroska,webm"),
])
def test_probe_rejects_invalid_metadata(monkeypatch, tmp_path, duration, width, height, fmt):
    import json
    from types import SimpleNamespace
    from app.reshare48 import service
    from app.reshare48.errors import ReshareError
    monkeypatch.setattr(service, "has_ffmpeg", lambda: True)
    monkeypatch.setattr(service.shutil, "which", lambda name: "/test/ffprobe")
    def run(cmd, **kwargs):
        assert cmd[cmd.index("-protocol_whitelist") + 1] == "file,pipe"
        assert cmd[cmd.index("-format_whitelist") + 1] == "mov"
        assert kwargs["check"] and kwargs["timeout"] == 30
        return SimpleNamespace(stdout=json.dumps({"format": {"duration": duration, "format_name": fmt},
                                                "streams": [{"width": width, "height": height}]}))
    monkeypatch.setattr(service.subprocess, "run", run)
    with pytest.raises(ReshareError, match="^invalid_media_format_or_metadata$"):
        service.probe(tmp_path / "test.mp4")


def test_invalid_upload_rolls_back_and_cleans_only_new_source(admin, monkeypatch):
    from app.reshare48 import service
    from app.reshare48.models import ReshareSource
    from app.config import settings
    from app.reshare48.errors import ReshareError
    monkeypatch.setattr(service, "has_ffmpeg", lambda: False)
    existing = upload(admin).json()
    with SessionLocal() as db:
        original = Path(db.get(ReshareSource, existing["id"]).path)
        original_bytes = original.read_bytes()
    def invalid(path):
        assert path.exists()
        raise ReshareError("media_probe_failed")
    monkeypatch.setattr(service, "probe", invalid)
    response = admin.post("/api/reshare48/sources", files={"file": ("fake.mp4", b"not a video", "video/mp4")})
    assert response.status_code == 409 and response.json()["detail"] == "media_probe_failed"
    with SessionLocal() as db:
        assert list(db.scalars(select(ReshareSource.id))) == [existing["id"]]
    assert original.read_bytes() == original_bytes
    assert [p.name for p in Path(settings().reshare_root).iterdir()] == [existing["id"]]
    collision = Path(settings().reshare_root) / "preexisting-folder"
    collision.mkdir()
    sentinel = collision / "source.mp4"
    sentinel.write_bytes(b"must survive a folder collision")
    monkeypatch.setattr(service, "ReshareSource", lambda **kwargs: ReshareSource(id=collision.name, **kwargs))
    response = upload(admin)
    assert response.status_code == 409 and response.json()["detail"] == "media_import_failed"
    assert sentinel.read_bytes() == b"must survive a folder collision"
    with SessionLocal() as db:
        assert list(db.scalars(select(ReshareSource.id))) == [existing["id"]]


def test_real_probe_rejects_arbitrary_payload(admin):
    import shutil
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        pytest.skip("FFmpeg/ffprobe unavailable; real upload rejection not validated")
    response = admin.post("/api/reshare48/sources", files={"file": ("fake.mp4", b"arbitrary payload", "video/mp4")})
    assert response.status_code == 409 and response.json()["detail"] == "media_probe_failed"
    from app.reshare48.models import ReshareSource
    with SessionLocal() as db:
        assert list(db.scalars(select(ReshareSource))) == []


def test_production_render_requires_real_ffmpeg(admin, monkeypatch):
    from app.reshare48 import service
    from app.reshare48.models import ReshareJob
    from app.config import settings
    monkeypatch.setattr(service, "has_ffmpeg", lambda: False)
    source = upload(admin).json()
    job = make_job(admin, source["id"]).json()
    monkeypatch.setattr(settings(), "environment", "production")
    with SessionLocal() as db:
        row = db.get(ReshareJob, job["id"])
        row.output_path = row.preview_path = ""
        row.engine = ""
        db.commit()
        service.render_job(db, row.id)
        assert row.status == "failed" and row.error == "ffmpeg_required_for_render"
        assert not row.output_path and not row.preview_path and not row.engine


@pytest.mark.parametrize("ffmpeg_available", [False, True])
def test_production_upload_requires_validation_tools_before_reading(admin, monkeypatch, ffmpeg_available):
    from io import BytesIO
    from types import SimpleNamespace
    from app.reshare48 import service
    from app.reshare48.errors import ReshareError
    from app.reshare48.models import ReshareSource
    from app.models import User
    from app.config import settings
    monkeypatch.setattr(settings(), "environment", "production")
    monkeypatch.setattr(service, "has_ffmpeg", lambda: ffmpeg_available)
    monkeypatch.setattr(service.shutil, "which", lambda name: None)
    stream = BytesIO(b"must not be read")
    with SessionLocal() as db:
        user = db.scalar(select(User))
        with pytest.raises(ReshareError, match="^media_validation_tools_required$"):
            service.import_upload(db, user, SimpleNamespace(file=stream), SimpleNamespace(rights_class="own"))
        assert stream.tell() == 0
        assert list(db.scalars(select(ReshareSource))) == []
    assert not Path(settings().reshare_root).exists()


def test_local_upload_simulation_is_identified(admin, monkeypatch):
    from app.reshare48 import service
    monkeypatch.setattr(service, "has_ffmpeg", lambda: False)
    source = upload(admin).json()
    assert source["mode"] == "simulated-no-ffmpeg"


@pytest.mark.parametrize("config", [
    {"watermark": {"opacity": "oops"}}, {"watermark": {"size": None}},
    {"watermark": ["oops"]}, {"watermark": {"position": []}},
    {"watermark": None}, {"watermark": {"opacity": True}},
    {"watermark": {"size": "NaN"}}, {"watermark": {"opacity": "Infinity"}},
    {"zoom": {}}, {"zoom": None}, {"zoom": "NaN"}, {"zoom": True},
    {"subtitle": ["not text"]}, {"subtitle": None}, {"subtitle": "x" * 2001},
    {"header": "false"}, {"footer": 0}, {"credit": []}, {"mode": {}},
])
def test_invalid_render_config_has_no_job_or_audit(admin, monkeypatch, config):
    from app.reshare48 import service
    from app.reshare48.models import ReshareJob
    from app.models import Audit
    monkeypatch.setattr(service, "has_ffmpeg", lambda: False)
    source = upload(admin).json()
    response = make_job(admin, source["id"], config)
    assert response.status_code == 409
    assert response.json()["detail"].startswith("invalid_")
    with SessionLocal() as db:
        assert list(db.scalars(select(ReshareJob))) == []
        assert list(db.scalars(select(Audit).where(Audit.action == "reshare.job_created"))) == []


def test_render_config_accepts_normal_numeric_strings(admin, monkeypatch):
    from app.reshare48 import service
    monkeypatch.setattr(service, "has_ffmpeg", lambda: False)
    source = upload(admin).json()
    response = make_job(admin, source["id"], {"watermark": {"opacity": "0.6", "size": "16"}, "zoom": "1.2"})
    assert response.status_code == 201
    assert response.json()["config"]["watermark"]["opacity"] == 0.6
    assert response.json()["config"]["zoom"] == 1.2
