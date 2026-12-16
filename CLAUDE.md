# JARVIS — assistente de voz local (MVP)

Fluxo: botão (ou 2 palmas) → microfone → faster-whisper → LLM local → Kokoro → alto-falante. Painel web mostra os estados.

## Arquitetura
- `backend/main.py` — FastAPI: serve `frontend/` e o WebSocket `/ws`; pré-carrega modelos; liga palmas se `CLAP_ENABLED=1`.
- `backend/assistant.py` — máquina de estados AGUARDANDO→OUVINDO→PENSANDO→FALANDO. `activate()` é a ÚNICA entrada (botão e palmas): alterna iniciar/encerrar escuta. Qualquer erro emite `error` e volta a AGUARDANDO.
- `backend/services/llm.py` — `ask(text)->str`, `LLMError`, `warmup()`. Ollama direto via HTTP (stdlib).
- `backend/audio/` — `recorder.py` (Recorder, AudioError), `transcriber.py`, `speaker.py` (`speak()` bloqueante), `clap_detector.py`.
- `backend/config.py` — todas as configs, via variáveis de ambiente.
- WebSocket: servidor→cliente `state|transcript|response|error|reset`; cliente→servidor `{"type":"activate"}`.

## Decisões técnicas
- **OpenJarvis não instalado**: o instalador oficial compila extensão Rust (MSVC) — pesado para o prazo. `ask()` é o ponto único de troca (há pacote `openjarvis` 1.0.x no PyPI, não avaliado).
- Python 3.11 fixado em `.python-version`; `python` solto no PATH é 3.15 → sempre usar `python -m uv run`.
- Rede com proxy TLS: usar `UV_SYSTEM_CERTS=1`. `winget install` precisa de `--source winget`.
- Kokoro traz espeak-ng via pip; pt-BR com `lang_code='p'`, voz `pf_dora`. Whisper `base`, CPU, int8.
- Não grava enquanto fala: `speak()` bloqueia dentro de FALANDO; palmas são pausadas fora de AGUARDANDO.
- LLM: `keep_alive=30m`, `num_predict=120`, timeout 120 s, resposta em ≤2 frases.

## Limitações conhecidas
- CPU fraca/7,9 GB RAM: ~40 s de LLM e ~20 s de TTS por turno (antes de encurtar as respostas). Considere reduzir a resposta ou usar GPU.
- Palmas só validadas com sinais sintéticos; ajustar limiares com palmas reais.
- Whisper `base` erra nomes ("Jervis"); `WHISPER_MODEL=small` melhora, com mais latência.
- E2E automatizado usa microfone simulado (`tests/e2e_fake_mic.py`); conversa com voz real no microfone precisa de teste manual.
