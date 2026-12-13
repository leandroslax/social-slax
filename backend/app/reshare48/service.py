"""Phase 4.8 — import, rights gate, editorial heuristics and FFmpeg render."""

import hashlib
import json
import math
import shutil
import subprocess
import tempfile
import textwrap
from pathlib import Path

from sqlalchemy import select

from ..config import settings
from ..models import Audit, now
from .errors import ReshareError
from .models import ReshareJob, ReshareSource

ASSET = Path(__file__).parent / "assets" / "watermark.png"
FRAME = Path(__file__).parent / "assets" / "frame_amigodosamigos.png"
MASCOT = Path(__file__).parent / "assets" / "mascot-original.png"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
PROBE_TIMEOUT_SECONDS = 30
RENDER_TIMEOUT_SECONDS = 600
TEMPLATES = {
    "reels": ("R4DAR", "Instagram · @r4dar.com.br", "#reels #r4dar"),
    "shorts": ("R4DAR", "YouTube · @r4darbrasil", "#shorts #r4dar"),
    "tiktok": ("R4DAR", "TikTok · em breve", "#tiktok #r4dar"),
    "facebook": ("R4DAR", "Facebook · R4DAR", "#facebook #r4dar"),
}
POSITIONS = {"br", "bl", "tr", "tl"}
RIGHTS_CLASSES = {"own", "licensed", "authorized", "third_party_unauthorized"}
DEFAULT_CONFIG = {
    "watermark": {"position": "tr", "size": 12, "opacity": 0.18, "style": "mascot"},
    "header": True,
    "footer": True,
    "subtitle": "",
    "credit": True,
    "zoom": 1.0,
}


def _root():
    root = Path(settings().reshare_root)
    if not root.is_absolute() or root.is_symlink():
        raise ReshareError('invalid_workspace_media_storage')
    try:
        root.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=root, prefix='.storage-probe-') as probe:
            probe.write(b'1')
        return root
    except OSError:
        # Never escape a tenant's persistent storage into a global temporary folder.
        raise ReshareError('workspace_media_storage_unavailable') from None


def _audit(db, user, action, target, details=None):
    db.add(Audit(actor_id=user.id if user else None, action=action, target_id=target, details=details or {}))


def has_ffmpeg():
    return shutil.which("ffmpeg") is not None


