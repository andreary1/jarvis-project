---
name: jarvis-diagnostics
description: Diagnostica o ambiente local do JARVIS, Python uv Ollama modelos microfone e dependências; use durante bloqueios de instalação ou execução.
---

# Diagnóstico do JARVIS

1. Leia CLAUDE.md, pyproject.toml e .env.example. Identifique a fase e os sintomas. Não imprima segredos do .env.
2. Verifique Windows/sistema real, Python, uv, espaço em disco, RAM e GPU por ferramentas disponíveis. Rode comandos de versão antes de instalar.
3. Verifique o serviço local Ollama, os modelos disponíveis (por exemplo, ollama list) e uma pergunta curta se o modelo estiver pronto. Não suponha que a variante sugerida existe.
4. Quando sounddevice estiver instalado, enumere dispositivos disponíveis e confirme microfone e saída; valide permissões e formato de áudio. Não grave sem aviso.
5. Teste importação e execução mínima de cada biblioteca instalada. Identifique a primeira falha, versão e mensagem relevante. Consulte documentação oficial/Context7 quando disponível.
6. Proponha a menor correção compatível com o prazo. Evite reinstalações globais, mudanças destrutivas ou downloads grandes sem confirmação. Não execute todos os modelos pesados simultaneamente.
7. Reporte OK / BLOQUEADO / NÃO TESTADO por componente, causa provável, evidência, correção sugerida e próximo teste. Não confunda importação com funcionamento real.
