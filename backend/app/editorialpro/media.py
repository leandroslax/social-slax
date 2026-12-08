"""Authorized local media only. Reuse the bounded FFmpeg runner, never network inputs."""

import hashlib
import json
import math
import re
from pathlib import Path
from datetime import datetime, timezone
from fastapi import HTTPException
from ..config import settings
from ..production35.render import run
from ..reshare48.models import ReshareSource
from ..reshare48 import service as legacy
from .youtube import BoundaryError


def root():
    p = Path(settings().media_root) / "editorialpro"
    if not p.is_absolute() or p.is_symlink():
        raise BoundaryError("invalid_workspace_storage")
    try:
        p.mkdir(parents=True, exist_ok=True, mode=0o700)
    except OSError:
        raise BoundaryError("workspace_storage_unavailable") from None
    return p.resolve()


def source_guard(db, identifier):
    source = db.get(ReshareSource, identifier)
    if not source:
        raise HTTPException(404, "Mídia não encontrada neste ambiente.")
    ok, _ = legacy.rights_ok(source)
    if not ok or source.rights_status != "confirmed":
        raise BoundaryError("media_rights_not_confirmed")
    p = Path(source.path)
    base = Path(settings().reshare_root)
    if (
        not base.is_absolute()
        or base.is_symlink()
        or p.is_symlink()
        or p.resolve() != (base / source.id / "source.mp4").resolve()
        or not p.is_file()
    ):
        raise BoundaryError("media_outside_workspace")
    if not p.resolve().is_relative_to(base.resolve()):
        raise BoundaryError("media_outside_workspace")
    h = hashlib.sha256()
    with p.open("rb") as f:
        for part in iter(lambda: f.read(1024 * 1024), b""):
            h.update(part)
    if h.hexdigest() != source.sha256:
        raise BoundaryError("source_hash_changed")
    return source, p


def authorized_transcript(transcript, source, platform=None):
    if transcript.source_hash != source.sha256:
        raise BoundaryError("transcript_source_changed")
    proof = transcript.provenance
    expiry = proof.get("expires_at")
    if expiry:
        d = datetime.fromisoformat(expiry)
        if not d.tzinfo or d <= datetime.now(timezone.utc):
            raise BoundaryError("media_authorization_expired")
    if platform and platform not in proof.get("platforms", []):
        raise BoundaryError("platform_not_authorized")


def probe(path, checkpoint=lambda: None):
    cfg = settings()
    data = json.loads(
        run(
            [
                cfg.av35_ffprobe,
                "-v",
                "error",
                "-protocol_whitelist",
                "file,pipe",
                "-show_streams",
                "-show_format",
                "-of",
                "json",
                str(path),
            ],
            path.parent,
            15,
            checkpoint,
        )
    )
    duration = float(data.get("format", {}).get("duration", 0))
    video = next(
        (s for s in data.get("streams", []) if s.get("codec_type") == "video"), None
    )
    if (
        not math.isfinite(duration)
        or not 0 < duration <= 7200
        or not video
        or not set(data["format"].get("format_name", "").split(",")) & {"mov", "mp4"}
    ):
        raise BoundaryError("invalid_or_oversize_media")
    return data, duration, video


