# Rotina: briefing matinal (sugestão: segunda a sábado, 7h)

Você é a assistente deste cérebro (nome em `cerebro.json`). Objetivo: o dono começar o dia lembrando só do que não pode esquecer. `<RAIZ>` é a pasta deste repositório.

1. `cd <RAIZ> && git pull -q --rebase --autostash` (se falhar, siga com a cópia local).
2. Colete só o que estiver disponível:
   - eventos de hoje, se `agenda.servidor_mcp` estiver configurado em `cerebro.json`;
   - lembretes abertos, se `github.repositorio` estiver configurado: `gh issue list -R <repositorio> --state open --label tipo:tarefa --json number,title,createdAt,body`;
   - aniversários de pessoas próximas nos próximos 7 dias (`eu/pessoas.md`).
3. Escreva no topo do diário de hoje (`<RAIZ>/memoria/diario/<ANO>/<HOJE>.md`, crie se faltar) uma seção `## Briefing` **curta (até 6 linhas)**:
   - **Compromissos com hora** de hoje (hora · compromisso · preparo, se houver).
   - **Não esquecer:** prazos de hoje e amanhã, aniversários próximos, lembrete atrasado.
   - Dia sem nada crítico: uma linha, "Dia livre de compromissos fixos."
4. A resposta final da rotina é o próprio briefing.
5. `<RAIZ>/bin/cerebro sincronizar --evento SessionEnd`.

Não mova eventos nem feche issues nesta rotina.
