"""Bounded local test compositor. No URLs, shell, new models, or production rendering.

Managed media require an operator-authored manifest. Caption timing from eSpeak is
proportional estimation, labelled as such; provider alignment is a separate input.
"""

import hashlib
import json
import re
import subprocess
import time
from pathlib import Path
from .contracts import ScenePlan


class RenderError(ValueError):
    pass


def run(args, cwd, timeout=90, checkpoint=None):
    process = None
    started = time.monotonic()
    try:
        process = subprocess.Popen(
            args,
            cwd=cwd,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        while True:
            try:
                stdout, _ = process.communicate(timeout=0.5)
                if process.returncode:
                    raise RenderError("local_media_process_failed")
                return stdout
            except subprocess.TimeoutExpired:
                if checkpoint:
                    checkpoint()
                if time.monotonic() - started > timeout:
                    raise RenderError("local_media_timeout")
    except OSError:
        raise RenderError("local_media_process_failed") from None
    finally:
        if process is not None and process.poll() is None:
            process.kill()
            process.communicate()


def probe(path):
    raw = run(
        [
            "ffprobe",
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
    )
    data = json.loads(raw)
    if float(data.get("format", {}).get("duration", 0)) > 65:
        raise RenderError("media_too_long")
    for stream in data.get("streams", []):
        if int(stream.get("width", 0)) > 4096 or int(stream.get("height", 0)) > 4096:
            raise RenderError("media_resolution_limit")
    return data


def managed(root, identifier):
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", identifier):
        raise RenderError("invalid_asset_id")
    root = root.resolve()
    manifest = root / "assets" / f"{identifier}.json"
    if (root / "assets").is_symlink():
        raise RenderError("invalid_asset_directory")
    if manifest.is_symlink() or not manifest.is_file():
        raise RenderError("missing_asset_manifest")
    data = json.loads(manifest.read_text())
    if (
        not data.get("commercial_use")
        or not data.get("verified_by")
        or not data.get("license")
        or not data.get("relevance_reviewed")
    ):
        raise RenderError("unverified_media_rights")
    name = data.get("file", "")
    if not re.fullmatch(r"[A-Za-z0-9_-]+\.(png|jpg|mp4|wav|mp3)", name):
        raise RenderError("invalid_media_name")
    path = root / "assets" / name
    if (
        path.is_symlink()
        or not path.is_file()
        or path.stat().st_size > 40_000_000
        or not path.resolve().is_relative_to(root)
    ):
        raise RenderError("invalid_managed_media")
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != data.get("sha256"):
        raise RenderError("media_hash_mismatch")
    if not (
        raw.startswith(b"\x89PNG\r\n\x1a\n")
        or raw.startswith(b"\xff\xd8\xff")
        or raw[4:8] == b"ftyp"
        or raw[:4] == b"RIFF"
        or raw[:3] == b"ID3"
        or raw[:2] in (b"\xff\xfb", b"\xff\xf3")
    ):
        raise RenderError("invalid_media_magic")
    probe(path)
    return path, data


def stamp(seconds):
    ticks = round(seconds * 100)
    return f"{ticks // 360000}:{ticks // 6000 % 60:02}:{ticks // 100 % 60:02}.{ticks % 100:02}"


def captions(plan, speech_seconds):
    lines = [
        "[Script Info]",
        "ScriptType: v4.00+",
        "PlayResX: 1080",
        "PlayResY: 1920",
        "[V4+ Styles]",
        "Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding",
        "Style: Main,DejaVu Sans,54,&H00FFFFFF,&H0000D4AA,&H00101010,&H80000000,1,0,0,0,100,100,0,0,1,3,0,2,80,80,280,1",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    cues = []
    for scene, duration in zip(plan.scenes, speech_seconds):
        text = re.sub(r"[{}\\\r\n]", " ", scene.caption_text or scene.narration)
        words = text.split()
        groups = [words[i : i + 6] for i in range(0, len(words), 6)]
        usable = min(duration, scene.end - scene.start)
        for index, group in enumerate(groups):
            start = scene.start + usable * index / len(groups)
            end = scene.start + usable * (index + 1) / len(groups)
            decorated = (
                " ".join(
                    "{\\k"
                    + str(max(1, round((end - start) * 100 / len(group))))
                    + "}"
                    + w
                    for w in group
                )
                if scene.caption_style == "highlight"
                else "{\\fad(80,80)}" + " ".join(group)
            )
            lines.append(
                f"Dialogue: 0,{stamp(start)},{stamp(end)},Main,,0,0,0,,{decorated}"
            )
            cues.append(
                {
                    "scene_id": scene.id,
                    "start": round(start, 3),
                    "end": round(end, 3),
                    "text": " ".join(group),
                }
            )
    return "\n".join(lines) + "\n", cues


def synthetic_assets(root):
    assets = root / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    for i, color in enumerate(["0x315e48", "0x315477", "0x755c38"]):
        name = f"fixture{i}"
        path = assets / (name + ".png")
        if not path.exists():
            run(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-nostdin",
                    "-f",
                    "lavfi",
                    "-i",
                    f"color=c={color}:s=1080x1920",
                    "-vf",
                    "drawgrid=width=120:height=120:thickness=5:color=white@0.3",
                    "-frames:v",
                    "1",
                    "-threads",
                    "1",
                    str(path),
                ],
                assets,
            )
        manifest = {
            "file": path.name,
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "commercial_use": True,
            "verified_by": "synthetic-test-generator",
            "license": "original-synthetic-test-fixture",
            "relevance_reviewed": True,
            "synthetic": True,
            "test_only": True,
        }
        (assets / (name + ".json")).write_text(json.dumps(manifest))
    video = assets / "fixturevideo.mp4"
    if not video.exists():
        run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-nostdin",
                "-f",
                "lavfi",
                "-i",
                "testsrc2=size=540x960:rate=24",
                "-t",
                "5",
                "-c:v",
                "libx264",
                "-preset",
                "ultrafast",
                "-threads",
                "1",
                "-pix_fmt",
                "yuv420p",
                str(video),
            ],
            assets,
        )
    (assets / "fixturevideo.json").write_text(
        json.dumps(
            {
                "file": video.name,
                "sha256": hashlib.sha256(video.read_bytes()).hexdigest(),
                "commercial_use": True,
                "verified_by": "synthetic-test-generator",
                "license": "original-test-pattern",
                "relevance_reviewed": True,
                "synthetic": True,
                "test_only": True,
            }
        )
    )


