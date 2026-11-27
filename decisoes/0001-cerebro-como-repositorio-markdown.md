# 0001 — O cérebro é um repositório Markdown único

- **Status:** aceita
- **Data:** _(data em que o dono criou este cérebro)_
- **Área:** todas

## Contexto
Contexto pessoal, decisões e tarefas costumam ficar espalhados entre apps, conversas e a memória de cada ferramenta de IA, que se perde quando se troca de máquina ou de modelo. O dono quer um cérebro perene, independente de IA e de máquina, barato em tokens e capaz de evoluir.

## Decisão
Um único repositório git de Markdown, com `AGENTS.md` como regra única para qualquer IA, `INDICE.md` + `LOG.md` como mapa e linha do tempo (padrão "LLM Wiki"), camadas semântica (`eu/`, `areas/`), episódica (`memoria/`) e procedural (`skills/`), ADRs em `decisoes/` e PRDs em `projetos/`. Instalação, sincronização e verificação pelo `bin/cerebro`.

## Consequências
- Um `git clone` + `bin/cerebro instalar` reconstrói tudo numa máquina nova.
- Custo fixo por sessão pequeno: o núcleo global tem até mil tokens e o resto é lido sob demanda.
- Toda mudança vira commit automático; segredos são bloqueados antes do commit.
- O repositório deve ser **privado**: ele guarda a vida do dono.
