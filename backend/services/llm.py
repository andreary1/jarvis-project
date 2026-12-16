"""Camada de IA local: conversa com o Ollama via HTTP (somente stdlib).

Por que chamada direta ao Ollama (fallback atual) e não o OpenJarvis: o
PyPI tem "openjarvis" 1.0.2 (origem/API não validadas), e o instalador oficial
clona o repositório e compila uma extensão Rust (MSVC), pesado demais para o
prazo do MVP. `ask()` é o ponto único de substituição caso ele seja integrado depois.

Interface pública: LLMError, ask(text) -> str, warmup() -> None.
"""
import json
import socket
import sys
import urllib.error
import urllib.request

from backend import config


class LLMError(Exception):
    """Falha do LLM; a mensagem é curta, em português, própria para o usuário."""


def _chat(text: str, timeout: float) -> str:
    payload = {
        "model": config.LLM_MODEL,
        "stream": False,
        "keep_alive": "30m",
        "think": False,  # o raciocínio consome o num_predict e a resposta volta vazia
        "options": {"num_predict": 120},
        "messages": [
            {"role": "system", "content": config.LLM_SYSTEM_PROMPT},
            {"role": "user", "content": text},
        ],
    }
    try:
        req = urllib.request.Request(
            config.OLLAMA_URL.rstrip("/") + "/api/chat",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        if e.code == 404:
            raise LLMError(f"Modelo {config.LLM_MODEL} não está instalado no Ollama.") from e
        raise LLMError("O Ollama retornou um erro.") from e
    except (socket.timeout, TimeoutError) as e:
        raise LLMError("O modelo demorou demais para responder.") from e
    except urllib.error.URLError as e:
        if isinstance(e.reason, (socket.timeout, TimeoutError)):
            raise LLMError("O modelo demorou demais para responder.") from e
        raise LLMError("Não consegui falar com o Ollama. Ele está em execução?") from e
    except (ValueError, OSError) as e:
        raise LLMError("Resposta inválida do Ollama.") from e
    return str((data.get("message") or {}).get("content") or "").strip()


def ask(text: str) -> str:
    """Envia o texto ao modelo e devolve uma resposta curta em português."""
    if not text or not text.strip():
        raise LLMError("Não entendi a pergunta.")
    answer = _chat(text.strip(), config.LLM_TIMEOUT_S)
    if not answer:
        raise LLMError("O modelo não gerou resposta.")
    return answer


def warmup() -> None:
    """Carrega o modelo na memória; nunca levanta exceção."""
    try:
        _chat("Olá", config.LLM_TIMEOUT_S)
    except Exception:
        pass


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    question = " ".join(sys.argv[1:]) or "Olá, quem é você?"
    try:
        print(ask(question))
    except LLMError as err:
        print(f"ERRO: {err}", file=sys.stderr)
        sys.exit(1)
