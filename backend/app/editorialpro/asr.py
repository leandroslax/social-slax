"""Optional offline adapter. No installation, model discovery/download or fallback API."""

from importlib.util import find_spec
from pathlib import Path
from ..config import settings
from .youtube import BoundaryError


def ready():
    cfg = settings()
    if not cfg.pro_asr_authorized:
        raise BoundaryError("asr_not_authorized")
    if find_spec("faster_whisper") is None:
        raise BoundaryError("asr_not_installed")
    folder = Path(cfg.pro_asr_model_dir)
    if (
        not folder.is_absolute()
        or folder.is_symlink()
        or not folder.is_dir()
        or not (folder / "model.bin").is_file()
    ):
        raise BoundaryError("asr_model_unavailable")
    return folder


def transcribe(audio, language, checkpoint):
    folder = ready()
    from faster_whisper import WhisperModel

    model = WhisperModel(
        str(folder),
        device="cpu",
        compute_type="int8",
        cpu_threads=1,
        num_workers=1,
        local_files_only=True,
    )
    segments, info = model.transcribe(
        str(audio),
        language=language,
        beam_size=1,
        word_timestamps=True,
        vad_filter=True,
    )
    result = []
    for s in segments:
        checkpoint()
        if len(result) >= 3000:
            raise BoundaryError("asr_segment_limit")
        result.append(
            {"start": s.start, "end": s.end, "text": s.text.strip(), "speaker": None}
        )
    if not result:
        raise BoundaryError("asr_no_speech")
    return result, {
        "engine": "faster-whisper-local",
        "language": info.language,
        "word_alignment": "provider-output-not-human-validated",
        "diarization": "unavailable",
        "model_downloads": 0,
    }
