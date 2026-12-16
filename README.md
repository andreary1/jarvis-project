# JARVIS

Esqueleto inicial do MVP de um assistente de voz local em português.
Este repositório ainda não contém funcionalidades implementadas.

## Objetivo

Ativação manual pelo painel → captura de áudio → transcrição → IA local → resposta em voz alta.

## Preparação

1. Instale Python 3.11 e uv.
2. Coloque o documento original `JARVIS_Guia_Tecnico.pdf` na raiz do projeto.
3. Execute `uv sync` para preparar o ambiente inicial.
4. Copie `.env.example` para `.env` e ajuste após validar os componentes.
5. Abra a pasta no Claude Code e siga o `CLAUDE.md`.

As dependências específicas de áudio, IA e servidor devem ser adicionadas e testadas durante as fases de implementação. Ainda não há servidor executável.

## Organização

- `backend/`: servidor, configuração e orquestração.
- `backend/audio/`: microfone, transcrição, voz e detecção de palmas.
- `backend/services/`: integração com a IA local.
- `frontend/`: painel HTML, CSS e JavaScript.
- `tests/`: testes automatizados.

## Claude Code

O diretório .claude/ contém quatro agentes, duas skills e configuração de plugins de projeto. Os plugins não estão incluídos no ZIP: revise as fontes, confirme a confiança no projeto e instale/ative conforme solicitado pelo Claude Code. Se necessário, use os comandos abaixo na sessão Claude, um por vez:

- `/plugin install context7@claude-plugins-official`
- `/plugin install frontend-design@claude-plugins-official`
- `/plugin marketplace add DietrichGebert/ponytail`
- `/plugin install ponytail@ponytail`

Reabra a sessão se precisar carregar novas extensões. Verifique com /plugin, /agents e /mcp. Context7 pode solicitar autenticação; não compartilhe dados sensíveis. Use o modo Full do Ponytail (confira os comandos disponibilizados pela versão instalada). Se algum plugin falhar, prossiga sem ele.

Skills do projeto: `/jarvis-diagnostics` e `/jarvis-smoke-test`.

Primeiro prompt sugerido:

> Leia CLAUDE.md e o guia técnico. Faça o diagnóstico do ambiente, defina contratos mínimos e coordene os agentes de IA, áudio e frontend para avançar em paralelo em arquivos separados. Integre o fluxo manual primeiro. Use QA para validar cada entrega e não priorize as palmas antes da conversa completa.

Este ZIP fornece apenas a estrutura e instruções; não inclui models, plugins instalados, nem funcionalidades executáveis do JARVIS.
