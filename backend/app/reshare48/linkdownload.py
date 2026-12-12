"""Bounded public-link ingestion; never grants publication rights."""
import hashlib
import json
import os
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace
from sqlalchemy import select
from ..models import User
from ..viral47.links import video_link
from ..viral47.errors import ViralError
from ..editorialpro.youtube import BoundaryError
from .models import ReshareSource
from . import service

LIMIT = 200 * 1024 * 1024
PROXY = "http://download-proxy:8080"

def canonical(value):
    try: url, platform = video_link(value)
    except ViralError: raise BoundaryError("supported_public_video_link_required") from None
    if platform not in ("youtube", "instagram", "tiktok", "twitter") or "mock.invalid" in url:
        raise BoundaryError("supported_public_video_link_required")
    return url, platform

def enabled():
    return os.environ.get("LINK_DOWNLOAD_ENABLED") == "true"

def key(url): return hashlib.sha256(url.encode()).hexdigest()

def download(url, folder, checkpoint):
    process = subprocess.Popen(
        [sys.executable, "-m", "app.reshare48.linkrunner", url, str(folder), PROXY],
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        start_new_session=True,
        env={"PATH": os.environ.get("PATH", "/usr/local/bin:/usr/bin:/bin"), "HOME": str(folder), "LANG": "C.UTF-8", "PYTHONPATH": "/app"},
    )
    started = time.monotonic()
    try:
        while process.poll() is None:
            checkpoint()
            if time.monotonic() - started > 300: raise BoundaryError("download_timeout")
            if sum(p.stat().st_size for p in folder.iterdir() if p.is_file()) > LIMIT + 1024 * 1024:
                raise BoundaryError("file_too_large")
            time.sleep(1)
        checkpoint()
        result_path = folder / "result.json"
        if process.returncode or not result_path.is_file() or result_path.stat().st_size > 4096:
            raise BoundaryError("download_unavailable")
        result = json.loads(result_path.read_text())
        if not result.get("ok"):
            raise BoundaryError(result.get("error", "download_unavailable"))
        return result
    finally:
        if process.poll() is None:
            os.killpg(process.pid, signal.SIGKILL)
        process.wait(timeout=10)

def execute(db, job, checkpoint):
    if not enabled(): raise BoundaryError("link_download_disabled")
    url, platform = canonical(job.payload["url"])
    old = db.scalar(select(ReshareSource).where(ReshareSource.url == url).order_by(ReshareSource.created_at).limit(1))
    if old: return {"source_id": old.id, "reused": True, "published": False}
    root = service._root()
    # Fixed overall storage ceiling for automatic imports, in addition to per-file limits.
    usage = sum(p.stat().st_size for p in root.rglob("*") if p.is_file())
    if usage + 2 * LIMIT > 5 * 1024**3: raise BoundaryError("download_storage_quota")
    with tempfile.TemporaryDirectory(prefix=".link-", dir=root) as temp:
        folder = Path(temp)
        info = download(url, folder, checkpoint)
        path = folder / "video.mp4"
        if not path.is_file() or path.is_symlink() or not 0 < path.stat().st_size <= LIMIT:
            raise BoundaryError("file_too_large")
        duration, width, height = service.probe(path)
        if min(width, height) > 1080 or max(width, height) > 1920:
            raise BoundaryError("video_resolution_limit")
        if not 0 < duration <= 180.1: raise BoundaryError("duration_limit_180_seconds")
        checkpoint()
        user = db.get(User, job.created_by)
        data = SimpleNamespace(title=info["title"], author=info["author"], license="", evidence="", rights_class="third_party_unauthorized", theme="", caption="", original_url=url)
        with path.open("rb") as handle:
            source = service.import_upload(db, user, SimpleNamespace(file=handle), data)
        service._audit(db, user, "reshare.link_downloaded", source.id, {"platform": platform, "job_id": job.id, "rights_granted": False})
        db.commit()
        return {"source_id": source.id, "platform": platform, "rights_status": "pending", "published": False}
