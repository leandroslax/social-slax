"""Local speech-to-text with faster-whisper (CPU, int8)."""
import functools

from faster_whisper import WhisperModel


@functools.lru_cache(maxsize=1)
def model():
    return WhisperModel("base", device="cpu", compute_type="int8", download_root="/opt/whisper")


def transcribe(path, language="pt"):
    try:
        segments, _ = model().transcribe(
            path, language=language, vad_filter=True, beam_size=1,
            condition_on_previous_text=False,
        )
        return [
            {"start": float(item.start), "end": float(item.end), "text": item.text.strip()}
            for item in segments
            if item.text.strip()
        ]
    except Exception:
        return []
