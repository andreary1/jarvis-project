---
name: jarvis-smoke-test
description: Valida o fluxo mínimo real do JARVIS e sua recuperação de erros antes da demonstração; use após integração ou mudanças nos módulos.
---

# Smoke test do JARVIS

Leia README.md e CLAUDE.md. Use os comandos e endpoints realmente implementados, sem inventar rotas.

## Verificação incremental
- Execute os testes automatizados disponíveis.
- Confirme resposta real do LLM local a uma pergunta curta em português.
- Com confirmação do usuário, grave uma frase e verifique a transcrição real.
- Sintetize e reproduza uma frase; solicite confirmação de que é audível quando necessário.
- Inicie o backend local e abra o painel. Teste conexão, ativação e apresentação da transcrição/resposta.

## Ponta a ponta
- Realize duas conversas por botão: AGUARDANDO → OUVINDO → PENSANDO → FALANDO → AGUARDANDO.
- Teste entrada vazia, falha controlada do LLM e retorno ao estado inicial; verifique que nova ativação é bloqueada durante o processamento.
- Confirme que a reprodução não realimenta o microfone.
- Se palmas estiverem implementadas, teste duas palmas, palma isolada e desativação nos estados ocupados. Não bloqueie a entrega pela ausência desse extra.

## Relatório
Para cada cenário registre PASSOU, FALHOU ou NÃO TESTADO, evidência e se o teste foi real, automatizado ou simulado.
Mantenha dados locais; não salve gravações pessoais. Não declare sucesso de hardware por mocks. Se não houver acesso a microfone ou alto-falante, forneça passos manuais curtos.
Só considere demonstrável quando o fluxo real completo estiver validado; liste impedimentos e ações prioritárias.
