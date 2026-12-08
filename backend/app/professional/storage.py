"""Private managed files, bounded inspection, no user paths or shell commands."""

import contextlib
import fcntl
import hashlib
import os
import re
import tempfile
from pathlib import Path
from ..config import settings
from ..audiovisual.compositor import probe, RenderError


def root():
    path = Path(settings().pro_media_root)
    if path.is_symlink():
        raise ValueError("invalid_storage_root")
    path.mkdir(parents=True, exist_ok=True, mode=0o700)
    return path.resolve()


@contextlib.contextmanager
def lock():
    path = root() / "storage.lock"
    fd = os.open(path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "w") as file:
        try:
            fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise ValueError("media_busy") from None
        try:
            yield
        finally:
            fcntl.flock(file, fcntl.LOCK_UN)


def available(additional):
    files = list(root().iterdir())
    if (
        len(files) > 2000
        or sum(p.stat().st_size for p in files if p.is_file()) + additional
        > settings().pro_storage_quota_mb * 1024**2
    ):
        raise ValueError("media_quota_exceeded")


def path_for(name):
    if not re.fullmatch(
        r"[a-zA-Z0-9_-]{1,90}\.(mp4|mov|mp3|png|jpg|pdf|txt|srt|ass)", name
    ):
        raise ValueError("invalid_managed_name")
    path = root() / name
    if path.is_symlink() or not path.is_file():
        raise ValueError("missing_managed_file")
    return path


def inspect(path, kind):
    with path.open("rb") as file:
        head = file.read(32)
    if kind == "proof":
        if head.startswith(b"\x89PNG\r\n\x1a\n"):
            return {"mime": "image/png", "extension": "png"}
        if head.startswith(b"\xff\xd8\xff"):
            return {"mime": "image/jpeg", "extension": "jpg"}
        if head.startswith(b"%PDF-"):
            return {"mime": "application/pdf", "extension": "pdf"}
        raise ValueError("unsupported_proof_format")
    if kind == "video" and (len(head) < 12 or head[4:8] != b"ftyp"):
        raise ValueError("invalid_video_container")
    try:
        data = probe(path)
    except (RenderError, ValueError, KeyError):
        raise ValueError("invalid_media") from None
    streams = data.get("streams", [])
    duration = float(data.get("format", {}).get("duration", 0))
    if not 0 < duration <= 60:
        raise ValueError("duration_limit_60s")
    if kind == "video":
        video = next((s for s in streams if s.get("codec_type") == "video"), None)
        if (
            not video
            or video.get("codec_name") not in ("h264", "hevc", "mpeg4")
            or len(streams) > 4
        ):
            raise ValueError("unsupported_video_codec")
        audio = next((s for s in streams if s.get("codec_type") == "audio"), {})
        from fractions import Fraction
        try:
            fps = float(Fraction(video.get("avg_frame_rate", "0/1")))
        except (ValueError, ZeroDivisionError):
            fps = 0
        return {
            "audio_codec": audio.get("codec_name"),
            "audio_sample_rate": int(audio.get("sample_rate", 0)),
            "audio_bit_rate": int(audio.get("bit_rate", 0)),
            "video_bit_rate": int(video.get("bit_rate", 0)),
            "fps": fps,
            "duration": duration,
            "width": video["width"],
            "height": video["height"],
            "mime": "video/quicktime" if head[8:12] == b"qt  " else "video/mp4",
            "extension": "mov" if head[8:12] == b"qt  " else "mp4",
            "codec": video["codec_name"],
        }
    if not any(s.get("codec_type") == "audio" for s in streams):
        raise ValueError("invalid_audio")
    return {"duration": duration, "mime": "audio/mpeg", "extension": "mp3"}


def save_bytes(data, identifier, kind):
    if not data or len(data) > settings().pro_upload_max_mb * 1024**2:
        raise ValueError("size_limit")
    with lock():
        available(len(data))
        fd, name = tempfile.mkstemp(prefix="pending-", dir=root())
        pending = Path(name)
        try:
            with os.fdopen(fd, "wb") as file:
                file.write(data)
            info = inspect(pending, kind)
            final = root() / (identifier + "." + info["extension"])
            if final.exists():
                raise ValueError("immutable_artifact_exists")
            os.rename(pending, final)
            return final.name, hashlib.sha256(data).hexdigest(), info
        finally:
            pending.unlink(missing_ok=True)
