# Segurança

## O seu cérebro é privado
Este repositório é um **modelo**. Ao usá-lo, crie a sua cópia como **repositório privado**: ele vai guardar a sua vida, o seu trabalho e as suas decisões.

## O que a casca já faz por você
- **Bloqueio de segredos:** o `bin/cerebro instalar` coloca um `pre-commit` que recusa commits com tokens, chaves privadas e senhas conhecidas (GitHub, OpenAI, Anthropic, AWS, Google, Slack e outros). A sincronização automática usa a mesma verificação.
- **`.env` fora do git:** arquivos `.env` e `*.credentials.json` são ignorados.
- **Painel só local:** o servidor escuta apenas em `127.0.0.1:47800`, recusa outro `Host`, exige a mesma origem nos POSTs e mostra Markdown sem HTML bruto.
- **Sem dependências externas:** a CLI e o servidor usam só a biblioteca padrão do Python. As bibliotecas do navegador vêm fixadas em `painel/web/vendor/` (sem CDN).
- **Limites da assistente:** compras, pagamentos, mensagens em nome do dono e exclusões definitivas exigem confirmação a cada vez (`AGENTS.md`).

## Como relatar uma vulnerabilidade
Não abra uma issue pública. Use **Security → Report a vulnerability** neste repositório no GitHub (relato privado). Respondo assim que possível.
