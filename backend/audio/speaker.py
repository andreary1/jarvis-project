"""Síntese de voz local (Kokoro, 24 kHz) e reprodução bloqueante."""
import threading

import numpy as np
import sounddevice as sd

from backend import config
from backend.audio.recorder import AudioError

TTS_RATE = 24000
_pipeline = None
_lock = threading.Lock()


def _get_pipeline():
    global _pipeline
    with _lock:
        if _pipeline is None:
            from kokoro import KPipeline
            _pipeline = KPipeline(lang_code=config.TTS_LANG, repo_id="hexgrad/Kokoro-82M")
        return _pipeline


def preload() -> None:
    try:
        _get_pipeline().load_voice(config.TTS_VOICE)
    except Exception as exc:
        raise AudioError("Falha ao carregar a voz (Kokoro).") from exc


def synthesize(text: str) -> np.ndarray:
    """Retorna float32 mono a 24 kHz."""
    try:
        parts = [np.asarray(a, dtype=np.float32).reshape(-1)
                 for _, _, a in _get_pipeline()(text, voice=config.TTS_VOICE) if a is not None]
    except Exception as exc:
        raise AudioError("Falha ao sintetizar a voz.") from exc
    if not parts:
        raise AudioError("Síntese não gerou áudio.")
    return np.concatenate(parts)


def speak(text: str, stop=None) -> None:
    text = (text or "").strip()
    if not text:
        return
    audio = synthesize(text)
    try:
        if stop is not None and stop.is_set():
            return
        sd.play(audio, TTS_RATE)
        if stop is not None:
            while sd.get_stream().active:
                if stop.wait(0.05):
                    sd.stop()
                    return
        sd.wait()
    except Exception as exc:
        sd.stop()
        raise AudioError("Falha ao tocar o áudio no alto-falante.") from exc
