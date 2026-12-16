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


def _preload() -> None:
    """Aquece os modelos em segundo plano; falhas aparecem só no log."""
    for name in ("backend.services.llm:warmup", "backend.audio.transcriber:preload",
                 "backend.audio.speaker:preload"):
        mod, fn = name.split(":")
        try:
            getattr(__import__(mod, fromlist=[fn]), fn)()
            log.info("pré-carregado: %s", mod)
        except Exception as e:
            log.warning("pré-carga falhou (%s): %s", mod, e)


@asynccontextmanager
async def lifespan(app: FastAPI):
    asyncio.create_task(asyncio.to_thread(_preload))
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
    try:
        while True:
            msg = await ws.receive_json()
            if msg.get("type") == "activate":
                await assistant.activate()
    except WebSocketDisconnect:
        pass
    finally:
        clients.discard(ws)


app.mount("/", StaticFiles(directory=FRONTEND), name="static")

if __name__ == "__main__":
    uvicorn.run(app, host=config.HOST, port=config.PORT)
