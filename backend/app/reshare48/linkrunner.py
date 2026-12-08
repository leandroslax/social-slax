"""Credential-free child process. All HTTP traffic must use the restricted proxy."""
import json
import math
import sys
from pathlib import Path

LIMIT = 200 * 1024 * 1024

def match(info, *, incomplete=False):
    if info.get("_type") in ("playlist", "multi_video") or info.get("is_live") or info.get("live_status") not in (None, "not_live", "was_live"):
        return "public_short_video_required"
    duration = info.get("duration")
    # Instagram may omit duration. Bytes and wall time are bounded by the parent;
    # FFprobe must establish duration <=180s before import_upload is called.
    if duration is not None and (not isinstance(duration, (int, float)) or not math.isfinite(duration) or not 0 < duration <= 180):
        return "duration_limit_180_seconds"
    if info.get("availability") not in (None, "public", "unlisted"):
        return "platform_access_restricted"
    if (info.get("age_limit") or 0) >= 18:
        return "platform_access_restricted"
    return None

def error_code(message):
    text = message.lower()
    if any(x in text for x in ("sign in", "log in", "login", "not a bot", "cookies", "private", "age-restricted", "geo", "403", "429", "unavailable")):
        return "platform_access_restricted"
    if "duration_limit" in text or "public_short" in text: return "duration_limit_180_seconds"
    if "file_too_large" in text: return "file_too_large"
    return "download_unavailable"

class Silent:
    def debug(self, message): pass
    def warning(self, message): pass
    def error(self, message): pass

def main(url, folder, proxy):
    from yt_dlp import YoutubeDL
    folder = Path(folder)
    def progress(data):
        if (data.get("downloaded_bytes") or 0) > LIMIT: raise ValueError("file_too_large")
    options = {
        "proxy": proxy, "noplaylist": True, "playlist_items": "1",
        "allowed_extractors": ["Youtube", "Instagram", "TikTok", "TikTokVM"],
        "format": "bv*[ext=mp4][height<=1920]+ba[ext=m4a]/b[ext=mp4][height<=1920]/bv*+ba/b",
        "merge_output_format": "mp4", "postprocessor_args": {"merger+ffmpeg_i": ["-protocol_whitelist", "file,pipe", "-threads", "1"], "merger+ffmpeg_o": ["-threads", "1"]},
        "outtmpl": str(folder / "video.%(ext)s"), "restrictfilenames": True,
        "max_filesize": LIMIT, "match_filter": match, "progress_hooks": [progress],
        "socket_timeout": 10, "retries": 0, "fragment_retries": 0, "extractor_retries": 0,
        "concurrent_fragment_downloads": 1, "geo_bypass": False,
        "logger": Silent(), "quiet": True, "no_warnings": True,
        "extractor_args": {"youtubepot-bgutilhttp": {"base_url": ["http://pot-provider:4416"]}},
        "cachedir": False,
        "writethumbnail": False, "writeinfojson": False, "writesubtitles": False,
    }
    try:
        _src = Path("/run/secrets/ytdlp/cookies.txt")
        if _src.is_file() and _src.stat().st_size > 10:
            _dst = folder / "cookies.txt"
            _dst.write_bytes(_src.read_bytes())
            options["cookiefile"] = str(_dst)
    except OSError:
        pass
    options = {
    }
    result = {}
    try:
        with YoutubeDL(options) as downloader:
            info = downloader.extract_info(url, download=True)
        if not info or match(info): raise ValueError("duration_limit_180_seconds")
        path = folder / "video.mp4"
        if not path.is_file() or path.is_symlink() or not 0 < path.stat().st_size <= LIMIT:
            raise ValueError("file_too_large" if path.exists() else "download_unavailable")
        result = {"ok": True, "title": str(info.get("title") or "Vídeo importado")[:200], "author": str(info.get("uploader") or info.get("channel") or "")[:160]}
    except Exception as exc:
        result = {"ok": False, "error": error_code(str(exc))}
    (folder / "result.json").write_text(json.dumps(result))

if __name__ == "__main__": main(*sys.argv[1:])
