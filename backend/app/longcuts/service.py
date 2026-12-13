"""Long video cutter: upload, plan and render vertical clips with watermark."""
import re
import hashlib
import shutil
import subprocess
from pathlib import Path

from sqlalchemy import select

from ..config import settings
from ..models import Audit, now, uid
from ..reshare48.service import ASSET, FONT, FRAME
from .models import LongClip, LongVideo

MAX_SECONDS = 60
MIN_SECONDS = 5


def root():
    path = Path(settings().longcuts_root)
    path.mkdir(parents=True, exist_ok=True)
    return path


def probe(path):
    proc = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=width,height",
         "-select_streams", "v:0", "-of", "default=nw=1", str(path)],
        capture_output=True, text=True,
    )
    duration, width, height = 0.0, 0, 0
    for line in proc.stdout.splitlines():
        key, _, value = line.partition("=")
        if key == "duration":
            duration = float(value or 0)
        elif key == "width":
            width = int(value or 0)
        elif key == "height":
            height = int(value or 0)
    return duration, width, height


def upload(db, user, file, title):
    limit = settings().longcuts_max_gb * 1024 ** 3
    video = LongVideo(id=uid(), title=title[:200] or "Vídeo longo", created_by=user.id)
    folder = root() / video.id
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / "source.mp4"
    size = 0
    with target.open("wb") as out:
        while True:
            chunk = file.file.read(4 * 1024 * 1024)
            if not chunk:
                break
            size += len(chunk)
            if size > limit:
                out.close()
                shutil.rmtree(folder, ignore_errors=True)
                raise ValueError("file_too_large")
            out.write(chunk)
    duration, width, height = probe(target)
    if duration <= 0:
        shutil.rmtree(folder, ignore_errors=True)
        raise ValueError("invalid_video")
    video.path = str(target)
    video.size = size
    video.duration = duration
    video.width = width
    video.height = height
    video.status = "uploaded"
    db.add(video)
    db.add(Audit(actor_id=user.id, action="longcuts.uploaded", target_id=video.id,
                 details={"duration": duration, "size": size}))
    db.commit()
    return video


def import_file(db, user, file, title, source_url=""):
    video = upload(db, user, file, title)
    video.source_url = source_url[:500]
    db.commit()
    return video


def plan(db, user, video, count, seconds, scene_aware=False, speech_aware=False, captions=False, fit='crop'):
    if count not in (3, 4, 5, 10):
        raise ValueError("invalid_count")
    if not MIN_SECONDS <= seconds <= MAX_SECONDS:
        raise ValueError("invalid_seconds")
    if count * seconds > video.duration:
        raise ValueError("video_too_short_for_plan")
    # remove previous clips for a re-plan
    for old in db.scalars(select(LongClip).where(LongClip.video_id == video.id)):
        db.delete(old)
    db.commit()
    step = video.duration / count
    clips = []
    for index in range(count):
        center = step * (index + 0.5)
        start = max(0.0, min(video.duration - seconds, center - seconds / 2))
        clip = LongClip(id=uid(), video_id=video.id, position=index, start=round(start, 2),
                        end=round(min(video.duration, start + seconds), 2), status="queued")
        db.add(clip)
        clips.append(clip)
    video.stage = "queued"
    video.progress = 0
    video.fit_mode = fit if fit in ("crop","blur","pad") else "crop"
    video.scene_aware = bool(scene_aware)
    video.speech_aware = bool(speech_aware)
    video.captions = bool(captions)
    video.status = "processing"
    db.commit()
    return clips


