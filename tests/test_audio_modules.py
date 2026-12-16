"""Testes SIMULADOS (sem hardware) de recorder/transcriber/speaker."""
import numpy as np
import pytest

from backend import config
from backend.audio import recorder as rec_mod
from backend.audio.recorder import AudioError, Recorder


class FakeStream:
    def __init__(self, **kw):
        self.cb, self.closed, self.stopped = kw["callback"], False, False
    def start(self): pass
    def stop(self): self.stopped = True
    def close(self): self.closed = True


def _patch(monkeypatch, chunks):
    holder = {}
    def factory(**kw):
        s = FakeStream(**kw); holder["s"] = s
        for c in chunks:
            s.cb(c.reshape(-1, 1), len(c), None, None)
        return s
    monkeypatch.setattr(rec_mod.sd, "InputStream", factory)
    return holder


def test_gravacao_ok_e_fecha_stream(monkeypatch):
    h = _patch(monkeypatch, [np.full(16000, 0.1, np.float32)])
    r = Recorder(); r.start(); assert r.is_recording
    a = r.stop()
    assert a.dtype == np.float32 and a.ndim == 1 and a.size == 16000
    assert h["s"].closed and not r.is_recording


def test_gravacao_vazia(monkeypatch):
    _patch(monkeypatch, [])
    r = Recorder(); r.start()
    with pytest.raises(AudioError):
        r.stop()


def test_gravacao_curta(monkeypatch):
    _patch(monkeypatch, [np.full(1600, 0.1, np.float32)])
    r = Recorder(); r.start()
    with pytest.raises(AudioError):
        r.stop()


def test_silencio_total(monkeypatch):
    _patch(monkeypatch, [np.zeros(16000, np.float32)])
    r = Recorder(); r.start()
    with pytest.raises(AudioError, match="silêncio"):
        r.stop()


def test_microfone_ausente(monkeypatch):
    def boom(**kw): raise OSError("no device")
    monkeypatch.setattr(rec_mod.sd, "InputStream", boom)
    with pytest.raises(AudioError, match="Microfone"):
        Recorder().start()


def test_limite_max_record(monkeypatch):
    monkeypatch.setattr(config, "MAX_RECORD_S", 1.0)
    chunk = np.full(16000, 0.1, np.float32)
    _patch(monkeypatch, [chunk, chunk, chunk])
    r = Recorder(); r.start()
    assert r.timed_out
    assert r.stop().size == 16000


def test_stop_sem_start():
    with pytest.raises(AudioError):
        Recorder().stop()


def test_transcribe_vazio_nao_carrega_modelo():
    from backend.audio.transcriber import transcribe
    assert transcribe(np.zeros(0, np.float32)) == ""


def test_speak_falha_de_playback(monkeypatch):
    from backend.audio import speaker
    monkeypatch.setattr(speaker, "synthesize", lambda t: np.zeros(100, np.float32))
    def boom(*a, **k): raise OSError("sem saída")
    monkeypatch.setattr(speaker.sd, "play", boom)
    monkeypatch.setattr(speaker.sd, "stop", lambda: None)
    with pytest.raises(AudioError):
        speaker.speak("oi")
