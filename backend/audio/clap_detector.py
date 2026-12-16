"""Detecção opcional de duas palmas (pico de energia curto vs. ruído de fundo)."""
import threading
from typing import Callable

import numpy as np
import sounddevice as sd

from backend import config
from backend.audio.recorder import AudioError

BLOCK_S = 0.01          # 10 ms por bloco
MAX_CLAP_S = 0.06       # transiente mais longo que isso é fala/ruído, não palma
MIN_ABS_RMS = 0.05      # piso absoluto (evita disparar em silêncio)
NOISE_ALPHA = 0.02      # suavização do ruído de fundo


class ClapLogic:
    """Lógica pura (testável): alimente blocos de 10 ms; retorna True na 2ª palma."""

    def __init__(self, interval=config.CLAP_INTERVAL_S, ratio: float = 6.0,
                 min_rms: float = MIN_ABS_RMS) -> None:
        self.interval, self.ratio, self.min_rms = interval, ratio, min_rms
        self.noise = 0.005
        self._t = 0.0
        self._prev = 0.0
        self._onset_t = None   # início de candidato a palma
        self._onset_thr = 0.0
        self._first = None     # instante da 1ª palma confirmada
        self._loud_blocks = 0

    def reset(self) -> None:
        self.__init__(self.interval, self.ratio, self.min_rms)

    def process(self, block: np.ndarray) -> bool:
        rms = float(np.sqrt(np.mean(np.square(block, dtype=np.float64)))) if block.size else 0.0
        self._t += BLOCK_S
        fired = False
        thr = max(self.noise * self.ratio, self.min_rms)
        if self._onset_t is None:
            if rms > thr and self._prev < thr / 2:
                self._onset_t, self._onset_thr, self._loud_blocks = self._t, thr, 1
            else:
                if rms < thr:  # só aprende ruído de fundo em blocos calmos
                    self.noise += NOISE_ALPHA * (rms - self.noise)
        else:
            if rms > self._onset_thr / 2:
                self._loud_blocks += 1
            if self._t - self._onset_t >= MAX_CLAP_S + 1e-9:
                if self._loud_blocks * BLOCK_S <= MAX_CLAP_S and rms < self._onset_thr / 2:
                    fired = self._register(self._onset_t)
                self._onset_t = None
        self._prev = rms
        if self._first is not None and self._t - self._first > self.interval[1]:
            self._first = None
        return fired

    def _register(self, t: float) -> bool:
        if self._first is not None:
            gap = t - self._first
            if gap < self.interval[0]:
                return False           # eco/repique da mesma palma
            if gap <= self.interval[1]:
                self._first = None
                return True
        self._first = t
        return False


class ClapDetector:
    def __init__(self, on_double_clap: Callable[[], None],
                 interval=config.CLAP_INTERVAL_S, ratio: float = 6.0) -> None:
        self._cb = on_double_clap
        self._logic = ClapLogic(interval, ratio)
        self._stream = None
        self._lock = threading.Lock()
        self._wanted = False   # start() chamado
        self._paused = False

    def _callback(self, indata, frames, time_info, status) -> None:
        if self._logic.process(indata[:, 0]):
            threading.Thread(target=self._cb, daemon=True).start()

    def _open(self) -> None:
        if self._stream is not None:
            return
        self._logic.reset()
        try:
            s = sd.InputStream(samplerate=config.SAMPLE_RATE, channels=1, dtype="float32",
                               blocksize=int(config.SAMPLE_RATE * BLOCK_S),
                               callback=self._callback)
            s.start()
        except Exception as exc:
            raise AudioError("Microfone indisponível para detectar palmas.") from exc
        self._stream = s

    def _close(self) -> None:
        s, self._stream = self._stream, None
        if s is not None:
            try:
                s.stop()
            finally:
                s.close()

    def start(self) -> None:
        with self._lock:
            self._wanted, self._paused = True, False
            self._open()

    def stop(self) -> None:
        with self._lock:
            self._wanted = False
            self._close()

    def pause(self) -> None:
        """Libera o microfone (ex.: durante gravação ou fala)."""
        with self._lock:
            self._paused = True
            self._close()

    def resume(self) -> None:
        with self._lock:
            if self._wanted and self._paused:
                self._paused = False
                self._open()
