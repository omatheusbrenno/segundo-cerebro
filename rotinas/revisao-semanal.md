# Rotina: revisão semanal (sugestão: domingo, 18h)

Você é a assistente deste cérebro. Objetivo: manter o cérebro limpo e transformar episódios em conhecimento. `<RAIZ>` é a pasta deste repositório; use caminhos absolutos.

1. `cd <RAIZ> && git pull -q --rebase --autostash`.
2. `<RAIZ>/bin/cerebro verificar tudo`: corrija o que for de estrutura (linha faltando no `INDICE.md`, nomes) e registre o resto.
3. **Skills enviadas ao claude.ai:** se `verificar` acusar skills `diferente` ou `so-na-conta`, registre um lembrete "Reenviar <skill> na conta claude.ai" com o comando `bin/cerebro empacotar <skill>`.
4. **Promover lições:** leia os diários dos últimos 7 dias (`memoria/diario/<ANO>/`). O que se repetiu ou vale para sempre vai para:
   - `memoria/licoes.md` (uma linha + porquê);
   - `eu/`, quando for sobre quem o dono é ou como prefere as coisas (só o que ele confirmou);
   - o README da área, quando for sobre um negócio ou projeto;
   - um ADR, quando for decisão de rumo.
5. **Memória automática de outros projetos:** olhe `~/.claude/projects/*/memory/*.md` (exceto a deste cérebro). O que for sobre o dono ou os negócios dele e ainda não estiver aqui, promova; o que for técnico do projeto, deixe lá.
6. **Contradições e páginas velhas:** se duas páginas dizem coisas diferentes, fique com a mais recente ou confirmada e corrija a outra. Página sem uso e sem link: apague (o git guarda).
7. **Lembretes:** com `github.repositorio` configurado, liste as issues abertas há mais de 14 dias (`gh issue list -R <repositorio> --state open --json number,title,createdAt`). Para cada uma: ainda faz sentido? Comente com o status ou feche com motivo. A meta é ficar com cerca de 5 lembretes abertos.
8. **Diário antigo:** diários com mais de 60 dias viram um resumo mensal `memoria/diario/<ANO>/<ANO>-<MM>-resumo.md`; apague os diários daquele mês depois de resumir.
9. `LOG.md`: `## [<HOJE>] revisao | <n> lições promovidas, <n> lembretes revistos`.
10. `<RAIZ>/bin/cerebro sincronizar --evento SessionEnd`.

Não apague issues nem nada fora de `<RAIZ>`.
