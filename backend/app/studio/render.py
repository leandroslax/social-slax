"""Offline, bounded TTS and original typographic video; never executes a shell."""

import json
from contextvars import ContextVar
import threading
import os
import re
import resource
import shutil
import subprocess
import textwrap
import time
import wave
from pathlib import Path

from ..config import settings

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


class RenderError(Exception):
    pass


_meter = ContextVar("media_meter", default=None)


def _sample_child(pid, stop, metrics):
    previous = None
    ticks = os.sysconf("SC_CLK_TCK")
    while not stop.wait(0.1):
        try:
            stat = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()
            cpu = (int(stat[11]) + int(stat[12])) / ticks
            instant = time.monotonic()
            if previous:
                percent = 100 * (cpu - previous[0]) / (instant - previous[1])
                metrics["peak_child_cpu_percent"] = max(
                    metrics.get("peak_child_cpu_percent", 0), round(percent, 1)
                )
            previous = (cpu, instant)
            status = Path(f"/proc/{pid}/status").read_text().splitlines()
            hwm = next(
                int(line.split()[1]) for line in status if line.startswith("VmHWM:")
            )
            metrics["sampled_peak_child_rss_kib"] = max(
                metrics.get("sampled_peak_child_rss_kib", 0), hwm
            )
        except (OSError, ValueError, IndexError, StopIteration):
            return


def command(args, cwd, timeout=300):
    try:
        with subprocess.Popen(
            args,
            cwd=cwd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env={**os.environ, "OMP_NUM_THREADS": "1"},
        ) as process:
            stop = threading.Event()
            metrics = _meter.get()
            monitor = (
                threading.Thread(
                    target=_sample_child, args=(process.pid, stop, metrics), daemon=True
                )
                if metrics is not None
                else None
            )
            if monitor:
                monitor.start()
            try:
                output, _ = process.communicate(timeout=timeout)
            except subprocess.TimeoutExpired:
                process.kill()
                process.communicate()
                raise
            finally:
                stop.set()
                if monitor:
                    monitor.join(timeout=1)
            if process.returncode:
                raise RenderError("media_command_failed")
            return output
    except subprocess.TimeoutExpired:
        raise RenderError("media_timeout") from None
    except FileNotFoundError:
        raise RenderError("media_tool_missing") from None


def extract_poster(directory):
    # Studio videos fade in over the first 250 ms; frame zero is black.
    command([
        "ffmpeg", "-v", "error", "-y", "-threads", "1", "-ss", "1",
        "-i", "video.mp4", "-frames:v", "1", "-threads", "1", "poster.png",
    ], directory)


def chunks(text):
    result = []
    for sentence in re.split(r"(?<=[.!?])\s+", text):
        words = sentence.split()
        result.extend(" ".join(words[i : i + 8]) for i in range(0, len(words), 8))
    return result


def stamp(seconds):
    millis = round(seconds * 1000)
    return f"{millis // 3600000:02}:{millis // 60000 % 60:02}:{millis // 1000 % 60:02},{millis % 1000:03}"


def text_file(directory, name, value, width=34):
    value = "".join(c for c in value if c in "\n\t" or ord(c) >= 32)
    (directory / name).write_text(
        "\n".join(textwrap.wrap(value, width=width)), encoding="utf-8"
    )


