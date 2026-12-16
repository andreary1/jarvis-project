# JARVIS

Assistente pessoal de voz local em português (MVP).

## Requisitos
- Windows, Python 3.11, [uv](https://docs.astral.sh/uv/) (`pip install --user uv` → `python -m uv`)
- Ollama em execução com `ollama pull qwen3.5:4b`. O primeiro uso do Whisper small e do Kokoro também requer internet.

## Executar
```powershell
$env:UV_SYSTEM_CERTS = "1"        # só se a rede tiver proxy TLS
python -m uv sync
python -m uv run python -m backend.main
```
Abra http://127.0.0.1:8000, clique em **Ativar JARVIS**, fale, clique em **Parar e enviar**. A primeira resposta é lenta (carga dos modelos).

Palmas (opcional): `$env:CLAP_ENABLED = "1"` antes de iniciar.

O painel mostra o resultado da carga dos três modelos. A resposta aparece durante a geração. **Interromper voz** silencia a leitura, mantendo o texto até a conclusão. O microfone fica disponível novamente ao voltar a Aguardando.

O servidor local mantém até seis pares de perguntas e respostas completas em RAM, compartilhados entre todas as abas. **Limpar conversa** apaga o contexto e limpa os painéis conectados. Reiniciar o servidor também apaga a memória. Mantenha o serviço em 127.0.0.1.

Configure pelo ambiente do processo, por exemplo `$env:MEMORY_TURNS = "0"` para desativar a memória. O padrão é `LLM_MAX_TOKENS=768`, `LLM_THINK=0` para reduzir a espera e `WHISPER_MODEL=small`. Também há `LLM_MODEL`, `LLM_SYSTEM_PROMPT`, `TTS_VOICE`, `LLM_TIMEOUT_S`, `MAX_RECORD_S` e `PORT`.

## Testes
```powershell
python -m uv run --with pytest python -m pytest tests -q
python -m uv run python -m tests.e2e_panel       # HTTP e WebSocket, modelos simulados
python -m uv run python -m tests.e2e_context     # memória e resposta longa com Ollama real
python -m uv run python -m tests.e2e_fake_mic    # conversa completa com microfone simulado
python -m uv run python -m tests.e2e_errors      # falhas de mic e LLM
```
Arquitetura e decisões: ver `CLAUDE.md`.
