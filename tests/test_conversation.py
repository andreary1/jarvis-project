import asyncio
import threading

import pytest

from backend import config
from backend.assistant import Assistant
from backend.audio import speaker
from backend.services import llm


def test_history_stream_interrupt_and_clear(monkeypatch):
    monkeypatch.setattr(config, "MEMORY_TURNS", 1)
    speaking = threading.Event()
    calls, events, spoken = [], [], []

    def stream(text, history):
        calls.append(history)
        yield "Primeira. "
        yield "Segunda."

    def say(text, stop):
        spoken.append(text)
        speaking.set()
        assert stop.wait(5)

    async def emit(message):
        events.append(message)

    async def run():
        assistant = Assistant(emit)
        for question in ("A", "B"):
            speaking.clear()
            task = asyncio.create_task(assistant._respond(question))
            assert await asyncio.to_thread(speaking.wait, 3)
            await assistant.interrupt()
            await task
        assert calls == [(), (("A", "Primeira. Segunda."),)]
        assert list(assistant.history) == [("B", "Primeira. Segunda.")]
        assert spoken == ["Primeira.", "Primeira."]
        assert [m["type"] for m in events].count("partial") == 4
        await assistant._set_state("AGUARDANDO")
        await assistant.clear_memory()
        assert not assistant.history
        assert events[-1]["type"] == "reset"

    monkeypatch.setattr(llm, "stream_answer", stream)
    monkeypatch.setattr(speaker, "speak", say)
    asyncio.run(run())


def test_failure_does_not_enter_memory(monkeypatch):
    def stream(*args):
        yield "Parcial"
        raise llm.LLMError("Falha")

    async def emit(message):
        pass

    monkeypatch.setattr(llm, "stream_answer", stream)
    assistant = Assistant(emit)
    with pytest.raises(llm.LLMError):
        asyncio.run(assistant._respond("Teste"))
    assert not assistant.history