def synthesize(text, duration, directory):
    segments, audio, parameters, cursor = [], [], None, 0.0
    for index, part in enumerate(chunks(text)):
        filename = f"speech-{index}"
        (directory / (filename + ".txt")).write_text(part, encoding="utf-8")
        command(
            [
                "espeak-ng",
                "-v",
                "pt-br",
                "-s",
                "150",
                "-f",
                filename + ".txt",
                "-w",
                filename + ".wav",
            ],
            directory,
            20,
        )
        with wave.open(str(directory / (filename + ".wav")), "rb") as wav:
            if parameters is None:
                parameters = wav.getparams()
            if (
                wav.getframerate() != parameters.framerate
                or wav.getnchannels() != parameters.nchannels
            ):
                raise RenderError("tts_format_mismatch")
            frames = wav.readframes(wav.getnframes())
            length = wav.getnframes() / wav.getframerate()
        audio.append(frames)
        segments.append({"text": part, "start": cursor, "end": cursor + length})
        cursor += length
    if not parameters or not cursor:
        raise RenderError("tts_empty")
    tempo = cursor / duration
    if not 0.60 <= tempo <= 1.6:
        raise RenderError("narration_duration_mismatch")
    with wave.open(str(directory / "raw.wav"), "wb") as wav:
        wav.setparams(parameters)
        for frames in audio:
            wav.writeframes(frames)
    command(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-threads",
            "1",
            "-i",
            "raw.wav",
            "-af",
            f"atempo={tempo:.8f},apad",
            "-t",
            str(duration),
            "-ar",
            "48000",
            "narration.wav",
        ],
        directory,
    )
    for segment in segments:
        segment["start"] /= tempo
        segment["end"] = min(duration, segment["end"] / tempo)
    (directory / "captions.json").write_text(json.dumps(segments, ensure_ascii=False))
    (directory / "captions.srt").write_text(
        "\n\n".join(
            f"{i + 1}\n{stamp(s['start'])} --> {stamp(s['end'])}\n{s['text']}"
            for i, s in enumerate(segments)
        ),
        encoding="utf-8",
    )
    return segments


def quota(root):
    used = sum(
        p.stat().st_size for p in root.rglob("*") if p.is_file() and not p.is_symlink()
    )
    return used < settings().media_quota_mb * 1024 * 1024 - 64 * 1024 * 1024


