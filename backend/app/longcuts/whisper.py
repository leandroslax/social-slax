"""Compatibility import: speech-to-text now lives in app.speech.whisper."""
from ..speech.whisper import model, transcribe  # noqa: F401
