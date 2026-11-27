<div align="center">

# 🧠 Segundo Cérebro

**Uma assistente pessoal de IA que mora num repositório git seu: lembra do que você conta, organiza a sua vida e o seu trabalho, e evolui com você.**

[![testes](https://github.com/omatheusbrenno/segundo-cerebro/actions/workflows/testes.yml/badge.svg)](https://github.com/omatheusbrenno/segundo-cerebro/actions/workflows/testes.yml)
[![Licença MIT](https://img.shields.io/badge/licen%C3%A7a-MIT-blue.svg)](LICENSE)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white)
![Sem dependências](https://img.shields.io/badge/depend%C3%AAncias-zero-success)
![Claude Code](https://img.shields.io/badge/feito%20para-Claude%20Code-D97757)

</div>

---

Esta é a **casca**: a arquitetura completa, sem nenhum conteúdo pessoal e sem nome. Você clona, instala e, na primeira conversa, **a assistente pergunta se você quer escolher o nome dela ou prefere que ela proponha três**. Depois ela te entrevista e começa a montar o seu cérebro.

## O que você ganha

| | |
|---|---|
| 🗂️ **Memória que não some** | Tudo vira Markdown versionado em git. Troque de máquina ou de IA e nada se perde. |
| 💬 **Uma assistente com nome e voz** | Ela fala em primeira pessoa, conhece você pelas páginas de `eu/` e pergunta quando falta contexto. |
| 📥 **Alimentação fácil** | Mande documentos, anotações ou transcrições na conversa, ou solte arquivos em `fontes/entrada/`. A skill `alimentar-cerebro` distribui cada fato na página certa, com a fonte. |
| 🎤 **Entrevistas** | "Me entrevista sobre o meu trabalho": uma pergunta por vez, e só o que você confirmar é gravado. |
| 🔄 **Sincronização automática** | Hooks do Claude Code fazem commit a cada resposta e `pull`/`push` ao abrir e fechar a sessão. |
| 🛡️ **Segredos bloqueados** | Um `pre-commit` recusa tokens e chaves antes de entrarem no git. |
| 🖥️ **Painel local** | Hoje, Tarefas, Agenda, o grafo do cérebro, Diário e "Perguntar", em `http://127.0.0.1:47800`. |
| 🪶 **Leve** | CLI e servidor em Python puro, sem `pip install`. O núcleo carregado em toda sessão tem até mil tokens. |

## Começar em 5 minutos

**Você precisa de:** [Claude Code](https://claude.com/claude-code), `git` e Python 3.10 ou mais novo. O [`gh`](https://cli.github.com/) é opcional (tarefas no painel).

**1. Crie a sua cópia privada.** Clique em **Use this template → Create a new repository** e marque **Private**. O seu cérebro vai guardar a sua vida: não o deixe público.

**2. Clone e instale:**

```bash
git clone https://github.com/<seu-usuario>/<seu-cerebro>.git ~/cerebro
cd ~/cerebro
bin/cerebro instalar
```

No Windows (PowerShell):

```powershell
git clone https://github.com/<seu-usuario>/<seu-cerebro>.git $HOME\cerebro
cd $HOME\cerebro
.\bin\cerebro.ps1 instalar
```

**3. Converse:**

```bash
claude
```

Diga "oi". A assistente se apresenta, pergunta o seu nome, combina o nome dela com você, te entrevista (cerca de 10 perguntas) e cria as suas áreas. No fim, rode `cerebro instalar` de novo para ela passar a usar o nome escolhido em qualquer pasta.

## Como alimentar

- **Na conversa:** cole um texto, anexe um documento ou diga "guarda isso".
- **Pela caixa de entrada:** solte arquivos em `fontes/entrada/` e peça "processa a entrada".
- **Por entrevista:** "me entrevista sobre a minha saúde", "me pergunta sobre o meu negócio".
- **Por rotina (opcional):** os prompts de `rotinas/` fazem ingestão diária, briefing matinal e revisão semanal. Cadastre-os como tarefas agendadas no app do Claude.

## Como é organizado

```text
AGENTS.md        regras para qualquer IA (Claude, Codex, Cursor, Gemini…)
INDICE.md        o mapa: a IA lê primeiro e abre só o que precisa
LOG.md           linha do tempo (só acrescenta)
cerebro.json     nome da assistente e do dono, áreas, repositório de tarefas, agenda
eu/              quem você é: perfil, história, valores, voz, preferências, pessoas
assistente/      quem ela é: identidade, núcleo global, primeiro contato, capacidades
areas/           responsabilidades contínuas (trabalho, saúde, família…)
projetos/        esforços com fim (PRD + status)
decisoes/        ADRs: por que decidimos o que decidimos
memoria/         diário, lições, memória automática do Claude Code
fontes/          material bruto; fontes/entrada/ é a caixa de entrada
skills/          skills próprias (alimentar-cerebro, entrevistar-dono)
ferramentas/     catálogo de skills e conectores; regras de desempate
rotinas/         prompts das tarefas agendadas
painel/          painel local (servidor Python + telas sem build)
bin/cerebro      a CLI
```

A ideia vem do padrão **"LLM Wiki"**: a IA mantém um wiki em Markdown com índice e log, lê pouco e no tempo certo, e registra o que aprende. Tudo é texto puro, legível por você e por qualquer modelo.

## A CLI

| Comando | O que faz |
|---|---|
| `cerebro instalar` | liga as skills, a memória, o núcleo global e os hooks nesta máquina (idempotente; o que já existia vai para backup) |
| `cerebro verificar [estrutura\|segredos\|drift\|tudo]` | confere o índice, procura segredos e compara as skills com as enviadas ao claude.ai |
| `cerebro sincronizar` | chamado pelos hooks: commit local, `pull` e `push` |
| `cerebro sessoes --data AAAA-MM-DD` | resumo curto das sessões do Claude Code de um dia, para a ingestão diária |
| `cerebro empacotar <skill>` | gera o `.zip` de uma skill para enviar ao claude.ai |
| `cerebro painel [estado\|parar]` | abre, mostra ou para o painel local |

No Windows, use `bin\cerebro.cmd` ou `.\bin\cerebro.ps1`.

## Configuração opcional

Edite `cerebro.json` (ou peça para a assistente):

```json
{
  "assistente": { "nome": "" },
  "dono": { "nome": "" },
  "idioma": "pt-BR",
  "github": { "repositorio": "seu-usuario/seu-cerebro" },
  "areas": [{ "id": "trabalho", "nome": "Trabalho" }],
  "agenda": { "servidor_mcp": "nome-do-servidor-mcp", "ferramenta": "search_events", "calendarios": [] }
}
```

- **Tarefas:** com `github.repositorio`, lembretes viram issues e aparecem no painel (precisa do `gh` autenticado).
- **Agenda:** com um servidor MCP de calendário configurado no Claude Code, o painel mostra os seus eventos (só leitura).

## Sistemas suportados

| | Linux | macOS | Windows |
|---|---|---|---|
| CLI, skills, hooks, sincronização | ✅ | ✅ | ⚠️ beta |
| Painel | ✅ abre sozinho no login (systemd) | ✅ `cerebro painel` | ⚠️ beta (`cerebro painel`) |
| Testes no CI | ✅ | ✅ | ainda não |

No Windows, as pastas das skills viram *junctions* quando o modo desenvolvedor está desligado. Relatos de uso são bem-vindos nas issues.

## Privacidade e segurança

- O seu cérebro deve ficar num **repositório privado**.
- Credenciais pessoais, financeiras e de produção nunca passam pela assistente; credenciais de teste ficam em `.env` local, fora do git.
- Compras, pagamentos, mensagens em seu nome e exclusões definitivas exigem a sua confirmação, a cada vez.
- Detalhes e como relatar uma vulnerabilidade: [SECURITY.md](SECURITY.md).

## Desenvolvimento

```bash
python3 -m unittest discover tests
```

```bash
node --test tests/web/*.test.mjs
```

## Licença

[MIT](LICENSE). Use, adapte e compartilhe.