def _render(
    production_id,
    script_id,
    job_id,
    content,
    duration,
    watermark,
    verified,
    music,
    brand,
    sources,
    audio_only=False,
):
    root = Path(settings().media_root)
    root.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(root).free < 2 * 1024**3 or not quota(root):
        raise RenderError("storage_busy")
    directory = root / "tmp" / job_id
    directory.mkdir(parents=True, exist_ok=False)
    start = time.monotonic()
    usage_start = resource.getrusage(resource.RUSAGE_CHILDREN)
    segments = synthesize(content["narration"], duration, directory)
    files = {
        "audio": "narration.wav",
        "subtitles": "captions.srt",
        "captions": "captions.json",
    }
    metrics = {
        "tts": "espeak-ng:pt-br",
        "duration_seconds": duration,
        "caption_segments": len(segments),
        "rights": "Original procedural graphics and optional original mathematical tone. No third-party media.",
        "verified_at_render": verified,
    }
    if not audio_only:
        fps = 15 if os.getloadavg()[0] > 2 else 24
        text_file(directory, "title.txt", content["title"], 34)
        text_file(directory, "brand.txt", brand[:60], 35)
        text_file(directory, "watermark.txt", watermark or brand[:60], 45)
        text_file(
            directory,
            "status.txt",
            "INFORMAÇÃO COM FONTES" if verified else "PRÉVIA · NÃO VERIFICADA",
            35,
        )
        source_names = "Fontes: " + ", ".join(
            dict.fromkeys(s["source"] for s in sources)
        )
        text_file(directory, "sources.txt", source_names[:170], 50)
        filters = [
            "drawbox=x=65:y=85:w=115:h=8:color=0xc6f26b:t=fill",
            "drawbox=x=60:y=600:w=960:h=10:color=0x304b36:t=fill",
            "drawbox=x=60:y=1210:w=960:h=450:color=0x1d3223:t=fill",
        ]

        def draw(filename, size, y, color="white", extra=""):
            return f"drawtext=fontfile={FONT}:textfile={filename}:expansion=none:fontsize={size}:fontcolor={color}:line_spacing=14:x=80:y={y}{extra}"

        filters += [
            draw("brand.txt", 30, 135, "0xc6f26b"),
            draw("title.txt", 46 if len(content["title"]) > 120 else 55, 260),
            draw("status.txt", 25, 690, "0xc6f26b"),
            draw("sources.txt", 24, 1730, "0xa9bba6"),
            draw("watermark.txt", 22, 1850, "0xa9bba6"),
        ]
        for index, segment in enumerate(segments):
            filename = f"caption-{index}.txt"
            text_file(directory, filename, segment["text"], 31)
            filters.append(
                draw(
                    filename,
                    45,
                    1320,
                    extra=f":enable='gte(t,{segment['start']:.5f})*lt(t,{segment['end']:.5f})'",
                )
            )
        filters += [
            "fade=t=in:st=0:d=0.25",
            f"fade=t=out:st={duration - 0.35}:d=0.35",
            "format=yuv420p",
        ]
        (directory / "filters.txt").write_text(",\n".join(filters))
        args = [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-threads",
            "1",
            "-filter_threads",
            "1",
            "-filter_complex_threads",
            "1",
            "-f",
            "lavfi",
            "-i",
            f"color=c=0x112219:s=1080x1920:r={fps}:d={duration}",
            "-i",
            "narration.wav",
        ]
        if music:
            args += [
                "-f",
                "lavfi",
                "-i",
                f"aevalsrc=0.012*(sin(2*PI*110*t)+sin(2*PI*164.81*t)):s=48000:d={duration}",
                "-filter_complex",
                f"[1:a][2:a]amix=inputs=2:duration=first:normalize=0,afade=t=out:st={duration - 2}:d=2[a]",
                "-map",
                "0:v",
                "-map",
                "[a]",
            ]
        else:
            args += ["-map", "0:v", "-map", "1:a"]
        args += [
            "-filter_script:v",
            "filters.txt",
            "-c:v",
            "libx264",
            "-threads",
            "1",
            "-preset",
            "ultrafast",
            "-crf",
            "23",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "128k",
            "-ar",
            "48000",
            "-t",
            str(duration),
            "-movflags",
            "+faststart",
            "video.mp4",
        ]
        command(args, directory, 600)
        info = json.loads(
            command(
                [
                    "ffprobe",
                    "-v",
                    "error",
                    "-show_streams",
                    "-show_format",
                    "-of",
                    "json",
                    "video.mp4",
                ],
                directory,
            )
        )
        video = next(s for s in info["streams"] if s["codec_type"] == "video")
        sound = next(s for s in info["streams"] if s["codec_type"] == "audio")
        if (
            video["width"] != 1080
            or video["height"] != 1920
            or video["codec_name"] != "h264"
            or sound["codec_name"] != "aac"
            or abs(float(info["format"]["duration"]) - duration) > 0.5
        ):
            raise RenderError("media_validation_failed")
        metrics.update(
            {
                "width": 1080,
                "height": 1920,
                "fps": fps,
                "video_codec": "h264",
                "audio_codec": "aac",
                "size_bytes": (directory / "video.mp4").stat().st_size,
            }
        )
        files["video"] = "video.mp4"
        extract_poster(directory)
        files["poster"] = "poster.png"
    metrics["processing_ms"] = round((time.monotonic() - start) * 1000)
    usage_end = resource.getrusage(resource.RUSAGE_CHILDREN)
    metrics["child_cpu_seconds"] = round(
        usage_end.ru_utime
        + usage_end.ru_stime
        - usage_start.ru_utime
        - usage_start.ru_stime,
        3,
    )
    metrics["peak_child_rss_kib"] = usage_end.ru_maxrss
    (directory / "manifest.json").write_text(
        json.dumps(
            {"content": content, "sources": sources, "metrics": metrics},
            ensure_ascii=False,
        )
    )
    files["manifest"] = "manifest.json"
    destination = root / "artifacts" / production_id / script_id / job_id
    destination.mkdir(parents=True, exist_ok=False)
    for filename in files.values():
        shutil.copyfile(directory / filename, destination / filename)
    relative = {
        kind: str((destination / name).relative_to(root))
        for kind, name in files.items()
    }
    return relative, metrics


def render(*args, **kwargs):
    """Measure subprocess CPU/RSS peaks at 100 ms intervals, without model calls."""
    measured = {}
    token = _meter.set(measured)
    try:
        files, metrics = _render(*args, **kwargs)
        metrics.update(measured)
        metrics["measurement_interval_ms"] = 100
        root = Path(settings().media_root)
        manifest = root / files["manifest"]
        document = json.loads(manifest.read_text())
        document["metrics"] = metrics
        # Include the updated manifest itself; its size settles after numeric widths do.
        for _ in range(4):
            metrics["artifact_bytes"] = sum(
                (root / path).stat().st_size for path in files.values()
            )
            manifest.write_text(json.dumps(document, ensure_ascii=False))
            if metrics["artifact_bytes"] == sum(
                (root / path).stat().st_size for path in files.values()
            ):
                break
        return files, metrics
    finally:
        _meter.reset(token)
