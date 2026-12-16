"""Cliente local do Ollama. A conversa pertence ao assistente, não ao cliente HTTP."""
import json
import socket
import sys
import urllib.error
import urllib.request

from backend import config


class LLMError(Exception):
    """Mensagem própria para o painel."""


def stream_answer(text, history=()):
    if not text.strip():
        raise LLMError("Não entendi a pergunta.")
    messages = [{"role": "system", "content": config.LLM_SYSTEM_PROMPT}]
    for question, answer in history:
        messages.extend([{"role": "user", "content": question},
                         {"role": "assistant", "content": answer}])
    messages.append({"role": "user", "content": text.strip()})
    payload = {
        "model": config.LLM_MODEL, "stream": True, "keep_alive": "30m",
        "think": config.LLM_THINK,
        "options": {"num_predict": config.LLM_MAX_TOKENS, "num_ctx": 8192, "temperature": 0.3},
        "messages": messages,
    }
    try:
        req = urllib.request.Request(
            config.OLLAMA_URL.rstrip("/") + "/api/chat",
            data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=config.LLM_TIMEOUT_S) as resp:
            received = False
            for line in resp:
                if not line.strip():
                    continue
                data = json.loads(line)
                if data.get("error"):
                    raise LLMError("Falha durante a geração no Ollama.")
                piece = (data.get("message") or {}).get("content", "")
                if not isinstance(piece, str):
                    raise ValueError
                if piece:
                    received |= bool(piece.strip())
                    yield piece
                if data.get("done"):
                    if data.get("done_reason") == "length":
                        raise LLMError("Resposta interrompida pelo limite de tokens. Peça uma parte por vez.")
                    if not received:
                        raise LLMError("O modelo não gerou resposta.")
                    return
            raise LLMError("A conexão com o Ollama terminou antes da resposta completa.")
    except urllib.error.HTTPError as e:
        if e.code == 404:
            raise LLMError(f"Modelo {config.LLM_MODEL} não está instalado no Ollama.") from e
        raise LLMError(f"O Ollama retornou erro HTTP {e.code}.") from e
    except (socket.timeout, TimeoutError) as e:
        raise LLMError("O modelo demorou demais para responder.") from e
    except urllib.error.URLError as e:
        raise LLMError("Não consegui falar com o Ollama. Ele está em execução?") from e
    except (ValueError, OSError, AttributeError) as e:
        raise LLMError("Resposta inválida do Ollama.") from e


def ask(text: str, history=()) -> str:
    return "".join(stream_answer(text, history)).strip()


def warmup():
    ask("Responda apenas OK.")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    try:
        print(ask(" ".join(sys.argv[1:]) or "Olá, quem é você?"))
    except LLMError as err:
        sys.exit(f"ERRO: {err}")