def detect_scenes(video, limit=200):
    proc = subprocess.run(
        ["ffmpeg", "-nostdin", "-v", "info", "-i", video.path,
         "-vf", "fps=2,scale=320:-2,select='gt(scene,0.30)',showinfo",
         "-an", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    times = []
    for line in proc.stderr.splitlines():
        if "pts_time:" in line:
            try:
                times.append(float(line.split("pts_time:")[1].split()[0]))
            except (IndexError, ValueError):
                continue
    return sorted(set(times))[:limit]


def _apply_scenes(db, video, clips):
    scenes = detect_scenes(video)
    if len(scenes) < 2:
        return
    seconds = clips[0].end - clips[0].start
    for index, clip in enumerate(clips):
        pos = min(len(scenes) - 1, round((index + 0.5) * len(scenes) / len(clips)))
        start = max(0.0, min(video.duration - seconds, scenes[pos] - seconds / 2))
        clip.start = round(start, 2)
        clip.end = round(min(video.duration, start + seconds), 2)
    db.commit()


def _srt(segments, clip, path):
    def stamp(value):
        ms = int(round(value * 1000))
        h, ms = divmod(ms, 3600000)
        m, ms = divmod(ms, 60000)
        sec, ms = divmod(ms, 1000)
        return f"{h:02d}:{m:02d}:{sec:02d},{ms:03d}"
    lines, index = [], 1
    for seg in segments:
        start, end = max(seg["start"], clip.start), min(seg["end"], clip.end)
        if end - start < 0.3:
            continue
        lines.append(f"{index}\n{stamp(start - clip.start)} --> {stamp(end - clip.start)}\n{seg['text']}\n")
        index += 1
    path.write_text("\n".join(lines), encoding="utf8")
    return path if lines else None


def _apply_speech(clips, segments):
    if len(segments) < len(clips):
        return
    seconds = clips[0].end - clips[0].start
    for index, clip in enumerate(clips):
        seg = segments[min(len(segments) - 1, round((index + 0.5) * len(segments) / len(clips)))]
        start = max(0.0, seg["start"] - seconds / 3)
        clip.start = round(start, 2)
        clip.end = round(start + seconds, 2)


def _poster(video, clip):
    target = Path(video.path).parent / (clip.id + ".jpg")
    subprocess.run(
        ["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", f"{min(video.duration - 0.1, clip.start + 1):.2f}",
         "-i", video.path, "-frames:v", "1", "-vf", "scale=540:-2", "-q:v", "3", str(target)],
        check=True, capture_output=True, text=True,
    )
    return target


def _render(video, clip, preview=False, srt=None):
    folder = Path(video.path).parent
    suffix = ".preview.mp4" if preview else ".mp4"
    target = folder / f"{clip.id}{suffix}"
    fit = getattr(video, "fit_mode", "crop")
    if fit == "blur":
        base = ("[0:v]split=2[bg0][fg0];"
                "[bg0]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=20:2[bg];"
                "[fg0]scale=1080:-2[fg];"
                "[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1[base]")
    elif fit == "pad":
        base = "[0:v]scale=1080:-2,pad=1080:1920:(ow-iw)/2:(oh-ih)/2:black,setsar=1[base]"
    else:
        base = "[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1[base]"
    title = re.sub(r"[^\x00-\uFFFF]", "", (video.title or "Corte"))[:26].rstrip() + "…" if len((video.title or "")) > 26 else re.sub(r"[^\x00-\uFFFF]", "", (video.title or "Corte"))
    title_path = folder / (clip.id + ".title.txt")
    title_path.write_text(title, encoding="utf8")
    graph = (base + ";[1:v]scale=1080:1920[frame];[base][frame]overlay=0:0[ov];"
             f"[ov]drawtext=fontfile={FONT}:textfile={title_path}:expansion=none:fontsize=40:fontcolor=white:x=192:y=116")
    if srt:
        graph += ",subtitles=" + str(srt).replace(":", "\\:") + ":force_style='Fontsize=20,PrimaryColour=&HFFFFFF&'"
    if preview:
        graph += ",scale=540:960"
    graph += "[v]"
    cmd = [
        "ffmpeg", "-nostdin", "-v", "error", "-y",
        "-ss", f"{clip.start:.2f}", "-t", f"{clip.end - clip.start:.2f}", "-i", video.path,
        "-i", str(FRAME),
        "-filter_complex_threads", "1", "-filter_complex", graph, "-map", "[v]", "-map", "0:a?",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "27" if preview else "20", "-threads", "1",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart",
        str(target),
    ]
    try:
        subprocess.run(cmd, check=True, capture_output=True, text=True)
    except subprocess.CalledProcessError as exc:
        raise RuntimeError((exc.stderr or "ffmpeg falhou")[-600:]) from exc
    return target


def render_all(db, video_id):
    video = db.get(LongVideo, video_id)
    if not video:
        return
    clips = list(db.scalars(select(LongClip).where(LongClip.video_id == video.id).order_by(LongClip.position)))
    total = len(clips)
    video.stage = "transcribing" if (getattr(video, "speech_aware", False) or getattr(video, "captions", False)) else "rendering"
    video.progress = 0
    db.commit()
    segments = None
    if getattr(video, "speech_aware", False) or getattr(video, "captions", False):
        from .whisper import transcribe
        segments = transcribe(video.path)
        if len(segments) > 1:
            db.commit()
    video.stage = "rendering"
    db.commit()
    if getattr(video, "speech_aware", False) and segments:
        _apply_speech(clips, segments)
    elif getattr(video, "scene_aware", False):
        _apply_scenes(db, video, clips)
    failed = False
    for clip in clips:
        if clip.status == "done":
            continue
        try:
            srt = _srt(segments or [], clip, Path(video.path).parent / (clip.id + ".srt")) if getattr(video, "captions", False) else None
            clip.path = str(_render(video, clip, preview=False, srt=srt))
            clip.preview_path = str(_render(video, clip, preview=True, srt=srt))
            _poster(video, clip)
            clip.status = "done"
            video.progress = int(100 * sum(1 for item in clips if item.status == "done") / max(1, total))
        except Exception as exc:
            clip.status = "failed"
            clip.error = str(exc)[:500]
            failed = True
        db.commit()
    video.progress = int(100 * sum(1 for item in clips if item.status == "done") / max(1, total))
    video.stage = "done" if not failed else "failed"
    video.status = "done" if not failed else "failed"
    video.error = "" if not failed else "Alguns cortes falharam."
    db.commit()
