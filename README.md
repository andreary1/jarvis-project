# JARVIS

Assistente pessoal de voz local em português (MVP).

## Requisitos
- Windows, Python 3.11, [uv](https://docs.astral.sh/uv/) (`pip install --user uv` → `python -m uv`)
- Ollama com o modelo: `ollama pull gemma4:e2b` (Ollama deve estar rodando: `ollama serve`)

## Executar
```powershell
$env:UV_SYSTEM_CERTS = "1"        # só se a rede tiver proxy TLS
python -m uv sync
python -m uv run python -m backend.main
```
Abra http://127.0.0.1:8000, clique em **Ativar JARVIS**, fale, clique em **Parar e enviar**. A primeira resposta é lenta (carga dos modelos).

Palmas (opcional): `$env:CLAP_ENABLED = "1"` antes de iniciar.

Config (variáveis de ambiente): `LLM_MODEL`, `WHISPER_MODEL`, `TTS_VOICE`, `LLM_TIMEOUT_S`, `MAX_RECORD_S`, `PORT`.

## Testes
```powershell
python -m uv run --with pytest python -m pytest tests -q
python -m uv run python -m tests.e2e_fake_mic    # conversa completa com microfone simulado
python -m uv run python -m tests.e2e_errors      # falhas de mic e LLM
```
Arquitetura e decisões: ver `CLAUDE.md`.
