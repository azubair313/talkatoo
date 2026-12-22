from __future__ import annotations

from pathlib import Path

from faster_whisper import WhisperModel

from .config import MODEL_DIR

# CTranslate2 model is different from GGML — faster-whisper downloads its own
MODEL_SIZE = "base.en"


class Transcriber:
    """Transcribes audio using a local faster-whisper model."""

    def __init__(self, language: str = "en"):
        self._model = WhisperModel(
            MODEL_SIZE,
            device="cpu",
            compute_type="int8",
            download_root=str(MODEL_DIR),
        )
        self._language = language

    def transcribe(self, audio_path: str | Path) -> str:
        """Transcribe a WAV file and return the text."""
        segments, _ = self._model.transcribe(
            str(audio_path), language=self._language
        )
        return " ".join(segment.text for segment in segments).strip()