def render(
    plan: ScenePlan, root: Path, key: str, checkpoint=lambda *_: None, allow_test=False
):
    if not allow_test:
        raise RenderError("local_render_not_authorized")
    if not re.fullmatch(r"[a-f0-9]{64}", key):
        raise RenderError("invalid_render_key")
    if not root.is_absolute():
        raise RenderError("absolute_media_root_required")
    root = root.resolve()
    root.mkdir(parents=True, exist_ok=True)
    if sum(p.stat().st_size for p in root.rglob("*") if p.is_file()) > 512 * 1024**2:
        raise RenderError("test_media_quota_exceeded")
    work = root / "renders" / key
    work.mkdir(parents=True, exist_ok=True)
    if work.is_symlink() or not work.resolve().is_relative_to(root):
        raise RenderError("invalid_render_root")
    started = time.monotonic()
    speech = []
    clips = []
    reused = 0
    for index, scene in enumerate(plan.scenes):
        checkpoint("local_scene_" + str(index + 1))
        # Cache per-scene renders independently. Reorder and captions do not regenerate media.
        visual, rights = managed(
            root,
            scene.local_asset_id
            or (
                "fixturevideo"
                if scene.media_kind == "video"
                else "fixture"
                + str(int(hashlib.sha256(scene.id.encode()).hexdigest(), 16) % 3)
            ),
        )
        duration = scene.end - scene.start
        payload = {
            "visual_sha256": rights["sha256"],
            "narration": scene.narration,
            "voice": plan.voice_profile,
            "speed": plan.speed,
            "seconds": duration,
            "movement": scene.movement,
            "transition": scene.transition,
            "renderer": 1,
        }
        cache = hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()
        directory = root / "clips" / cache
        directory.mkdir(parents=True, exist_ok=True)
        clip = directory / "clip.mp4"
        metadata = directory / "measured.json"
        if clip.exists() and metadata.exists():
            measured = json.loads(metadata.read_text())
            probe(clip)
            reused += 1
        else:
            text = directory / "speech.txt"
            text.write_text(scene.narration)
            audio = directory / "speech.wav"
            voice = "pt-br+f3" if plan.voice_profile.endswith("female") else "pt-br"
            run(
                [
                    "espeak-ng",
                    "-v",
                    voice,
                    "-s",
                    str(round(150 * plan.speed)),
                    "-f",
                    str(text),
                    "-w",
                    str(audio),
                ],
                directory,
                30,
                lambda: checkpoint("local_voice"),
            )
            raw = probe(audio)
            spoken = float(raw["format"]["duration"])
            tempo = spoken / duration if spoken > duration else 1
            if tempo > 1.8:
                raise RenderError("narration_too_dense_for_scene")
            motion = {
                "none": "zoom=1:x=0:y=0",
                "zoom_in": "zoom='min(max(zoom,pzoom)+0.0005,1.08)':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2'",
                "zoom_out": "zoom='if(eq(on,0),1.08,max(1,zoom-0.0005))':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2'",
                "pan_left": "zoom=1.05:x='max(0,iw-iw/zoom-on)':y='ih/2-ih/zoom/2'",
                "pan_right": "zoom=1.05:x='min(iw-iw/zoom,on)':y='ih/2-ih/zoom/2'",
            }[scene.movement]
            image = visual.suffix.lower() in (".png", ".jpg")
            inputs = (
                ["-loop", "1", "-framerate", "24"] if image else ["-stream_loop", "-1"]
            )
            vf = "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1"
            if image:
                vf += f",zoompan={motion}:d=1:s=1080x1920:fps=24"
            else:
                vf += ",fps=24"
            if scene.transition == "crossfade":
                vf += (
                    ",fade=t=in:st=0:d=0.15,fade=t=out:st="
                    + str(max(0, duration - 0.15))
                    + ":d=0.15"
                )
            args = [
                "ffmpeg",
                "-v",
                "error",
                "-nostdin",
                "-y",
                "-threads",
                "1",
                "-filter_threads",
                "1",
                "-protocol_whitelist",
                "file,pipe",
                *inputs,
                "-i",
                str(visual),
                "-i",
                str(audio),
                "-vf",
                vf,
                "-af",
                f"atempo={tempo:.5f},apad,atrim=0:{duration:.3f}",
                "-t",
                f"{duration:.3f}",
                "-c:v",
                "libx264",
                "-preset",
                "ultrafast",
                "-crf",
                "26",
                "-threads",
                "1",
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "aac",
                "-ar",
                "48000",
                "-ac",
                "2",
                str(clip),
            ]
            run(
                args,
                directory,
                120,
                lambda: checkpoint("local_scene_" + str(index + 1)),
            )
            measured = {
                "spoken_seconds": min(spoken, duration),
                "duration": duration,
                "cache_key": cache,
            }
            metadata.write_text(json.dumps(measured))
        speech.append(measured["spoken_seconds"])
        clips.append(clip)
    checkpoint("local_composition")
    (work / "clips.txt").write_text(
        "\n".join("file '" + str(p) + "'" for p in clips) + "\n"
    )
    ass, cues = captions(plan, speech)
    (work / "captions.ass").write_text(ass)
    (work / "cues.json").write_text(
        json.dumps(
            {"timing": "proportional_estimate_not_forced_alignment", "cues": cues}
        )
    )
    # Fixed filters, no arbitrary URLs or user filter expressions. Mix quiet original test tones only.
    args = [
        "ffmpeg",
        "-v",
        "error",
        "-nostdin",
        "-y",
        "-threads",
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
    vf = "ass=captions.ass,drawbox=x=40:y=40:w=1000:h=80:color=black@0.45:t=fill,drawtext=text='SLAX SOCIAL - TESTE SINTETICO':fontcolor=white:fontsize=36:x=70:y=60"
    audio_inputs = ["[0:a]"]
    filters = []
    input_index = 1
    if plan.soundtrack == "synthetic-test":
        args += ["-f", "lavfi", "-i", "sine=frequency=180:sample_rate=48000"]
        filters.append(f"[{input_index}:a]volume=0.012[m]")
        audio_inputs.append("[m]")
        input_index += 1
    if plan.sound_effects:
        args += [
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=660:sample_rate=48000:duration=0.08",
        ]
        count = len(plan.scenes)
        filters.append(
            f"[{input_index}:a]volume=0.018,asplit={count}"
            + "".join(f"[f{i}]" for i in range(count))
        )
        for i, scene in enumerate(plan.scenes):
            delay = round(scene.start * 1000)
            filters.append(f"[f{i}]adelay={delay}|{delay}[d{i}]")
            audio_inputs.append(f"[d{i}]")
    if filters:
        filters.append(
            "".join(audio_inputs)
            + f"amix=inputs={len(audio_inputs)}:duration=first:normalize=0[a]"
        )
        args += ["-filter_complex", ";".join(filters), "-map", "0:v", "-map", "[a]"]
    args += [
        "-vf",
        vf,
        "-t",
        str(plan.duration_seconds),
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
        "-ar",
        "48000",
        "-ac",
        "2",
        "-movflags",
        "+faststart",
        "-f",
        "mp4",
        "preview.partial",
    ]
    run(args, work, 180, lambda: checkpoint("local_composition"))
    checkpoint("local_quality")
    partial = work / "preview.partial"
    info = probe(partial)
    streams = info["streams"]
    v = next(s for s in streams if s["codec_type"] == "video")
    a = next(s for s in streams if s["codec_type"] == "audio")
    if (
        v["width"] != 1080
        or v["height"] != 1920
        or v["codec_name"] != "h264"
        or a["codec_name"] != "aac"
        or abs(float(info["format"]["duration"]) - plan.duration_seconds) > 0.2
    ):
        raise RenderError("output_quality_failed")
    if any(
        c["end"] > plan.duration_seconds + 0.01 or c["start"] >= c["end"] for c in cues
    ):
        raise RenderError("caption_sync_failed")
    target = work / "preview.mp4"
    if target.exists():
        target = work / ("preview-" + str(time.time_ns()) + ".mp4")
    partial.rename(target)
    result = {
        "file": str(target.relative_to(root)),
        "cues": str((work / "cues.json").relative_to(root)),
        "duration_seconds": float(info["format"]["duration"]),
        "width": v["width"],
        "height": v["height"],
        "video_codec": v["codec_name"],
        "audio_codec": a["codec_name"],
        "reused_scene_clips": reused,
        "scene_count": len(clips),
        "processing_ms": round((time.monotonic() - started) * 1000),
        "bytes": target.stat().st_size,
        "sha256": hashlib.sha256(target.read_bytes()).hexdigest(),
        "caption_timing": "estimated_from_measured_scene_speech",
        "voice": "local_espeak_test_not_professional",
        "voice_profile": plan.voice_profile,
        "soundtrack": plan.soundtrack,
        "sound_effects": plan.sound_effects,
        "transitions": "cuts and short fades; overlapping cross-dissolve not implemented",
        "synthetic_test": True,
        "human_approval": False,
        "publish_enabled": False,
    }
    (work / "result.json").write_text(json.dumps(result, indent=2))
    return result
