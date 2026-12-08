"""Phase 4.5: provider simulator covers failure, timeout and progress."""

from app.config import settings
from test_videoapi39 import create, enabled  # noqa: F401


def ready(client, key, monkeypatch, mode):
    monkeypatch.setattr(settings(), "videoapi_simulate", mode)
    return create(client, key)["id"]


def test_failure_mode(enabled, monkeypatch):  # noqa: F811
    identifier = ready(enabled, "fail-mode-45", monkeypatch, "fail")
    body = enabled.post(f"/api/videoapi/generations/{identifier}/poll", json={}).json()
    assert body["status"] == "failed"
    assert body["error"] == "provider_failed"


def test_timeout_mode_keeps_processing(enabled, monkeypatch):  # noqa: F811
    identifier = ready(enabled, "timeout-mode-45", monkeypatch, "timeout")
    for _ in range(5):
        body = enabled.post(f"/api/videoapi/generations/{identifier}/poll", json={}).json()
    assert body["status"] == "processing"
    assert body["polls"] == 5


def test_progress_increases(enabled, monkeypatch):  # noqa: F811
    identifier = ready(enabled, "progress-mode-45", monkeypatch, "ok")
    first = enabled.post(f"/api/videoapi/generations/{identifier}/poll", json={}).json()
    assert first["status"] == "processing"
    second = enabled.post(f"/api/videoapi/generations/{identifier}/poll", json={}).json()
    assert second["status"] == "ready"
    assert second["result"]["progress"] == 100


def test_retry_recovers_after_failure(enabled, monkeypatch):  # noqa: F811
    identifier = ready(enabled, "retry-mode-45", monkeypatch, "fail")
    failed = enabled.post(f"/api/videoapi/generations/{identifier}/poll", json={}).json()
    assert failed["status"] == "failed"
    monkeypatch.setattr(settings(), "videoapi_simulate", "ok")
    enabled.post(f"/api/videoapi/generations/{identifier}/retry", json={})
    enabled.post(f"/api/videoapi/generations/{identifier}/poll", json={})
    body = enabled.post(f"/api/videoapi/generations/{identifier}/poll", json={}).json()
    assert body["status"] == "ready"
    assert body["attempts"] == 1
