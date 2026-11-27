import { html, useEffect, useState } from "../vendor/htm-preact.mjs";
import { get } from "../api.js";
import { Markdown } from "../componentes/markdown.js";

export function Diario({ q }) {
  const [datas, setDatas] = useState(null);
  const [atual, setAtual] = useState(q.get("data"));
  const [dia, setDia] = useState(null);
  useEffect(() => {
    get("/api/diario/datas").then((d) => {
      setDatas(d.datas);
      if (!atual && d.datas.length) setAtual(d.datas[0]);
    }).catch(() => setDatas([]));
  }, []);
  useEffect(() => {
    if (!atual) return;
    setDia(null);
    get(`/api/diario?data=${atual}`).then(setDia).catch((e) => setDia({ erro: e.message }));
  }, [atual]);
  const i = datas ? datas.indexOf(atual) : -1;
  const fmt = (iso) => new Date(`${iso}T12:00:00`).toLocaleDateString("pt-BR", { weekday: "short", day: "numeric", month: "short", year: "numeric" });
  return html`<div>
    <header class="cabecalho">
      <div><h1>Diário</h1><div class="sub">${atual ? fmt(atual) : "Resumos diários"}</div></div>
      <div class="linha-form">
        <button class="botao fantasma" disabled=${!datas || i < 0 || i >= datas.length - 1} onClick=${() => setAtual(datas[i + 1])} aria-label="Dia anterior">←</button>
        <button class="botao fantasma" disabled=${!datas || i <= 0} onClick=${() => setAtual(datas[i - 1])} aria-label="Dia seguinte">→</button>
      </div>
    </header>
    ${datas && !datas.length ? html`<div class="aviso">Ainda não há resumos. A rotina das 21h cria o primeiro.</div>` : html`<div class="duas">
      <nav class="lista-datas">${(datas || []).map((x) => html`<button class="nav-item ${x === atual ? "ativo" : ""}" onClick=${() => setAtual(x)}>${fmt(x)}</button>`)}</nav>
      <section class="cartao">${!dia ? html`<div class="esqueleto"></div>` : dia.erro ? html`<div class="aviso">${dia.erro}</div>`
        : dia.markdown ? html`<${Markdown} texto=${dia.markdown} base=${`memoria/diario/${atual.slice(0, 4)}/${atual}.md`} />` : html`<div class="vazio">Sem registro neste dia.</div>`}</section>
    </div>`}
  </div>`;
}
