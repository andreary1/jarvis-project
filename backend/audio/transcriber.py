"""Transcrição local em português com faster-whisper (CPU, int8)."""
import threading

import numpy as np

from backend import config

_model = None
_lock = threading.Lock()


def _get_model():
    global _model
    with _lock:
        if _model is None:
            from faster_whisper import WhisperModel
            _model = WhisperModel(config.WHISPER_MODEL, device="cpu", compute_type="int8")
        return _model


def preload() -> None:
    _get_model()


def transcribe(audio: np.ndarray) -> str:
    audio = np.asarray(audio, dtype=np.float32).reshape(-1)
    if audio.size == 0:
        return ""
    segments, _ = _get_model().transcribe(
        audio, language=config.WHISPER_LANG, vad_filter=True, beam_size=5,
        condition_on_previous_text=False)
    return " ".join(s.text.strip() for s in segments).strip()
