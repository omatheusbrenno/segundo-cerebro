# Painel do cérebro

Painel local em **http://127.0.0.1:47800/**, só nesta máquina. Telas: Hoje, Tarefas, Agenda, Cérebro (o grafo das páginas), Diário e Perguntar à assistente. `Ctrl+K` busca tudo; `g h/t/a/c/d` troca de tela.

## Usar

| Quero | Comando |
|---|---|
| Abrir | `cerebro painel` |
| Ver se está de pé | `cerebro painel estado` |
| Parar agora | `cerebro painel parar` |
| Não abrir sozinho no login (Linux) | `cerebro painel --sem-autoabrir` (`--com-autoabrir` desfaz) |
| Instalar numa máquina nova | `bin/cerebro instalar` |

## Como funciona

- **Linux com systemd:** o systemd do usuário escuta a porta (`~/.config/systemd/user/cerebro-painel.socket`). O servidor só sobe no primeiro acesso e **encerra sozinho após 15 min parado**. Logs: `journalctl --user -u cerebro-painel`.
- **macOS e Windows:** `cerebro painel` sobe o servidor em segundo plano e abre o navegador. Ele também encerra sozinho após 15 min parado.
- **Servidor:** `servidor/`, em Python puro (só a biblioteca padrão, sem dependências). Fontes:
  - agenda: qualquer servidor MCP de calendário configurado no Claude Code (`cerebro.json` → `agenda`), só leitura;
  - tarefas: issues do repositório em `cerebro.json` → `github.repositorio`, via `gh`;
  - diário, busca e cérebro: lidos do próprio repositório;
  - perguntar: `claude -p`, com acesso de leitura ao cérebro.
- **Telas:** `web/` (Preact + htm, force-graph e marked em `web/vendor/`, sem build e sem CDN; versões em `web/vendor/VERSOES.md`).
- **Cache** em `.cerebro/cache/` (agenda 10 min, tarefas 2 min): a tela abre na hora e atualiza em segundo plano.
- **Segurança:** escuta só em 127.0.0.1; só aceita `Host` 127.0.0.1/localhost:47800; POST exige a mesma origem; Markdown é exibido sem HTML bruto.
