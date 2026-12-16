"""Teste local HTTP/WebSocket sem capturar som ou depender de modelos instalados."""
import asyncio
import json
import socket
import urllib.request
from unittest.mock import patch

import uvicorn
import websockets

from backend import main
from backend.audio import recorder, speaker, transcriber
from backend.services import llm


async def run():
    with (socket.socket() as sock,
          patch.object(recorder, "Recorder"),
          patch.object(transcriber, "preload"),
          patch.object(transcriber, "transcribe", return_value="Oi"),
          patch.object(speaker, "preload"),
          patch.object(speaker, "speak", side_effect=lambda text, stop: stop.wait(5)),
          patch.object(llm, "warmup", side_effect=llm.LLMError("Modelo ausente")),
          patch.object(llm, "stream_answer", return_value=iter(["Olá", "!"])),
          patch.object(main.config, "CLAP_ENABLED", False)):
        sock.bind(("127.0.0.1", 0))
        addr = "127.0.0.1:" + str(sock.getsockname()[1])
        server = uvicorn.Server(uvicorn.Config(main.app, log_level="warning"))
        task = asyncio.create_task(server.serve(sockets=[sock]))
        try:
            while not server.started:
                if task.done():
                    await task
                    raise RuntimeError("Servidor não iniciou")
                await asyncio.sleep(.05)
            def fetch():
                with urllib.request.urlopen("http://" + addr, timeout=3) as response:
                    return response.read()
            assert b'id="clear"' in await asyncio.to_thread(fetch)
            async with websockets.connect("ws://" + addr + "/ws") as ws:
                async def until(predicate):
                    while True:
                        message = json.loads(await asyncio.wait_for(ws.recv(), 3))
                        if predicate(message):
                            return message

                await until(lambda m: "Modelo ausente" in m.get("components", {}).values())
                await ws.send('{"type":"activate"}')
                await until(lambda m: m.get("state") == "OUVINDO")
                await ws.send('{"type":"activate"}')
                await until(lambda m: m["type"] == "partial")
                await until(lambda m: m["type"] == "response" and m["text"] == "Olá!")
                await until(lambda m: m.get("state") == "FALANDO")
                await ws.send('{"type":"interrupt"}')
                await until(lambda m: m.get("state") == "AGUARDANDO")
                assert main.assistant.history
                await ws.send('{"type":"clear"}')
                await until(lambda m: m["type"] == "reset")
                assert not main.assistant.history
                print("HTTP, WebSocket, diagnóstico, resposta, interrupção e limpeza OK")
        finally:
            server.should_exit = True
            await task


if __name__ == "__main__":
    asyncio.run(run())
