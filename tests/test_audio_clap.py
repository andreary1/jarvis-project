"""Testes SIMULADOS (sinais sintéticos) do detector de palmas."""
import numpy as np

from backend import config
from backend.audio.clap_detector import BLOCK_S, ClapLogic

SR = config.SAMPLE_RATE
RNG = np.random.default_rng(0)


def _sil(sec):
    return RNG.normal(0, 0.003, int(SR * sec)).astype(np.float32)


def _clap(amp=0.6):
    n = int(SR * 0.03)
    return (RNG.normal(0, 1, n) * np.exp(-np.arange(n) / (SR * 0.006)) * amp).astype(np.float32)


def _speech(sec=0.8, amp=0.2):
    t = np.arange(int(SR * sec)) / SR
    sig = sum(np.sin(2 * np.pi * 150 * k * t) / k for k in range(1, 6))
    return (sig * amp * (0.6 + 0.4 * np.sin(2 * np.pi * 4 * t))).astype(np.float32)


def _run(signal) -> int:
    logic, step, hits = ClapLogic(), int(SR * BLOCK_S), 0
    for i in range(0, len(signal) - step + 1, step):
        hits += logic.process(signal[i:i + step])
    return hits


def _pad(sec_before, parts):
    return np.concatenate([_sil(sec_before)] + parts + [_sil(1.0)])


def test_duas_palmas_disparam():
    assert _run(_pad(1.0, [_clap(), _sil(0.4), _clap()])) == 1


def test_uma_palma_nao_dispara():
    assert _run(_pad(1.0, [_clap()])) == 0


def test_palmas_muito_distantes_nao_disparam():
    assert _run(_pad(1.0, [_clap(), _sil(1.5), _clap()])) == 0


def test_palmas_coladas_nao_disparam():
    assert _run(_pad(1.0, [_clap(), _sil(0.05), _clap()])) == 0


def test_fala_simulada_nao_dispara():
    assert _run(_pad(1.0, [_speech(), _sil(0.3), _speech()])) == 0


def test_tecla_fraca_nao_dispara():
    assert _run(_pad(1.0, [_clap(0.03), _sil(0.4), _clap(0.03)])) == 0
