"""Gravação do microfone (16 kHz mono float32), sem gravar em disco."""
import threading

import numpy as np
import sounddevice as sd

from backend import config

SILENCE_PEAK = 1e-3  # pico abaixo disso = silêncio total (mic mudo)


class AudioError(Exception):
    """Falha de áudio com mensagem curta em português."""


class Recorder:
    def __init__(self) -> None:
        self._stream = None
        self._chunks: list[np.ndarray] = []
        self._frames = 0
        self._lock = threading.Lock()
        self.timed_out = False

    @property
    def is_recording(self) -> bool:
        return self._stream is not None

    def _callback(self, indata, frames, time_info, status) -> None:
        with self._lock:
            if self._frames >= config.MAX_RECORD_S * config.SAMPLE_RATE:
                self.timed_out = True
                return
            self._chunks.append(indata[:, 0].copy())
            self._frames += frames

    def start(self) -> None:
        if self._stream is not None:
            return
        self._chunks, self._frames, self.timed_out = [], 0, False
        try:
            stream = sd.InputStream(samplerate=config.SAMPLE_RATE, channels=1,
                                    dtype="float32", callback=self._callback)
            stream.start()
        except Exception as exc:  # PortAudioError, ValueError (sem dispositivo)
            raise AudioError("Microfone indisponível ou sem permissão.") from exc
        self._stream = stream

    def _close(self) -> None:
        stream, self._stream = self._stream, None
        if stream is not None:
            try:
                stream.stop()
            finally:
                stream.close()

    def stop(self) -> np.ndarray:
        if self._stream is None:
            raise AudioError("Gravação não iniciada.")
        self._close()
        with self._lock:
            chunks, self._chunks = self._chunks, []
        audio = np.concatenate(chunks) if chunks else np.zeros(0, dtype=np.float32)
        audio = audio.astype(np.float32, copy=False)
        if audio.size < config.MIN_RECORD_S * config.SAMPLE_RATE:
            raise AudioError("Gravação vazia ou curta demais.")
        if float(np.max(np.abs(audio))) < SILENCE_PEAK:
            raise AudioError("Só silêncio captado; verifique o microfone.")
        return audio

    def __del__(self) -> None:
        try:
            self._close()
        except Exception:
            pass
