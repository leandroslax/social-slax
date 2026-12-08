"""One-process, no-network FFmpeg demo engine. Original synthetic visuals/audio only."""

import fcntl
import hashlib
import json
import math
import os
import platform
import re
import shutil
import signal
import subprocess
import time
from fractions import Fraction
from pathlib import Path
from ..config import settings
from .errors import ProductionError


def root():
    path = Path(settings().av35_root)
    if not path.is_absolute() or path.is_symlink():
        raise ProductionError("invalid_demo_root")
    path.mkdir(parents=True, exist_ok=True, mode=0o700)
    return path.resolve()


def run(args, cwd, timeout=90, checkpoint=lambda: None):
    # Only trusted executable/config and fixed argument lists. No shell or URLs.
    start = time.monotonic()
    process = None
    with (cwd / "process.stderr").open("wb") as stderr:
        try:
            process = subprocess.Popen(
                args,
                cwd=cwd,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=stderr,
                start_new_session=True,
            )
            while True:
                try:
                    output, _ = process.communicate(timeout=0.25)
                    checkpoint()
                    if process.returncode:
                        raise ProductionError("local_media_process_failed")
                    if len(output) > 2_000_000:
                        raise ProductionError("local_media_output_limit")
                    return output
                except subprocess.TimeoutExpired:
                    checkpoint()
                    if time.monotonic() - start > timeout:
                        raise ProductionError("local_media_timeout")
        except OSError:
            raise ProductionError("local_media_tool_unavailable") from None
        finally:
            if process and process.poll() is None:
                os.killpg(process.pid, signal.SIGKILL)
                process.communicate()


