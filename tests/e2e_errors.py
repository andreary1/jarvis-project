"""E2E de falhas: LLM fora do ar, microfone quebrado e gravação vazia -> sempre volta a AGUARDANDO."""
import asyncio, os
os.environ["OLLAMA_URL"] = "http://127.0.0.1:1"
import numpy as np
import backend.audio.recorder as rec
from backend.assistant import Assistant

class Ok:
    def start(self): pass
    def stop(self): return (np.random.randn(16000) * 0.1).astype(np.float32)
class Bad:
    def start(self): raise rec.AudioError("Microfone indisponível ou sem permissão.")

async def run(cls, label):
    rec.Recorder = cls
    log = []
    async def bc(m): log.append(m)
    a = Assistant(bc)
    await a.activate()
    if a.state == "OUVINDO": await a.activate()
    print(label, "->", a.state, [m.get("message") or m.get("state") for m in log if m["type"] in ("error",)])
    assert a.state == "AGUARDANDO"

asyncio.run(run(Bad, "mic quebrado"))
asyncio.run(run(Ok, "ruído (nada entendido)"))
import backend.audio.transcriber as tr
tr.transcribe = lambda audio: "olá"  # força texto para exercitar a falha do LLM
asyncio.run(run(Ok, "LLM fora do ar"))
