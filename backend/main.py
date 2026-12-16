"""Servidor FastAPI: serve o painel e sincroniza estados via WebSocket.

Executar: python -m uv run python -m backend.main
"""
import asyncio
import logging
from contextlib import asynccontextmanager
from pathlib import Path

import uvicorn
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend import config
from backend.assistant import Assistant

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("jarvis")

FRONTEND = Path(__file__).resolve().parent.parent / "frontend"
clients: set[WebSocket] = set()


async def broadcast(msg: dict) -> None:
    for ws in list(clients):
        try:
            await ws.send_json(msg)
        except Exception:
            clients.discard(ws)


assistant = Assistant(broadcast)


components = {config.LLM_MODEL: "carregando", "Whisper": "carregando", "Kokoro": "carregando"}


async def _preload(label, load):
    try:
        await asyncio.to_thread(load)
        components[label] = "pronto"
        log.info("pré-carregado: %s", label)
    except Exception as e:
        log.exception("pré-carga falhou (%s)", label)
        components[label] = str(e) if label == config.LLM_MODEL else "falha ao carregar"
    await broadcast({"type": "health", "components": components.copy()})


@asynccontextmanager
async def lifespan(app: FastAPI):
    from backend.audio import speaker, transcriber
    from backend.services import llm
    tasks = [asyncio.create_task(_preload(label, load)) for label, load in (
        (config.LLM_MODEL, llm.warmup), ("Whisper", transcriber.preload), ("Kokoro", speaker.preload))]
    clap = None
    if config.CLAP_ENABLED:
        try:
            from backend.audio.clap_detector import ClapDetector

            loop = asyncio.get_running_loop()
            clap = ClapDetector(lambda: asyncio.run_coroutine_threadsafe(assistant.activate(), loop))
            assistant.clap = clap
            clap.start()
        except Exception as e:
            log.warning("palmas indisponíveis: %s", e)
    yield
    for task in tasks:
        task.cancel()
    if clap:
        clap.stop()


app = FastAPI(lifespan=lifespan)


@app.get("/")
async def index():
    return FileResponse(FRONTEND / "index.html")


@app.websocket("/ws")
async def ws_endpoint(ws: WebSocket):
    await ws.accept()
    clients.add(ws)
    await ws.send_json({"type": "state", "state": assistant.state})
    await ws.send_json({"type": "health", "components": components})
    try:
        while True:
            msg = await ws.receive_json()
            if msg.get("type") == "activate":
                await assistant.activate(background=True)
            elif msg.get("type") == "interrupt":
                await assistant.interrupt()
            elif msg.get("type") == "clear" and assistant.state == "AGUARDANDO":
                await assistant.clear_memory()
    except WebSocketDisconnect:
        pass
    finally:
        clients.discard(ws)


app.mount("/", StaticFiles(directory=FRONTEND), name="static")

if __name__ == "__main__":
    uvicorn.run(app, host=config.HOST, port=config.PORT)
