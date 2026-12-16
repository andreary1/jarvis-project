# JARVIS — assistente de voz local (MVP)

Fluxo: botão (ou 2 palmas) → microfone → faster-whisper → LLM local → Kokoro → alto-falante. Painel web mostra os estados.

## Arquitetura
- `backend/main.py` — FastAPI: serve `frontend/` e o WebSocket `/ws`; pré-carrega modelos; liga palmas se `CLAP_ENABLED=1`.
- `backend/assistant.py` — máquina de estados AGUARDANDO→OUVINDO→PENSANDO→FALANDO. `activate()` é a ÚNICA entrada (botão e palmas): alterna iniciar/encerrar escuta. Qualquer erro emite `error` e volta a AGUARDANDO.
- `backend/services/llm.py` — `ask(text)->str`, `LLMError`, `warmup()`. Ollama direto via HTTP (stdlib).
- `backend/audio/` — `recorder.py` (Recorder, AudioError), `transcriber.py`, `speaker.py` (`speak()` bloqueante), `clap_detector.py`.
- `backend/config.py` — todas as configs, via variáveis de ambiente.
- WebSocket envia `state|health|transcript|partial|response|error|reset` e recebe `activate|interrupt|clear` pelo campo `type`.

## Decisões técnicas
- **OpenJarvis não instalado**: o instalador oficial compila extensão Rust (MSVC) — pesado para o prazo. `ask()` é o ponto único de troca (há pacote `openjarvis` 1.0.x no PyPI, não avaliado).
- Python 3.11 fixado em `.python-version`; `python` solto no PATH é 3.15 → sempre usar `python -m uv run`.
- Rede com proxy TLS: usar `UV_SYSTEM_CERTS=1`. `winget install` precisa de `--source winget`.
- Kokoro usa a voz `pf_dora` em pt-BR. Whisper `small`, CPU, int8, beam 5.
- Não grava enquanto fala: `speak()` bloqueia dentro de FALANDO; palmas são pausadas fora de AGUARDANDO.
- Ollama com Qwen 3.5 4B, streaming, até 768 tokens, timeout de leitura de 120 s. O Assistant mantém seis turnos completos em RAM e uma fila de fala por frase.

## Limitações conhecidas
- O desempenho varia conforme a CPU, a memória disponível e o tamanho da resposta.
- Palmas só validadas com sinais sintéticos; ajustar limiares com palmas reais.
- Para reduzir o consumo de memória, experimente `WHISPER_MODEL=base` e verifique a precisão em nomes e números.
- E2E automatizado usa microfone simulado (`tests/e2e_fake_mic.py`); conversa com voz real no microfone precisa de teste manual.