def probe(path, checkpoint=lambda: None):
    data = json.loads(
        run(
            [
                settings().av35_ffprobe,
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
    if not math.isfinite(duration) or not 0 < duration < 65:
        raise ProductionError("invalid_media_duration")
    return data


class LocalTTS:
    def synthesize(self, text, folder, authorized, checkpoint=lambda: None):
        if not authorized:
            raise ProductionError("local_tts_authorization_required")
        text_file = folder / "speech.txt"
        text_file.write_text(text)
        audio = folder / "speech.wav"
        cfg = settings()
        if cfg.av35_tts == "espeak":
            run(
                [
                    "espeak-ng",
                    "-v",
                    "pt-br",
                    "-s",
                    "155",
                    "-f",
                    str(text_file),
                    "-w",
                    str(audio),
                ],
                folder,
                30,
                checkpoint,
            )
        elif cfg.av35_tts == "macos-say" and platform.system() == "Darwin":
            run(
                [
                    "/usr/bin/say",
                    "-v",
                    "Luciana",
                    "--file-format=WAVE",
                    "--data-format=LEI16@22050",
                    "-r",
                    "155",
                    "-o",
                    str(audio),
                    "-f",
                    str(text_file),
                ],
                folder,
                30,
                checkpoint,
            )
        else:
            raise ProductionError("local_tts_not_configured")
        return audio


def timestamp(value):
    ms = round(value * 1000)
    return (
        f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"
    )


def measured_cues(text, start, spoken, limit):
    # Bound lines on mobile; distribute by word count, not equal slot per group.
    groups = []
    group = []
    for word in text.split():
        if len(word) > 60:
            raise ProductionError("caption_token_too_long")
        if group and (len(group) >= 6 or len(" ".join([*group, word])) > 52):
            groups.append(group)
            group = []
        group.append(word)
    if group:
        groups.append(group)
    if not groups:
        raise ProductionError("empty_caption_text")
    total = sum(len(g) for g in groups)
    cursor = 0
    length = min(spoken, limit)
    cues = []
    for words in groups:
        end = cursor + len(words)
        cues.append(
            {
                "start": round(start + length * cursor / total, 3),
                "end": round(start + length * end / total, 3),
                "text": " ".join(words),
            }
        )
        cursor = end
    return cues


def validate_video(path, duration, checkpoint=lambda: None):
    data = probe(path, checkpoint)
    streams = data.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video"), {})
    audio = next((s for s in streams if s.get("codec_type") == "audio"), {})
    try:
        fps = float(Fraction(video.get("avg_frame_rate", "0/1")))
    except (ValueError, ZeroDivisionError):
        fps = 0
    if not (
        len(streams) == 2
        and video.get("width") == 1080
        and video.get("height") == 1920
        and video.get("codec_name") == "h264"
        and video.get("pix_fmt") == "yuv420p"
        and audio.get("codec_name") == "aac"
        and int(audio.get("sample_rate", 0)) == 48000
        and 23 <= fps <= 60
        and abs(float(data["format"]["duration"]) - duration) < 0.25
    ):
        raise ProductionError("reels_export_quality_failed")
    # Decode every frame: headers alone do not establish an uncorrupted file.
    run(
        [
            settings().av35_ffmpeg,
            "-nostdin",
            "-v",
            "error",
            "-xerror",
            "-threads",
            "1",
            "-protocol_whitelist",
            "file,pipe",
            "-i",
            str(path),
            "-f",
            "null",
            "-",
        ],
        path.parent,
        90,
        checkpoint,
    )
    return {
        "width": 1080,
        "height": 1920,
        "duration": float(data["format"]["duration"]),
        "video_codec": "h264",
        "audio_codec": "aac",
        "fps": fps,
        "full_decode_validated": True,
    }


def render(
    content, identifier, authorize_tts, soundtrack=False, checkpoint=lambda: None
):
    if not re.fullmatch(r"[a-f0-9-]{36}", identifier):
        raise ProductionError("invalid_demo_job_id")
    base = root()
    with (base / "render.lock").open("a") as handle:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise ProductionError("renderer_busy") from None
        try:
            return _render(
                base, content, identifier, authorize_tts, soundtrack, checkpoint
            )
        finally:
            fcntl.flock(handle, fcntl.LOCK_UN)


def _render(base, content, identifier, authorized, soundtrack, checkpoint):
    cfg = settings()
    started = time.monotonic()
    parent_checkpoint = checkpoint

    def checkpoint():
        if time.monotonic() - started > 240:
            raise ProductionError("demo_total_timeout")
        parent_checkpoint()

    checkpoint()
    if (
        sum(p.stat().st_size for p in base.rglob("*") if p.is_file())
        > cfg.av35_quota_mb * 1024**2
        or shutil.disk_usage(base).free < 2 * 1024**3
    ):
        raise ProductionError("demo_storage_capacity")
    work = base / identifier
    work.mkdir(exist_ok=True, mode=0o700)
    if work.is_symlink() or work.resolve().parent != base:
        raise ProductionError("invalid_demo_path")
    seconds = content["duration"]
    sections = content["sections"]
    # Measure all speech first. Allocate scene lengths by actual narration rather
    # than equal slots with silent padding. Reject underfilled real scripts.
    measured = []
    for i, section in enumerate(sections):
        checkpoint()
        folder = work / str(i)
        folder.mkdir(exist_ok=True)
        audio = LocalTTS().synthesize(section["text"], folder, authorized, checkpoint)
        speech = float(probe(audio, checkpoint)["format"]["duration"])
        measured.append((folder, audio, speech))
    total_speech = sum(x[2] for x in measured)
    tempo = total_speech / seconds
    if tempo < 0.8:
        raise ProductionError("script_underfilled_regenerate_more_grounded_text")
    if tempo > 1.8:
        raise ProductionError("speech_too_dense_for_duration")
    cursor = 0.0
    cues = []
    clips = []
    design_scenes = []
    for i, section in enumerate(sections):
        checkpoint()
        folder, audio, speech = measured[i]
        length = speech / tempo
        spoken = length
        cues += measured_cues(section["text"], cursor, spoken, length)
        cursor += length
        clip = folder / "clip.mp4"
        from .design38 import scene

        vf, design = scene(
            folder, content, section, i, len(sections), length, cursor - length
        )
        design_scenes.append(design)
        run(
            [
                cfg.av35_ffmpeg,
                "-nostdin",
                "-v",
                "error",
                "-y",
                "-threads",
                "1",
                "-filter_threads",
                "1",
                "-f",
                "lavfi",
                "-i",
                f"color=c=0x071A19:s=1080x1920:r=24:d={length:.4f}",
                "-protocol_whitelist",
                "file,pipe",
                "-i",
                str(audio),
                "-vf",
                vf,
                "-af",
                f"atempo={tempo:.6f},apad,atrim=0:{length:.4f}",
                "-t",
                str(length),
                "-c:v",
                "libx264",
                "-preset",
                "ultrafast",
                "-crf",
                "27",
                "-threads",
                "1",
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "aac",
                "-b:a",
                "96k",
                "-ar",
                "48000",
                "-ac",
                "2",
                str(clip),
            ],
            folder,
            90,
            checkpoint,
        )
        clips.append(clip)
    checkpoint()
    srt = (
        "\n\n".join(
            f"{i + 1}\n{timestamp(c['start'])} --> {timestamp(c['end'])}\n{c['text']}"
            for i, c in enumerate(cues)
        )
        + "\n"
    )
    (work / "captions.srt").write_text(srt)
    from ..audiovisual.compositor import stamp

    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: Main,DejaVu Sans,50,&H00FFFFFF,&H00B5E481,&H00101010,&H80000000,1,0,0,0,100,100,0,0,1,2,0,2,90,90,400,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = []
    for cue in cues:
        text = re.sub(r"[{}\\\r\n]", " ", cue["text"])
        from .design38 import wrap

        text = wrap(text, 50, 870, balanced=True).replace("\n", r"\N")
        lines.append(
            f"Dialogue: 0,{stamp(cue['start'])},{stamp(cue['end'])},Main,,0,0,0,,{text}"
        )
    (work / "captions.ass").write_text(header + "\n".join(lines) + "\n")
    (work / "clips.txt").write_text(
        "\n".join("file '" + str(p) + "'" for p in clips) + "\n"
    )
    vf = "ass=captions.ass"
    partial = work / "preview.partial.mp4"
    args = [
        cfg.av35_ffmpeg,
        "-nostdin",
        "-v",
        "error",
        "-y",
        "-threads",
        "1",
        "-filter_threads",
        "1",
        "-filter_complex_threads",
        "1",
        "-protocol_whitelist",
        "file,pipe",
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        str(work / "clips.txt"),
    ]
    if soundtrack:
        args += [
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=180:sample_rate=48000",
            "-filter_complex",
            "[1:a]volume=0.008[m];[0:a][m]amix=inputs=2:duration=first:normalize=0[a]",
            "-map",
            "0:v",
            "-map",
            "[a]",
        ]
    args += [
        "-vf",
        vf,
        "-t",
        str(seconds),
        "-c:v",
        "libx264",
        "-preset",
        "ultrafast",
        "-threads",
        "1",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "96k",
        "-ar",
        "48000",
        "-ac",
        "2",
        "-movflags",
        "+faststart",
        str(partial),
    ]
    run(args, work, 180, checkpoint)
    quality = validate_video(partial, seconds, checkpoint)
    if any(c["end"] > seconds + 0.01 or c["start"] >= c["end"] for c in cues):
        raise ProductionError("invalid_caption_timing")
    checkpoint()
    target = work / "preview.mp4"
    if target.exists():
        raise ProductionError("immutable_demo_already_exists")
    partial.rename(target)
    sha = hashlib.sha256(target.read_bytes()).hexdigest()
    result = {
        "file": str(target.relative_to(base)),
        "design_version": "news38-v1",
        "design_scenes": design_scenes,
        "perceptual_quality_accepted": False,
        "sha256": sha,
        "bytes": target.stat().st_size,
        "quality": quality,
        "caption_timing": "proportional_groups_within_measured_segment_speech_not_word_alignment",
        "pacing": {
            "measured_speech_seconds": total_speech,
            "tempo": tempo,
            "artificial_padding_seconds": 0,
            "scene_lengths": [x[2] / tempo for x in measured],
        },
        "cues": cues,
        "tts": cfg.av35_tts,
        "soundtrack": "original_synthetic_tone" if soundtrack else "none",
        "rights": "original_synthetic_demo_only",
        "synthetic_media": True,
        "synthetic_script": content.get("synthetic", False),
        "demo_only": True,
        "real_video_file_created": True,
        "human_approval": False,
        "publish_enabled": False,
        "paid_calls": 0,
        "processing_ms": round((time.monotonic() - started) * 1000),
    }
    (work / "manifest.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2)
    )
    return result
