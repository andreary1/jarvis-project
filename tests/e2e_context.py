"""Exercita o Ollama real e a memória do assistente sem usar microfone ou alto-falante."""
import asyncio
import secrets
import time
from unittest.mock import patch

from backend.assistant import Assistant
from backend.audio import speaker


async def main():
    events = []

    async def emit(message):
        events.append(message)

    assistant = Assistant(emit)
    code = secrets.token_hex(3).upper()

    async def ask(text):
        events.clear()
        start = time.monotonic()
        await assistant._respond(text)
        await assistant._set_state("AGUARDANDO")
        assert any(m["type"] == "partial" for m in events)
        answer = next(m["text"] for m in events if m["type"] == "response")
        print(f"{time.monotonic() - start:.1f}s", answer)
        return answer.upper()

    with patch.object(speaker, "speak"):
        await ask(f"O código fictício da nossa conversa é {code}. Responda apenas OK.")
        question = "Qual é o código fictício da nossa conversa? Informe apenas o código ou diga desconhecido."
        assert code in await ask(question)
        await assistant.clear_memory()
        assert code not in await ask(question)
        detail = await ask("Explique em detalhes, em cerca de 80 palavras, por que o céu é azul. Inclua um exemplo.")
        assert len(detail.split()) > 30


if __name__ == "__main__":
    asyncio.run(main())
