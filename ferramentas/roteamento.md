# Roteamento de skills

Regras de desempate quando a escolha nativa ficaria entre duas ou mais skills. Uma regra entra aqui quando um erro de escolha se repetiu (registrado em `memoria/licoes.md`).

1. **Autoral vence terceiro** no mesmo assunto: a skill de `skills/` carrega o contexto do dono.
2. **Processo antes de execução**: brainstorming/planejamento (superpowers) antes de qualquer skill que construa algo.
3. **Superpowers para o ciclo de engenharia** (brainstorming → writing-plans → executing-plans → TDD → debugging → verificação). **Matt Pocock para as pontes com o GitHub e para entrevistas** (`grill-me`, `to-spec`, `to-tickets`, `triage`, `handoff`, `grill-with-docs`). Quando as duas cobrem o mesmo passo (TDD, debugging, code review), use a superpowers.
4. **`anthropic-skills:pdf` para fazer; `pdf-viewer` para olhar** (ver, anotar, assinar).
5. **Skill própria tem uma fonte só**: a pasta em `skills/`. A cópia enviada ao claude.ai é gerada com `bin/cerebro empacotar <skill>`.
6. **Plugin da conta que não aparece no catálogo não é usado** sem antes ser avaliado e registrado aqui.
7. **Não existe skill orquestradora.** Se este arquivo crescer além de ~20 regras ou os erros de escolha continuarem, a revisão semanal propõe uma (ADR).
