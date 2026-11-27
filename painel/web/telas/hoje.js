import { html, useEffect, useState } from "../vendor/htm-preact.mjs";
import { CONFIG, get } from "../api.js";
import { saudacao, idadeLegivel } from "../util.js";
import { Markdown } from "../componentes/markdown.js";
import { ListaEventos } from "../componentes/agenda.js";
import { ListaTarefas, NovaTarefa } from "../componentes/tarefas.js";
import { lembrarTarefas } from "../componentes/paleta.js";

function Esqueleto({ n = 3 }) {
  return html`${Array.from({ length: n }, (_, i) => html`<div class="esqueleto" style=${{ width: `${90 - i * 15}%` }}></div>`)}`;
}

export function Cartao({ titulo, idade, filhos, classe = "", extra }) {
  return html`<section class="cartao ${classe}">
    <div class="cartao-topo"><h2>${titulo}</h2>${extra}${idade != null && html`<span class="idade">${idadeLegivel(idade)}</span>`}</div>
    ${filhos}
  </section>`;
}

export function Hoje({ q, Perguntar }) {
  const [d, setD] = useState(null);
  const [erro, setErro] = useState(null);
  const carregar = () => get("/api/hoje").then((x) => { setD(x); setErro(null); lembrarTarefas(x.tarefas.tarefas); }).catch((e) => setErro(e.message));
  useEffect(() => {
    carregar();
    // só atualiza com a janela visível: escondida, o servidor pode dormir após 15 min
    const t = setInterval(() => { if (!document.hidden) carregar(); }, 120000);
    const aoVoltar = () => { if (!document.hidden) carregar(); };
    document.addEventListener("visibilitychange", aoVoltar);
    return () => { clearInterval(t); document.removeEventListener("visibilitychange", aoVoltar); };
  }, []);
  const agora = new Date();
  const dataLonga = agora.toLocaleDateString("pt-BR", { weekday: "long", day: "numeric", month: "long" });
  const ag = d && d.agenda, ta = d && d.tarefas, di = d && d.diario;
  return html`<div>
    <header class="cabecalho">
      <div><h1>${saudacao(agora.getHours())}${CONFIG.dono ? `, ${CONFIG.dono.split(" ")[0]}` : ""}</h1><div class="sub">${dataLonga}</div></div>
    </header>
    ${erro && html`<div class="aviso" style="margin-bottom:16px">Não consegui falar com o painel: ${erro}</div>`}
    ${Perguntar && html`<div style="margin-bottom:16px"><${Cartao} titulo=${`Perguntar à ${CONFIG.assistente}`} filhos=${html`<${Perguntar} foco=${q.get("perguntar") === "1"} />`} /></div>`}
    <div class="grade">
      <div class="coluna">
        <${Cartao} titulo="Briefing" filhos=${!d ? html`<${Esqueleto} />` : di.briefing
          ? html`<${Markdown} texto=${di.briefing} base=${`memoria/diario/${d.data.slice(0, 4)}/${d.data}.md`} />`
          : html`<div class="vazio">Sem briefing hoje — a rotina do briefing preenche.</div>`} />
        <${Cartao} titulo="Lembretes" idade=${ta && ta.idade} extra=${html`<a href="#/tarefas" class="idade" style="margin-left:auto;margin-right:10px">${ta && ta.mais ? `+${ta.mais} · ` : ""}ver tudo</a>`}
          filhos=${!d ? html`<${Esqueleto} n=${3} />` : ta.erro ? html`<div class="aviso">${ta.erro}</div>`
            : !ta.tarefas.length ? html`<div class="vazio">Nada crítico pendente. O resto é com você.</div>`
            : html`<${ListaTarefas} tarefas=${ta.tarefas} max=${5} aoMudar=${carregar} />`} />
      </div>
      <div class="coluna">
        <${Cartao} titulo="Agenda de hoje" idade=${ag && ag.idade}
          filhos=${!d ? html`<${Esqueleto} n=${3} />` : ag.erro ? html`<div class="aviso">${ag.erro}</div>`
            : html`<${ListaEventos} eventos=${ag.eventos} />`} />
        <${Cartao} titulo="Captura rápida" filhos=${html`<${NovaTarefa} tipoPadrao="ideia" rotulo="Guardar" aoCriar=${carregar} />`} />
      </div>
    </div>
  </div>`;
}
