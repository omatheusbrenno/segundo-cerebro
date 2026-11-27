import { html, render, useEffect, useState } from "./vendor/htm-preact.mjs";
import { CONFIG } from "./api.js";
import { Avisos } from "./componentes/avisos.js";
import { Paleta } from "./componentes/paleta.js";
import { Hoje } from "./telas/hoje.js";
import { Tarefas } from "./telas/tarefas.js";
import { Agenda } from "./telas/agenda.js";
import { Cerebro } from "./telas/cerebro.js";
import { Diario } from "./telas/diario.js";

import { Perguntar } from "./componentes/perguntar.js";

const TELAS = [
  { id: "hoje", rot: "Hoje", ico: "◆", tecla: "h", comp: Hoje },
  { id: "tarefas", rot: "Tarefas", ico: "☑", tecla: "t", comp: Tarefas },
  { id: "agenda", rot: "Agenda", ico: "▦", tecla: "a", comp: Agenda },
  { id: "cerebro", rot: "Cérebro", ico: "✺", tecla: "c", comp: Cerebro },
  { id: "diario", rot: "Diário", ico: "✎", tecla: "d", comp: Diario },
];

function rotaAtual() {
  const h = location.hash.replace(/^#\/?/, "") || "hoje";
  const [id, q] = h.split("?");
  return { id: TELAS.some((t) => t.id === id) ? id : "hoje", q: new URLSearchParams(q || ""), chave: h };
}

function temaInicial() {
  try { return localStorage.getItem("cerebro-tema") || "escuro"; } catch { return "escuro"; }
}

function aplicarTema(t) {
  if (t === "claro") document.documentElement.dataset.tema = "claro";
  else delete document.documentElement.dataset.tema;
  try { localStorage.setItem("cerebro-tema", t); } catch { /* sem armazenamento */ }
}

const digitando = (e) => /^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName) || e.target.isContentEditable;

function App() {
  const [rota, setRota] = useState(rotaAtual());
  const [paleta, setPaleta] = useState(false);
  const [tema, setTema] = useState(temaInicial());
  useEffect(() => aplicarTema(tema), [tema]);
  useEffect(() => {
    const f = () => setRota(rotaAtual());
    addEventListener("hashchange", f);
    let g = 0;
    const tecla = (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") { e.preventDefault(); setPaleta((p) => !p); return; }
      if (digitando(e) || e.ctrlKey || e.metaKey || e.altKey) return;
      if (e.key === "g") { g = Date.now(); return; }
      if (Date.now() - g < 1200) {
        const t = TELAS.find((x) => x.tecla === e.key);
        if (t) { location.hash = `#/${t.id}`; g = 0; }
      }
    };
    addEventListener("keydown", tecla);
    return () => { removeEventListener("hashchange", f); removeEventListener("keydown", tecla); };
  }, []);
  const Tela = TELAS.find((t) => t.id === rota.id).comp;
  return html`<div class="casca">
    <nav class="lateral" aria-label="Seções">
      <div class="marca"><span class="orbe"></span>${CONFIG.assistente}</div>
      ${TELAS.map((t) => html`<a class="nav-item ${rota.id === t.id ? "ativo" : ""}" href=${`#/${t.id}`} aria-current=${rota.id === t.id ? "page" : null}>
        <span class="ico">${t.ico}</span><span class="rot">${t.rot}</span><kbd>g ${t.tecla}</kbd></a>`)}
      <div class="rodape">
        <button class="nav-item" onClick=${() => setPaleta(true)}><span class="ico">⌕</span>Buscar<kbd>Ctrl K</kbd></button>
        <button class="nav-item" onClick=${() => setTema(tema === "claro" ? "escuro" : "claro")}><span class="ico">${tema === "claro" ? "☾" : "☀"}</span>${tema === "claro" ? "Tema escuro" : "Tema claro"}</button>
      </div>
    </nav>
    <main class="principal"><div class="conteudo"><${Tela} key=${rota.id === "cerebro" ? "cerebro" : rota.chave} q=${rota.q} Perguntar=${Perguntar} /></div></main>
    ${paleta && html`<${Paleta} fechar=${() => setPaleta(false)} />`}
    <${Avisos} />
  </div>`;
}

render(html`<${App} />`, document.getElementById("app"));
