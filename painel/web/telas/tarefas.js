import { html, useEffect, useState } from "../vendor/htm-preact.mjs";
import { CONFIG, get } from "../api.js";
import { semAcento, idadeLegivel } from "../util.js";
import { AREAS, TIPOS, ListaTarefas, NovaTarefa } from "../componentes/tarefas.js";
import { lembrarTarefas } from "../componentes/paleta.js";

export function Tarefas({ q }) {
  const [d, setD] = useState(null);
  const [area, setArea] = useState("");
  const [tipo, setTipo] = useState("");
  const [busca, setBusca] = useState("");
  const carregar = () => get("/api/tarefas").then((x) => { setD(x); lembrarTarefas(x.tarefas); }).catch((e) => setD({ erro: e.message }));
  useEffect(() => { carregar(); }, []);
  const lista = (d && d.tarefas || []).filter((t) =>
    (!area || (area === "-" ? !t.area : t.area === area)) && (!tipo || t.tipo === tipo) &&
    (!busca || semAcento(t.titulo).includes(semAcento(busca))));
  const chip = (atual, set, v, rot) => html`<button class="chip ${atual === v ? "ativo" : ""}" onClick=${() => set(v)}>${rot}</button>`;
  return html`<div>
    <header class="cabecalho">
      <div><h1>Tarefas</h1><div class="sub">Issues abertas de ${CONFIG.repositorio || "(repositório não configurado)"}${d && d.idade != null ? ` · ${idadeLegivel(d.idade)}` : ""}</div></div>
      <input class="campo" style="max-width:280px" placeholder="Filtrar…" value=${busca} onInput=${(e) => setBusca(e.target.value)} aria-label="Filtrar tarefas" />
    </header>
    <section class="cartao" style="margin-bottom:16px">
      <h2>Nova</h2>
      <${NovaTarefa} comTipo autoFocus=${q.get("nova") === "1"} aoCriar=${carregar} />
    </section>
    <div class="chips" style="margin-bottom:8px">${chip(area, setArea, "", "Todas as áreas")}${AREAS.map(([k, n]) => chip(area, setArea, k, n))}${chip(area, setArea, "-", "Sem área")}</div>
    <div class="chips" style="margin-bottom:16px">${chip(tipo, setTipo, "", "Todos os tipos")}${TIPOS.map(([k, n]) => chip(tipo, setTipo, k, n))}</div>
    <section class="cartao">
      ${!d ? html`<div class="esqueleto"></div><div class="esqueleto"></div>` : d.erro ? html`<div class="aviso">${d.erro}</div>`
        : html`<${ListaTarefas} tarefas=${lista} aoMudar=${carregar} />`}
    </section>
  </div>`;
}
