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


def test_warmup_nao_levanta(monkeypatch):
    monkeypatch.setattr(config, "OLLAMA_URL", "http://127.0.0.1:1")
    llm.warmup()


def test_pensamento_desligado(monkeypatch):
    """Com raciocínio ligado, o gemma4 gasta o num_predict e devolve conteúdo vazio."""
    enviado = {}

    def fake_urlopen(req, timeout):
        enviado.update(json.loads(req.data))
        return io.BytesIO(b'{"message": {"content": "Oi."}}')

    monkeypatch.setattr(llm.urllib.request, "urlopen", fake_urlopen)
    assert llm.ask("olá") == "Oi."
    assert enviado["think"] is False
