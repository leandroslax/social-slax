"""Real managed-media composition; aligned narration, xfade, private export.

No TTS fallback, source downloads, paid calls or external publication here.
"""

import hashlib
import tempfile
import shutil
from pathlib import Path
from ..audiovisual.compositor import run, probe, RenderError
from .storage import root, lock, available


def timestamp(seconds):
    millis = round(seconds * 1000)
    return f"{millis // 3600000:02}:{millis // 60000 % 60:02}:{millis // 1000 % 60:02},{millis % 1000:03}"


def subtitles(cues, duration):
    previous = 0
    lines = []
    for i, c in enumerate(cues):
        start, end = c["start"], c["end"]
        if not 0 <= start < end <= duration or start < previous:
            raise RenderError("caption_timing_invalid")
        previous = end
        # Never allow ASS/HTML style directives or injected cue indices.
        text = (
            c["text"]
            .replace("\\", "")
            .replace("{", "")
            .replace("}", "")
            .replace("<", "")
            .replace(">", "")
            .replace("\r", " ")
            .replace("\n", " ")
        )
        lines.append(f"{i + 1}\n{timestamp(start)} --> {timestamp(end)}\n{text}\n")
    if not lines:
        raise RenderError("caption_alignment_required")
    return "\n".join(lines)


def compose(plan, audio, cues, visuals, identifier, checkpoint=None):
    duration = plan.duration_seconds
    if len(plan.scenes) > 6:
        raise RenderError("professional_scene_limit_6")
    if Path("/proc/meminfo").exists():
        memory = {
            line.split(":")[0]: int(line.split()[1])
            for line in Path("/proc/meminfo").read_text().splitlines()
            if line.startswith(("MemAvailable:", "SwapFree:", "SwapTotal:"))
        }
        if memory["MemAvailable"] < 5 * 1024**2 or (
            memory.get("SwapTotal", 0) and memory.get("SwapFree", 0) < 1024**2
        ):
            raise RenderError("host_resource_pressure")
    if shutil.disk_usage(root()).free < 2 * 1024**3:
        raise RenderError("host_disk_pressure")
    if len(visuals) != len(plan.scenes):
        raise RenderError("scene_media_missing")
    info = probe(audio)
    if (
        max((c["end"] for c in cues), default=0)
        > float(info["format"]["duration"]) + 0.1
    ):
        raise RenderError("captions_exceed_audio")
    if float(info["format"]["duration"]) > duration + 0.1:
        raise RenderError("narration_exceeds_target")
    for path in [audio, *visuals]:
        if path.is_symlink() or not path.resolve().is_relative_to(root()):
            raise RenderError("unmanaged_media")
    for visual in visuals:
        probe(visual)
    srt = subtitles(cues, duration)
    with lock():
        available(60_000_000)
        final = root() / (identifier + ".mp4")
        if final.exists():
            raise RenderError("immutable_artifact_exists")
        with tempfile.TemporaryDirectory(prefix="compose-", dir=root()) as temp:
            folder = Path(temp)
            (folder / "captions.srt").write_text(srt)
            args = [
                "ffmpeg",
                "-v",
                "error",
                "-nostdin",
                "-threads",
                "1",
                "-filter_complex_threads",
                "1",
            ]
            graph = []
            offset = 0
            for i, (scene, path) in enumerate(zip(plan.scenes, visuals)):
                if path.suffix.lower() in (".png", ".jpg"):
                    args += ["-loop", "1", "-framerate", "24"]
                else:
                    args += ["-stream_loop", "-1"]
                length = scene.end - scene.start + (0.25 if i < len(visuals) - 1 else 0)
                args += ["-protocol_whitelist", "file,pipe", "-i", str(path)]
                movement = (
                    ",zoompan=z='min(zoom+0.00015,1.04)':d=1:s=1080x1920:fps=24"
                    if path.suffix in (".png", ".jpg") and scene.movement != "none"
                    else ""
                )
                graph.append(
                    f"[{i}:v]fps=24,scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1{movement},trim=duration={length},setpts=PTS-STARTPTS,format=yuv420p,fps=24[v{i}]"
                )
                if i:
                    offset += plan.scenes[i - 1].end - plan.scenes[i - 1].start
                    left = "v0" if i == 1 else "x" + str(i - 1)
                    graph.append(
                        f"[{left}][v{i}]xfade=transition=fade:duration=0.25:offset={offset},fps=24[x{i}]"
                    )
            args += ["-protocol_whitelist", "file,pipe", "-i", str(audio)]
            last = "x" + str(len(visuals) - 1)
            graph.append(
                f"[{last}]subtitles=captions.srt:force_style='FontName=DejaVu Sans,FontSize=20,Outline=2,MarginV=50',drawtext=text='SOCIAL SLAX | ILUSTRAÇÃO':fontsize=28:fontcolor=white:x=50:y=70,drawtext=text='Fontes na revisão editorial':fontsize=24:fontcolor=white:x=50:y=h-55[outv]"
            )
            graph.append(
                f"[{len(visuals)}:a]apad,atrim=duration={duration},afade=t=in:d=0.08,afade=t=out:st={duration - 0.2}:d=0.2[outa]"
            )
            args += [
                "-filter_complex",
                ";".join(graph),
                "-map",
                "[outv]",
                "-map",
                "[outa]",
                "-c:v",
                "libx264",
                "-threads",
                "1",
                "-preset",
                "veryfast",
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
                str(folder / "final.mp4"),
            ]
            run(args, folder, 240, checkpoint)
            measured = probe(folder / "final.mp4")
            video = next(s for s in measured["streams"] if s["codec_type"] == "video")
            sound = next(s for s in measured["streams"] if s["codec_type"] == "audio")
            if (
                video["width"],
                video["height"],
                video["codec_name"],
                sound["codec_name"],
            ) != (1080, 1920, "h264", "aac") or abs(
                float(measured["format"]["duration"]) - duration
            ) > 0.15:
                raise RenderError("export_validation_failed")
            if checkpoint:
                checkpoint()
            if (folder / "final.mp4").stat().st_size > 60_000_000:
                raise RenderError("export_size_limit")
            (folder / "final.mp4").rename(final)
            (root() / (identifier + ".srt")).write_text(srt)
            return {
                "filename": final.name,
                "sha256": hashlib.sha256(final.read_bytes()).hexdigest(),
                "duration": float(measured["format"]["duration"]),
                "width": 1080,
                "height": 1920,
                "captions": "provider_character_alignment",
                "human_approved": False,
            }
