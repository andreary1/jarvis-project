"""Testes do caminho de erro do LLM (não provam a execução do modelo)."""
import io
import json

import pytest

from backend import config
from backend.services import llm


def test_ollama_fora_do_ar(monkeypatch):
    monkeypatch.setattr(config, "OLLAMA_URL", "http://127.0.0.1:1")
    with pytest.raises(llm.LLMError) as exc:
        llm.ask("olá")
    assert "Ollama" in str(exc.value)


def test_url_invalida(monkeypatch):
    monkeypatch.setattr(config, "OLLAMA_URL", "isso-nao-e-url")
    with pytest.raises(llm.LLMError):
        llm.ask("olá")


def test_texto_vazio():
    with pytest.raises(llm.LLMError):
        llm.ask("   ")


def test_warmup_reporta_falha(monkeypatch):
    monkeypatch.setattr(config, "OLLAMA_URL", "http://127.0.0.1:1")
    with pytest.raises(llm.LLMError):
        llm.warmup()


def test_pensamento_desligado(monkeypatch):
    monkeypatch.setattr(config, "LLM_THINK", False)
    enviado = {}

    def fake_urlopen(req, timeout):
        enviado.update(json.loads(req.data))
        return io.BytesIO(b'{"message":{"content":"Oi"}}\n{"message":{"content":"."},"done":true}')

    monkeypatch.setattr(llm.urllib.request, "urlopen", fake_urlopen)
    assert llm.ask("olá", [("Um", "Dois")]) == "Oi."
    assert [m["content"] for m in enviado["messages"][1:]] == ["Um", "Dois", "olá"]
    assert enviado["stream"] is True
    assert enviado["think"] is False


@pytest.mark.parametrize("body", [b'{"done":true}', b'{"message":{"content":"x"}}',
                                  b'{"error":"failed"}', b'invalido', b'{"done":true,"done_reason":"length"}'])
def test_rejeita_resposta_incompleta(monkeypatch, body):
    monkeypatch.setattr(llm.urllib.request, "urlopen", lambda *a, **kw: io.BytesIO(body))
    with pytest.raises(llm.LLMError):
        llm.ask("oi")