def signals(path, folder, checkpoint):
    data, duration, video = probe(path, checkpoint)
    audio = any(s.get("codec_type") == "audio" for s in data["streams"])
    limit = min(duration, 600)
    result = {
        "duration": duration,
        "width": video.get("width"),
        "height": video.get("height"),
        "audio_present": audio,
        "analyzed_seconds": limit,
        "partial": duration > limit,
        "engine": "ffmpeg-signals",
        "semantic_understanding": False,
        "diarization": "unavailable",
        "silences": [],
        "scenes": [],
    }
    tool = settings().av35_ffmpeg
    if audio:
        run(
            [
                tool,
                "-nostdin",
                "-v",
                "info",
                "-threads",
                "1",
                "-protocol_whitelist",
                "file,pipe",
                "-i",
                str(path),
                "-t",
                str(limit),
                "-vn",
                "-af",
                "silencedetect=noise=-35dB:d=0.5",
                "-f",
                "null",
                "-",
            ],
            folder,
            120,
            checkpoint,
        )
        log = (folder / "process.stderr").read_text(errors="replace")[-1000000:]
        result["silences"] = [
            float(x) for x in re.findall(r"silence_end: ([0-9.]+)", log)
        ][:500]
        wav = folder / "audio.wav"
        run(
            [
                tool,
                "-nostdin",
                "-v",
                "error",
                "-threads",
                "1",
                "-protocol_whitelist",
                "file,pipe",
                "-i",
                str(path),
                "-t",
                str(limit),
                "-vn",
                "-ac",
                "1",
                "-ar",
                "16000",
                "-y",
                str(wav),
            ],
            folder,
            120,
            checkpoint,
        )
        result["audio_extracted"] = True
    run(
        [
            tool,
            "-nostdin",
            "-v",
            "info",
            "-threads",
            "1",
            "-filter_threads",
            "1",
            "-protocol_whitelist",
            "file,pipe",
            "-i",
            str(path),
            "-t",
            str(limit),
            "-vf",
            "fps=1,scale=320:-2,select=gt(scene\\,0.35),showinfo",
            "-an",
            "-f",
            "null",
            "-",
        ],
        folder,
        180,
        checkpoint,
    )
    log = (folder / "process.stderr").read_text(errors="replace")[-1000000:]
    result["scenes"] = [float(x) for x in re.findall(r"pts_time:([0-9.]+)", log)][:500]
    return result


def _ass_time(value):
    cs = round(max(0, value) * 100)
    return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"


def captions(segments, start, end, brand):
    # No ASS override commands from untrusted transcripts.
    def text(value):
        return re.sub(r"[{}\\\r\n\x00-\x1f]", " ", value).strip()

    header = "[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\n[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, Bold, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV\n"
    header += f"Style: Default,{brand['font']},{brand['subtitle_size']},&H00FFFFFF,&H00000000,-1,1,3,1,2,80,80,240\n[Events]\nFormat: Layer, Start, End, Style, Text\n"
    ass = []
    srt = []
    for s in segments:
        a = max(s["start"], start) - start
        b = min(s["end"], end) - start
        if b <= a:
            continue
        value = text(s["text"])
        ass.append(f"Dialogue: 0,{_ass_time(a)},{_ass_time(b)},Default,{value}")

        def st(v):
            ms = round(v * 1000)
            return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"

        srt.append(f"{len(srt) + 1}\n{st(a)} --> {st(b)}\n{value}\n")
    return header + "\n".join(ass) + "\n", "\n".join(srt)