def probe(path):
    if not has_ffmpeg():
        if settings().environment not in ("test", "development"):
            raise ReshareError("media_validation_tools_required")
        return 0.0, 0, 0
    if not shutil.which("ffprobe"):
        raise ReshareError("ffprobe_required_for_media_validation")
    try:
        proc = subprocess.run(
            ["ffprobe", "-v", "error", "-protocol_whitelist", "file,pipe",
             "-format_whitelist", "mov", "-show_entries", "format=duration,format_name:stream=width,height",
             "-select_streams", "v:0", "-of", "json", str(path)],
            capture_output=True, text=True, check=True, timeout=PROBE_TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired:
        raise ReshareError("media_probe_timeout") from None
    except (subprocess.SubprocessError, OSError):
        raise ReshareError("media_probe_failed") from None
    try:
        result = json.loads(proc.stdout)
        fmt = result["format"]
        duration = float(fmt["duration"])
        stream = result["streams"][0]
        width, height = int(stream["width"]), int(stream["height"])
        formats = set(fmt["format_name"].split(","))
        if not formats & {"mov", "mp4"} or not math.isfinite(duration) or not 0 < duration <= 7200 or width <= 0 or height <= 0:
            raise ValueError("invalid_media")
    except (KeyError, IndexError, TypeError, ValueError, OverflowError):
        raise ReshareError("invalid_media_format_or_metadata") from None
    return duration, width, height


def _private_quota(extra=0):
    cfg=settings()
    if not str(cfg.media_root).startswith('/data/workspaces/') and not cfg.db_name.startswith('accounts18_'):
        return
    root=Path(cfg.media_root)
    used=sum(p.stat().st_size for p in root.rglob('*') if p.is_file()) if root.exists() else 0
    if used+extra>cfg.media_quota_mb*1024*1024:
        raise ReshareError('workspace_media_quota')


def import_upload(db, user, file, data):
    if data.rights_class not in RIGHTS_CLASSES:
        raise ReshareError("invalid_rights_class")
    original_url = getattr(data, "original_url", "").strip()
    if original_url:
        from ..viral47.links import video_link
        original_url, _ = video_link(original_url)
    real_media = has_ffmpeg()
    if settings().environment not in ("test", "development") and (
        not real_media or not shutil.which("ffprobe")
    ):
        raise ReshareError("media_validation_tools_required")
    limit = settings().reshare_max_mb * 1024 * 1024
    payload = file.file.read(limit + 1)
    if len(payload) > limit:
        raise ReshareError("file_too_large")
    _private_quota(len(payload))
    digest = hashlib.sha256(payload).hexdigest()
    source = ReshareSource(
        title=data.title, origin="upload", url=original_url, author=data.author, license=data.license,
        evidence=data.evidence, rights_class=data.rights_class,
        rights_status="confirmed" if data.rights_class == "own" else "pending",
        mode="real" if real_media else "simulated-no-ffmpeg", theme=data.theme, caption=data.caption, created_by=user.id,
        bytes=len(payload), sha256=digest,
    )
    folder = None
    created_folder = False
    try:
        db.add(source)
        db.flush()
        folder = _root() / source.id
        # Never overwrite or clean an existing source folder on a collision.
        folder.mkdir(exist_ok=False)
        created_folder = True
        target = folder / "source.mp4"
        target.write_bytes(payload)
        source.path = str(target)
        source.duration, source.width, source.height = probe(target)
        if str(settings().media_root).startswith('/data/workspaces/') or settings().db_name.startswith('accounts18_'):
            if source.duration>180.1 and not (job.config or {}).get('long_form'):raise ReshareError('duration_limit_180_seconds')
            if min(source.width,source.height)>1080 or max(source.width,source.height)>1920:raise ReshareError('video_resolution_limit')
        _audit(db, user, "reshare.source_imported", source.id, {"sha": digest, "class": data.rights_class})
        db.commit()
    except Exception as exc:
        db.rollback()
        if created_folder:
            target.unlink(missing_ok=True)
            folder.rmdir()
        if isinstance(exc, ReshareError):
            raise
        raise ReshareError("media_import_failed") from None
    return source


def rights_ok(source, db=None, platform=None):
    if source is None or source.rights_status != "confirmed":
        return False, "Direitos não confirmados para republicação"
    local_ok = source.rights_class == "own" or (
        source.rights_class in ("licensed", "authorized") and source.evidence.strip()
    )
    if not local_ok:
        return False, "Licença/autorização não confirmada com evidência"
    if db is not None and getattr(source, "url", ""):
        from ..viral47.models import ViralCandidate
        from ..viral47.service import rights_ok as candidate_rights
        candidate = db.scalar(select(ViralCandidate).where(ViralCandidate.url == source.url))
        if candidate is not None:
            intended = {"reels": "instagram", "shorts": "youtube", "tiktok": "tiktok", "facebook": "facebook"}.get(platform, platform)
            if intended is None:
                return False, "Confira autorização do Radar para a plataforma de destino"
            ok, reason = candidate_rights(db, candidate, intended)
            if not ok:
                return False, reason
    return True, "Direitos confirmados para o uso revisado"


def media_file(path):
    """Only serve regular files inside configured media storage, without symlinks."""
    candidate = Path(path or "")
    if not candidate.is_absolute() or any(p.is_symlink() for p in (candidate, *candidate.parents)):
        raise ReshareError("invalid_media_path")
    try:
        resolved = candidate.resolve(strict=True)
        roots = (Path(settings().reshare_root), Path(settings().media_root))
        if not any(root.is_absolute() and resolved.is_relative_to(root.resolve()) for root in roots):
            raise ReshareError("invalid_media_path")
        if not resolved.is_file():
            raise ReshareError("media_file_unavailable")
    except OSError:
        raise ReshareError("media_file_unavailable") from None
    return resolved


def download_file(job, source, db=None):
    if job.state not in ("approved", "exported") or job.status != "done":
        raise ReshareError("approval_required_before_download")
    if not rights_ok(source, db, job.template)[0]:
        raise ReshareError("rights_required_before_download")
    if job.engine != "ffmpeg":
        raise ReshareError("real_render_required_before_download")
    return media_file(job.output_path)


def editorial(source, template):
    tags = TEMPLATES.get(template, TEMPLATES["reels"])[2].split()
    base = (source.title or source.caption or "Vídeo")[:70]
    duration = source.duration or 0
    cuts = []
    if duration >= 20:
        step = duration / 3
        cuts = [{"start": round(i * step, 1), "end": round((i + 1) * step, 1), "hint": f"trecho {i + 1}"} for i in range(3)]
    return {
        "engine": "local-heuristic",
        "title": base,
        "description": f"{base}. Fonte: {source.author or 'não informada'}. Conteúdo adaptado com identidade R4DAR.",
        "hashtags": tags + ([f"#{source.theme}"] if source.theme else []),
        "cuts": cuts,
        "disclaimer": "Sugestões heurísticas: revisar fatos, contexto e direitos antes de publicar.",
        "claims_guard": "Não publicar afirmações não verificadas; crédito à fonte obrigatório.",
    }


def create_job(db, user, source, template, config):
    if str(settings().media_root).startswith('/data/workspaces/') or settings().db_name.startswith('accounts18_'):
        from ..security import limited
        limited('private-render:'+user.id,20,3600)
    if not isinstance(template, str) or template not in TEMPLATES:
        raise ReshareError("invalid_template")
    if config is not None and not isinstance(config, dict):
        raise ReshareError("invalid_render_config")
    merged = {**DEFAULT_CONFIG, **(config or {})}
    if not isinstance(merged.get("mode", "adapt"), str) or merged.get("mode", "adapt") not in ("adapt", "watermark_only"):
        raise ReshareError("invalid_render_mode")
    watermark = merged.get("watermark")
    if not isinstance(watermark, dict):
        raise ReshareError("invalid_watermark_config")
    wm = {**DEFAULT_CONFIG["watermark"], **watermark}
    if not isinstance(wm["position"], str) or wm["position"] not in POSITIONS:
        raise ReshareError("invalid_watermark_position")

    def number(value, code):
        if isinstance(value, bool) or not isinstance(value, (int, float, str)):
            raise ReshareError(code)
        try:
            parsed = float(value)
        except (ValueError, TypeError, OverflowError):
            raise ReshareError(code) from None
        if not math.isfinite(parsed):
            raise ReshareError(code)
        return parsed

    if wm.get("style", "text") not in ("text", "mascot"):
        raise ReshareError("invalid_watermark_style")
    wm["opacity"] = number(wm["opacity"], "invalid_watermark_opacity")
    wm["size"] = number(wm["size"], "invalid_watermark_size")
    if not 0 <= wm["opacity"] <= 1:
        raise ReshareError("invalid_watermark_opacity")
    if not 5 <= wm["size"] <= 60:
        raise ReshareError("invalid_watermark_size")
    if merged.get("mode") == "watermark_only" and wm["opacity"] < 0.1:
        raise ReshareError("visible_watermark_required")
    for flag in ("header", "footer", "credit"):
        if type(merged[flag]) is not bool:
            raise ReshareError("invalid_render_flag")
    if not isinstance(merged["subtitle"], str) or len(merged["subtitle"]) > 2000:
        raise ReshareError("invalid_subtitle")
    merged["zoom"] = max(1.0, min(2.0, number(merged["zoom"], "invalid_zoom")))
    job = ReshareJob(
        source_id=source.id, template=template, config={**merged, "watermark": wm},
        state="draft", status="queued", created_by=user.id,
    )
    db.add(job)
    db.flush()
    _audit(db, user, "reshare.job_created", job.id, {"template": template})
    db.commit()
    return job


def _wrap(value, width):
    return "\n".join(textwrap.wrap(value or "", width=width))


def watermark_only_command(job, source, preview=False):
    """Preserve framing, timeline and audio content; no cropping or new authorship claim."""
    wm = job.config["watermark"]
    if wm.get("style") == "mascot":
        return mascot_command(job, source, preview)
    font = next((p for p in [FONT, "/System/Library/Fonts/Supplemental/Arial.ttf"] if Path(p).is_file()), None)
    if not font:
        raise ReshareError("watermark_font_unavailable")
    coordinates = {"br": ("w-tw-16", "h-th-16"), "bl": ("16", "h-th-16"), "tr": ("w-tw-16", "16"), "tl": ("16", "16")}
    x, y = coordinates[wm["position"]]
    # Text is constant; no user text or arbitrary filter expression enters FFmpeg.
    graph = f"pad=ceil(iw/2)*2:ceil(ih/2)*2,drawtext=fontfile={font}:text='Social SLAX':expansion=none:fontsize=max(12\\,min(72\\,w*{float(wm['size'])}/660)):fontcolor=white@{float(wm['opacity'])}:shadowcolor=black@0.6:shadowx=1:shadowy=1:x={x}:y={y}"
    target = Path(source.path).parent / (job.id + (".preview.mp4" if preview else ".mp4"))
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-y", "-threads", "1", "-i", str(source.path), "-vf", graph,
           "-map", "0:v:0", "-map", "0:a?", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
           "-pix_fmt", "yuv420p", "-threads", "1", "-filter_threads", "1", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart"]
    # Preview retains the whole timeline; it is the watermarked output, not a six-second cut.
    cmd.append(str(target))
    return cmd, target


def mascot_command(job, source, preview=False):
    """Only compositing on video: original logo input remains unchanged."""
    if not MASCOT.is_file():
        raise ReshareError("watermark_mascot_unavailable")
    wm = job.config["watermark"]
    canvas = job.template == 'shorts' and job.config.get('shorts_canvas') is True and source.width > source.height
    base_width = 720 if canvas else source.width
    width = max(24, int(base_width * float(wm["size"]) / 100))
    positions = {"tr": ("W-w-24", "24"), "tl": ("24", "24"),
                 "br": ("W-w-24", "H-h-24"), "bl": ("24", "H-h-24")}
    x, y = positions[wm["position"]]
    base = 'scale=720:1280:force_original_aspect_ratio=decrease,pad=720:1280:(ow-iw)/2:(oh-ih)/2' if canvas else 'pad=ceil(iw/2)*2:ceil(ih/2)*2'
    graph = (f"[0:v]{base}[base];"
             f"[1:v]format=rgba,colorkey=0xe00000:0.32:0.03,lutrgb=r=255:g=255:b=255,"
             f"scale={width}:-1,colorchannelmixer=aa={float(wm['opacity'])}[wm];"
             f"[base][wm]overlay=x={x}:y={y}:format=auto[v]")
    target = Path(source.path).parent / (job.id + (".preview.mp4" if preview else ".mp4"))
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-y", "-threads", "1", "-i", str(source.path),
           "-threads", "1", "-i", str(MASCOT), "-filter_complex_threads", "1", "-filter_complex", graph,
           "-map", "[v]", "-map", "0:a?", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
           "-pix_fmt", "yuv420p", "-threads", "1", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(target)]
    return cmd, target


