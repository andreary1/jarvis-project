"""E2E manual: troca só o microfone por fala sintetizada; STT, LLM e TTS são reais.
Uso: UV_SYSTEM_CERTS=1 python -m uv run python -m tests.e2e_fake_mic"""
import asyncio, time
import numpy as np
from backend.assistant import Assistant
import backend.audio.recorder as rec
from backend.audio.speaker import synthesize

FRASES = ["Quanto é doze vezes doze?", "Qual é a capital do Brasil?"]

class FakeRec:
    audio = None
    def start(self): pass
    def stop(self): return FakeRec.audio

async def main():
    rec.Recorder = FakeRec
    log = []
    async def bc(m):
        log.append(m)
        if m["type"] != "partial":
            print(f"[{time.strftime('%X')}]", m)
    a = Assistant(bc)
    for f in FRASES:
        s = synthesize(f).astype(np.float32)
        log.clear()
        # reamostra 24 kHz -> 16 kHz por interpolação linear
        n = int(len(s) * 16000 / 24000)
        FakeRec.audio = np.interp(np.linspace(0, len(s) - 1, n), np.arange(len(s)), s).astype(np.float32)
        await a.activate(); assert a.state == "OUVINDO"
        await a.activate()
        assert a.state == "AGUARDANDO", a.state
        assert not any(m["type"] == "error" for m in log), log[-3:]
        assert any(m["type"] == "response" and m["text"].strip() for m in log)
        assert any(m.get("state") == "FALANDO" for m in log)
    states = [m["state"] for m in log if m["type"] == "state"]
    print(states)
asyncio.run(main())
