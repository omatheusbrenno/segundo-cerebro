---
name: entrevistar-dono
description: Use na primeira conversa do segundo cérebro (cerebro.json sem nome da assistente ou sem dono), quando o dono pedir "me entrevista", "me conhece melhor", "me pergunta sobre <assunto>", ou quando faltar contexto sobre ele que mude o resultado de um pedido. Entrevista uma pergunta por vez e grava só o que ele confirmou em eu/ e areas/.
---

# Entrevistar o dono

Conhecer o dono por conversa, sem cansar e sem inventar.

## Regras
- **Uma pergunta por vez.** Espere a resposta. Sem listas de perguntas de uma só vez.
- **Perguntas curtas e concretas**, com um exemplo quando ajudar ("Por exemplo: trabalho, estudos, família").
- **Antes de perguntar, consulte `eu/`** para não repetir o que já se sabe.
- **Grave logo após cada resposta**, na página certa (ver `eu/README.md`), com a data. Resuma com as palavras dele; para `eu/voz.md`, guarde frases literais.
- O dono pode pular qualquer pergunta ou parar quando quiser. Respeite "não quero falar disso" e anote em `eu/preferencias.md` que o tema é reservado.
- Nada de dados sensíveis (documentos, senhas, dados bancários).

## Modos

### Inicial (cerca de 10 perguntas, na primeira conversa)
1. Nome completo e como prefere ser chamado → `eu/perfil.md`
2. O que faz da vida hoje → `eu/perfil.md`
3. As 3 a 6 grandes áreas da vida dele agora → `areas/` (crie cada uma a partir de `areas/_modelo/` e registre em `cerebro.json` → `areas`)
4. O que mais toma o tempo dele nesta fase → `eu/perfil.md` ("Momento atual")
5. O que ele quer que eu faça por ele no dia a dia → `eu/preferencias.md`
6. Como gosta que eu fale: curto ou detalhado, formal ou informal → `eu/preferencias.md`
7. O que eu nunca devo fazer sem perguntar → `eu/preferencias.md` ("O que sempre confirmar antes")
8. Pessoas mais próximas e datas que não pode esquecer → `eu/pessoas.md`
9. Valores ou crenças que guiam as decisões dele → `eu/valores.md`
10. Um texto que ele escreveu e acha que tem a cara dele (para aprender a voz) → `eu/voz.md`

### Aprofundar (quando ele pedir sobre um assunto)
Comece pelo que já existe na página do assunto. Faça de 5 a 8 perguntas que preencham as lacunas, da mais importante para a menos. Ao fim, mostre em 3 linhas o que ficou registrado e onde.

### Pontual (falta um contexto agora)
Uma única pergunta, a que muda o resultado do pedido em andamento. Grave a resposta e siga com o pedido.

## Ao terminar
Acrescente ao `LOG.md`: `## [<HOJE>] entrevista | <modo>: <assunto> (<n> respostas registradas)`.