def _write_srt(segments, path):
    def stamp(value):
        ms = int(round(value * 1000))
        h, ms = divmod(ms, 3600000)
        m, ms = divmod(ms, 60000)
        sec, ms = divmod(ms, 1000)
        return f"{h:02d}:{m:02d}:{sec:02d},{ms:03d}"
    lines = []
    for index, seg in enumerate(segments, start=1):
        text = (seg.get("text") or "").strip()
        if not text or seg["end"] - seg["start"] < 0.25:
            continue
        lines.append(f"{index}\n{stamp(seg['start'])} --> {stamp(seg['end'])}\n{text}\n")
    if not lines:
        return None
    path.write_text("\n".join(lines), encoding="utf8")
    return path


def build_command(job, source, preview=False, srt=None):
    if (job.config or {}).get("mode") == "watermark_only":
        return watermark_only_command(job, source, preview)

    cfg = job.config or {}
    frame_on = bool(cfg.get("frame", True)) and job.template == "shorts"
    wm = cfg.get("watermark") or DEFAULT_CONFIG["watermark"]
    out_dir = Path(source.path).parent
    header = _wrap(TEMPLATES[job.template][0], 30)
    footer = _wrap(TEMPLATES[job.template][1], 38)
    subtitle = _wrap(cfg.get("subtitle") or "", 30)
    credit = _wrap(
        f"Fonte: {source.author or 'não informada'}" + (f" · {source.url}" if source.url else ""),
        60,
    ) if cfg.get("credit", True) else ""
    files = {}
    for name, value in (("header", header), ("footer", footer), ("subtitle", subtitle), ("credit", credit)):
        path = out_dir / f"{name}.txt"
        path.write_text(value, encoding="utf8")
        files[name] = path

    zoom = max(1.0, min(2.0, float(cfg.get("zoom") or 1.0)))
    fit_mode = (cfg.get('fit') or 'crop')
    if fit_mode == 'pad':
        chain = ["scale=1080:-2", "pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=black"]
    else:
        chain = [
            "scale=1080:1920:force_original_aspect_ratio=increase",
            "crop=1080:1920",
        ]
    if zoom > 1.0:
        chain = [f"crop=trunc(iw/{zoom}/2)*2:trunc(ih/{zoom}/2)*2", "scale=1080:1920:force_original_aspect_ratio=increase", "crop=1080:1920"]
    chain.append("setsar=1")
    if cfg.get("header", True) and not frame_on:
        chain += [
            "drawbox=x=0:y=0:w=1080:h=150:color=0x120000@0.55:t=fill",
            f"drawtext=fontfile={FONT}:textfile={files['header']}:expansion=none:fontsize=46:fontcolor=white:x=48:y=50",
        ]
    if subtitle:
        chain.append(
            f"drawtext=fontfile={FONT}:textfile={files['subtitle']}:expansion=none:fontsize=38:"
            "fontcolor=white:box=1:boxcolor=0x000000@0.45:boxborderw=16:x=(w-text_w)/2:y=1480"
        )
    if cfg.get("footer", True) and not frame_on:
        chain += [
            "drawbox=x=0:y=1740:w=1080:h=180:color=0x120000@0.72:t=fill",
            f"drawtext=fontfile={FONT}:textfile={files['footer']}:expansion=none:fontsize=34:fontcolor=white:x=48:y=1772",
        ]
        if credit:
            chain.append(
                f"drawtext=fontfile={FONT}:textfile={files['credit']}:expansion=none:fontsize=22:"
                "fontcolor=0xD8D8D8@0.9:x=48:y=1842"
            )
    if frame_on:
        import re as _re
        title = (cfg.get("short_title") or source.title or "Vídeo")
        if len(title) > 26: title = title[:26].rstrip() + "…"
        title = _re.sub(r"[^\x00-\uFFFF]", "", title).replace("\n", " ")
        title_file = out_dir / (job.id + ".title.txt")
        title_file.write_text(title, encoding="utf8")
        graph = (
            f"[0:v]{','.join(chain)}[base];"
            "[1:v]scale=1080:1920[frame];"
            f"[base][frame]overlay=0:0,drawtext=fontfile={FONT}:textfile={title_file}:expansion=none:fontsize=40:fontcolor=white:x=192:y=116"
        )
    else:
        wm_width = int(1080 * float(wm["size"]) / 100)
        margin = 48
        x, y = {
            "br": (1080 - wm_width - margin, 1920 - margin - 200),
            "bl": (margin, 1920 - margin - 200),
            "tr": (1080 - wm_width - margin, 150 + margin),
            "tl": (margin, 150 + margin),
        }[wm["position"]]
        graph = (
            f"[0:v]{','.join(chain)}[base];"
            f"[1:v]scale={wm_width}:-1,format=rgba,colorchannelmixer=aa={float(wm['opacity'])}[wm];"
            f"[base][wm]overlay=x={x}:y={y}"
        )
    if srt:
        graph += ",subtitles=" + str(srt).replace(":", "\\:") + ":force_style='Fontsize=30,PrimaryColour=&HFFFFFF&,OutlineColour=&H000000&,BorderStyle=1,Outline=2'"
    if preview:
        graph += ",scale=540:960"
    graph += "[v]"

    suffix = ".preview.mp4" if preview else ".mp4"
    target = out_dir / f"{job.id}{suffix}"
    cmd = [
        "ffmpeg", "-nostdin", "-v", "error", "-y", "-threads", "1", "-i", str(source.path),
        "-threads", "1", "-i", str(FRAME if frame_on else ASSET), "-filter_complex_threads", "1",
        "-filter_complex", graph, "-map", "[v]", "-map", "0:a?",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "27" if preview else "20",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
        "-threads", "1",
        "-movflags", "+faststart",
    ]
    if preview:
        cmd += ["-t", "6"]
    cmd.append(str(target))
    return cmd, target