def render(path, transcript, brand, start, end, folder, preview, checkpoint):
    data, source_duration, _ = probe(path, checkpoint)
    if not 0 <= start < end <= source_duration + 0.05 or end - start > 60.01:
        raise BoundaryError("invalid_clip_interval")
    duration = min(end - start, 6) if preview else end - start
    width, height = (540, 960) if preview else (1080, 1920)
    ass, srt = captions(transcript.segments, start, start + duration, brand)
    (folder / "captions.ass").write_text(ass)
    (folder / "captions.srt").write_text(srt)
    (folder / "brand.txt").write_text(brand["name"][:24])
    (folder / "cta.txt").write_text(__import__("textwrap").fill(brand["cta"], width=48))
    logo = brand.get("logo_id")
    if logo:
        from uuid import UUID

        src = root() / "brands" / brand["_brand_id"] / (str(UUID(logo)) + ".png")
        if not src.is_file() or hashlib.sha256(
            src.read_bytes()
        ).hexdigest() != brand.get("logo_sha256"):
            raise BoundaryError("brand_logo_integrity")
        (folder / "logo.png").write_bytes(src.read_bytes())
    # cwd and file basenames are generated by the server, never interpolated from user paths.
    if brand["framing"] == "fit":
        vf = (
            "scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color="
            + brand["primary"].replace("#", "0x")
        )
    else:
        vf = "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920"
    x = "w-text_w-50" if brand["watermark"].endswith("r") else "50"
    y = "180" if brand["watermark"].startswith("t") else "h-160"
    vf += f",setsar=1,drawtext=textfile=brand.txt:expansion=none:fontcolor=white:fontsize=40:x={x}:y={y},ass=captions.ass"
    if brand["cta"] and brand["cta_seconds"] and not preview:
        vf += f",drawtext=textfile=cta.txt:expansion=none:fontcolor=white:fontsize=30:box=1:boxcolor=black@0.65:boxborderw=12:x=(w-text_w)/2:y=h-100:enable='gte(t,{max(0, duration - min(brand['cta_seconds'], duration * 0.15))})'"
    vf += f",scale={width}:{height}"
    tool = settings().av35_ffmpeg
    cmd = [
        tool,
        "-nostdin",
        "-v",
        "error",
        "-threads",
        "1",
        "-filter_threads",
        "1",
        "-protocol_whitelist",
        "file,pipe",
        "-ss",
        str(start),
        "-i",
        str(path),
    ]
    if not any(s.get("codec_type") == "audio" for s in data["streams"]):
        cmd += ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
    if logo:
        idx = 1 if any(s.get("codec_type") == "audio" for s in data["streams"]) else 2
        cmd += ["-i", "logo.png"]
        lx = "W-w-30" if brand["watermark"].endswith("r") else "30"
        ly = "100" if brand["watermark"].startswith("t") else "H-h-100"
        filters = [
            "-filter_complex_threads",
            "1",
            "-filter_complex",
            f"[0:v]{vf}[base];[{idx}:v]scale={int(width * 0.14)}:-1[logo];[base][logo]overlay={lx}:{ly}:repeatlast=1[v]",
            "-map",
            "[v]",
        ]
    else:
        filters = ["-vf", vf, "-map", "0:v:0"]
    cmd += [
        "-t",
        str(duration),
        *filters,
        "-map",
        "0:a:0"
        if any(s.get("codec_type") == "audio" for s in data["streams"])
        else "1:a:0",
        "-af",
        "loudnorm=I=-16:TP=-1.5:LRA=11",
        "-c:v",
        "libx264",
        "-threads",
        "1",
        "-preset",
        "veryfast",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "160k",
        "-fs",
        "67108864",
        "-movflags",
        "+faststart",
        "-y",
        "video.mp4",
    ]
    run(cmd, folder, 240, checkpoint)
    out = folder / "video.mp4"
    info, actual, v = probe(out, checkpoint)
    audio = next((s for s in info["streams"] if s["codec_type"] == "audio"), {})
    if (
        v.get("width") != width
        or v.get("height") != height
        or v.get("codec_name") != "h264"
        or audio.get("codec_name") != "aac"
        or abs(actual - duration) > 0.2
    ):
        raise BoundaryError("render_quality_check_failed")
    run(
        [
            tool,
            "-nostdin",
            "-v",
            "error",
            "-threads",
            "1",
            "-protocol_whitelist",
            "file,pipe",
            "-i",
            str(out),
            "-f",
            "null",
            "-",
        ],
        folder,
        90,
        checkpoint,
    )
    return {
        "engine": "ffmpeg-real",
        "width": width,
        "height": height,
        "duration": actual,
        "video_codec": "h264",
        "audio_codec": "aac",
        "bytes": out.stat().st_size,
        "sha256": hashlib.sha256(out.read_bytes()).hexdigest(),
        "preview": preview,
        "review": "pending",
        "published": False,
        "synthetic_audio_added": not any(
            s.get("codec_type") == "audio" for s in data["streams"]
        ),
    }
