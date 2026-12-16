"""Orquestração da conversa: máquina de estados + fluxo áudio → texto → LLM → voz.

Os módulos de áudio/LLM são importados de forma preguiçosa para o servidor subir
mesmo que algum componente ainda não esteja pronto.
"""
import asyncio
import logging
import re
import threading
from collections import deque
from typing import Awaitable, Callable

from backend import config

log = logging.getLogger("jarvis")

AGUARDANDO, OUVINDO, PENSANDO, FALANDO = "AGUARDANDO", "OUVINDO", "PENSANDO", "FALANDO"

Broadcast = Callable[[dict], Awaitable[None]]


class Assistant:
    def __init__(self, broadcast: Broadcast):
        self._broadcast = broadcast
        self.state = AGUARDANDO
        self._recorder = None
        self.history = deque(maxlen=config.MEMORY_TURNS)
        self.stop_voice = threading.Event()
        self._turn = None
        self._lock = asyncio.Lock()  # impede duas conversas simultâneas
        self.clap = None  # ClapDetector opcional; pausado fora de AGUARDANDO

    async def _set_state(self, state: str) -> None:
        self.state = state
        if self.clap:
            (self.clap.resume if state == AGUARDANDO else self.clap.pause)()
        await self._broadcast({"type": "state", "state": state})

    async def _error(self, message: str) -> None:
        log.warning("erro: %s", message)
        await self._broadcast({"type": "error", "message": message})
        await self._set_state(AGUARDANDO)

    async def clear_memory(self):
        async with self._lock:
            if self.state == AGUARDANDO:
                self.history.clear()
                await self._broadcast({"type": "reset"})

    async def interrupt(self):
        if self.state == FALANDO:
            self.stop_voice.set()
            await self._set_state(PENSANDO)

    async def activate(self, *, background=False) -> None:
        """Mesma função para o botão e para as palmas: alterna iniciar/encerrar escuta."""
        if self.state == AGUARDANDO:
            async with self._lock:
                if self.state == AGUARDANDO:
                    await self._start_listening()
        elif self.state == OUVINDO:
            if background:
                if self._turn is None or self._turn.done():
                    self._turn = asyncio.create_task(self._finish_conversation())
            else:
                await self._finish_conversation()
        # PENSANDO/FALANDO: ignorado (também suspende palmas e botão)

    async def _start_listening(self) -> None:
        from backend.audio.recorder import AudioError, Recorder

        await self._broadcast({"type": "reset"})
        try:
            if self.clap:
                self.clap.pause()
            self._recorder = Recorder()
            self._recorder.start()
        except AudioError as e:
            self._recorder = None
            await self._error(str(e))
            return
        await self._set_state(OUVINDO)
        asyncio.create_task(self._auto_stop(self._recorder))

    async def _auto_stop(self, rec) -> None:
        """Encerra sozinho no limite máximo de gravação."""
        from backend import config

        await asyncio.sleep(config.MAX_RECORD_S + 0.5)
        if self.state == OUVINDO and self._recorder is rec:
            await self._finish_conversation()

    async def _finish_conversation(self) -> None:
        from backend.audio.recorder import AudioError
        from backend.services.llm import LLMError

        async with self._lock:
            if self.state != OUVINDO or self._recorder is None:
                return
            rec, self._recorder = self._recorder, None
            await self._set_state(PENSANDO)
            try:
                audio = await asyncio.to_thread(rec.stop)
                from backend.audio.transcriber import transcribe

                text = (await asyncio.to_thread(transcribe, audio)).strip()
                if not text:
                    await self._error("Não entendi o que você disse. Tente novamente.")
                    return
                await self._broadcast({"type": "transcript", "text": text})

                await self._respond(text)
                await self._set_state(AGUARDANDO)
            except AudioError as e:
                await self._error(str(e))
            except LLMError as e:
                await self._error(str(e))
            except Exception:
                log.exception("falha inesperada")
                await self._error("Algo deu errado. Tente novamente.")

    async def _read_aloud(self, queue):
        from backend.audio.speaker import speak

        while (sentence := await queue.get()) is not None:
            if self.stop_voice.is_set():
                return
            if self.state != FALANDO:
                await self._set_state(FALANDO)
            await asyncio.to_thread(speak, sentence, self.stop_voice)

    async def _respond(self, text):
        from backend.services.llm import stream_answer

        self.stop_voice.clear()
        queue = asyncio.Queue()
        reader = asyncio.create_task(self._read_aloud(queue))
        stream = stream_answer(text, tuple(self.history))
        answer = pending = ""
        try:
            while (piece := await asyncio.to_thread(next, stream, None)) is not None:
                answer += piece
                await self._broadcast({"type": "partial", "text": answer})
                pending += piece
                sentences = re.split(r"(?<=[.!?])\s+|\n+", pending)
                pending = sentences.pop()
                for sentence in sentences:
                    if sentence.strip():
                        queue.put_nowait(sentence.strip())
            answer = answer.strip()
            self.history.append((text, answer))
            await self._broadcast({"type": "response", "text": answer})
            if pending.strip():
                queue.put_nowait(pending.strip())
        except BaseException:
            self.stop_voice.set()
            raise
        finally:
            queue.put_nowait(None)
            await reader
