# Catálogo de ferramentas

Consulto este arquivo **só quando duas ou mais ferramentas servirem** ao pedido. Uma linha por intenção. Desempates finos: `roteamento.md`. Origem: **A** autoral (`skills/`), **Ant** Anthropic, **MP** Matt Pocock, **SP** superpowers, **Pl** plugin da conta, **C** conector. "Conta" = autoral também enviada ao claude.ai (precisa reenviar quando muda; `bin/cerebro verificar drift`). Ferramentas de terceiros citadas aqui só funcionam se estiverem instaladas.

## Pensar, planejar, construir

| Intenção | Preferida | Alternativa | Não usar quando |
|---|---|---|---|
| Ideia nova, feature, projeto (antes de construir) | SP `brainstorming` | MP `grill-me` (só entrevista, sem design) | pedido já está claro e pequeno |
| Entrevista para levantar contexto (`eu/`) | A `entrevistar-dono` | MP `grill-me` | — |
| Conversa → especificação / PRD | MP `to-spec` | SP `writing-plans` (plano de implementação) | — |
| Especificação → issues no GitHub | MP `to-tickets` | — | — |
| Triagem de issues | MP `triage` | — | — |
| Plano de implementação | SP `writing-plans` | — | — |
| Executar plano | SP `executing-plans` / `subagent-driven-development` | MP `implement-spec` | — |
| TDD | SP `test-driven-development` | MP `tdd` | — |
| Bug / falha | SP `systematic-debugging` | MP `diagnosing-bugs` | — |
| Revisão de código | `code-review` (nativa) | SP `requesting-code-review`, MP `code-review` | — |
| Arquitetura de código existente | MP `improve-codebase-architecture` | `engineering:architecture` (Pl) | — |
| Glossário e ADRs durante a conversa | MP `grill-with-docs` | — | fora de projeto de software: escrever direto em `glossario.md` / `decisoes/` |
| Passar a conversa para outra sessão | MP `handoff` | — | — |
| Pesquisa com citações | `anthropic-skills:deep-research` (Ant) | MP `research` | resposta rápida: WebSearch |
| Escrever para agentes (skills, prompts) | MP `writing-for-agents` | SP `writing-skills`, Ant `skill-creator` | — |

## Documentos, mídia e conteúdo

| Intenção | Preferida | Alternativa | Não usar quando |
|---|---|---|---|
| Documento para pessoas lerem/editarem | Ant `docs` (Claude Docs) | Ant `docx` se pedirem .docx | — |
| PDF: gerar, extrair, mesclar | Ant `pdf` | Pl `pdf-viewer` só para ver/anotar/assinar | — |
| Planilha | Ant `xlsx` | — | — |
| Apresentação | Artifact Slides | Ant `pptx` se pedirem .pptx | — |
| Página, painel, protótipo visual | Artifact | Ant `web-artifacts-builder` | — |
| Post/roteiro para redes | Pl `marketing:content-creation` + `eu/` (voz) | Pl `small-business:social-content-engine` | — |
| Arte no Canva | Pl `canva` | — | — |
| Imagem, vídeo, voz | C criativo (`creative_*`) | — | — |

## Alimentar o cérebro

| Intenção | Preferida | Alternativa | Não usar quando |
|---|---|---|---|
| Documentos, anotações, transcrições → páginas | A `alimentar-cerebro` | — | — |
| Conhecer o dono por perguntas | A `entrevistar-dono` | MP `grill-me` | — |

## Negócios e trabalho

| Intenção | Preferida | Alternativa | Não usar quando |
|---|---|---|---|
| Auditoria comercial / growth | Pl `small-business:growth-pulse` | — | — |
| Rotina de empresa de uma pessoa | Pl `small-business:smb-router` | — | — |

Acrescente aqui as skills próprias do dono quando ele criar (`skills/<nome>/SKILL.md`).

## Conectores e acesso ao mundo

| Intenção | Ferramenta | Observação |
|---|---|---|
| Agenda | C Google Calendar ou outro servidor MCP | o painel usa `cerebro.json` → `agenda.servidor_mcp` |
| Arquivos | C Google Drive | — |
| GitHub (issues, PRs, repo) | `gh` | repositório do cérebro: `cerebro.json` → `github.repositorio` |
| Navegar com a conta do dono | Claude in Chrome | sem senhas; compras só com confirmação |
| Páginas locais / dev server | navegador do app | — |
| Tarefas agendadas | scheduled-tasks | rotinas em `rotinas/` |
