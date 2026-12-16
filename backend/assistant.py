"""Orquestração da conversa: máquina de estados + fluxo áudio → texto → LLM → voz.

Os módulos de áudio/LLM são importados de forma preguiçosa para o servidor subir
mesmo que algum componente ainda não esteja pronto.
"""
import asyncio
import logging
from typing import Awaitable, Callable

log = logging.getLogger("jarvis")

AGUARDANDO, OUVINDO, PENSANDO, FALANDO = "AGUARDANDO", "OUVINDO", "PENSANDO", "FALANDO"

Broadcast = Callable[[dict], Awaitable[None]]


class Assistant:
    def __init__(self, broadcast: Broadcast):
        self._broadcast = broadcast
        self.state = AGUARDANDO
        self._recorder = None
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

    async def activate(self) -> None:
        """Mesma função para o botão e para as palmas: alterna iniciar/encerrar escuta."""
        if self.state == AGUARDANDO:
            await self._start_listening()
        elif self.state == OUVINDO:
            await self._finish_conversation()
        # PENSANDO/FALANDO: ignorado (também suspende palmas e botão)

    async def _start_listening(self) -> None:
        from backend.audio.recorder import AudioError, Recorder

        await self._broadcast({"type": "reset"})
        try:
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
        from backend.services.llm import LLMError, ask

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

                answer = await asyncio.to_thread(ask, text)
                await self._broadcast({"type": "response", "text": answer})

                await self._set_state(FALANDO)
                from backend.audio.speaker import speak

                await asyncio.to_thread(speak, answer)  # bloqueante: não grava enquanto fala
                await self._set_state(AGUARDANDO)
            except AudioError as e:
                await self._error(str(e))
            except LLMError as e:
                await self._error(str(e))
            except Exception:
                log.exception("falha inesperada")
                await self._error("Algo deu errado. Tente novamente.")