def render_job(db, job_id):
    job = db.get(ReshareJob, job_id)
    if not job:
        return
    source = db.get(ReshareSource, job.source_id)
    job.status = "running"
    job.progress = 10
    db.commit()
    try:
        _private_quota(max(source.bytes*3,4*1024*1024))
        if not has_ffmpeg() and (job.config or {}).get("mode") == "watermark_only":
            raise ReshareError("ffmpeg_required_for_watermark_only")
        if not has_ffmpeg():
            if settings().environment not in ("test", "development"):
                raise ReshareError("ffmpeg_required_for_render")
            out = Path(source.path).parent / f"{job.id}.mp4"
            shutil.copyfile(source.path, out)
            job.output_path = str(out)
            job.preview_path = str(out)
            job.engine = "simulated-no-ffmpeg"
            job.status = "done"
            job.progress = 100
            job.state = "rendered"
        else:
            srt = None
            if (job.config or {}).get('captions'):
                try:
                    from ..speech.whisper import transcribe
                    segments = transcribe(source.path)
                    if segments:
                        srt = _write_srt(segments, Path(source.path).parent / (job.id + '.srt'))
                except Exception:
                    srt = None
            cmd, target = build_command(job, source, preview=False, srt=srt)
            subprocess.run(cmd, check=True, capture_output=True, text=True, timeout=RENDER_TIMEOUT_SECONDS)
            pcmd, preview = build_command(job, source, preview=True)
            if (job.config or {}).get("mode") == "watermark_only":
                shutil.copyfile(target, preview)
            else:
                subprocess.run(pcmd, check=True, capture_output=True, text=True, timeout=RENDER_TIMEOUT_SECONDS)
            job.output_path = str(target)
            job.preview_path = str(preview)
            job.engine = "ffmpeg"
            job.status = "done"
            job.progress = 100
            job.state = "rendered"
    except Exception as exc:
        job.status = "failed"
        # Public job diagnostics must not expose subprocess arguments or storage paths.
        if isinstance(exc, subprocess.TimeoutExpired):
            job.error = "render_timeout"
        elif isinstance(exc, ReshareError) and str(exc) in {
            "ffmpeg_required_for_watermark_only", "watermark_font_unavailable",
            "ffmpeg_required_for_render", "watermark_mascot_unavailable", "workspace_media_quota",
        }:
            job.error = str(exc)
        else:
            job.error = "render_failed"
    db.commit()


def approve(db, user, job, source):
    if job.status != "done":
        raise ReshareError("render_required_before_approval")
    ok, reason = rights_ok(source, db, job.template)
    if not ok:
        raise ReshareError("rights_required_before_approval")
    job.state = "approved"
    job.approved_by = user.id
    job.approved_at = now()
    _audit(db, user, "reshare.approved", job.id, {"template": job.template})
    db.commit()
    return job


def export(db, user, job, source):
    if job.state != "approved":
        raise ReshareError("approval_required_before_export")
    ok, _ = rights_ok(source, db, job.template)
    if not ok:
        raise ReshareError("rights_required_before_export")
    if job.engine == "ffmpeg":
        media_file(job.output_path)
    job.state = "exported"
    _audit(db, user, "reshare.exported", job.id, {"engine": job.engine, "published": False})
    db.commit()
    return job


def history(db, source_id=None):
    stmt = select(ReshareJob).order_by(ReshareJob.created_at.desc()).limit(50)
    if source_id:
        stmt = select(ReshareJob).where(ReshareJob.source_id == source_id).order_by(ReshareJob.created_at.desc())
    return list(db.scalars(stmt))
