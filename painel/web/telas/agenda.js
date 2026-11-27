import { html, useEffect, useState } from "../vendor/htm-preact.mjs";
import { CONFIG, get } from "../api.js";
import { agruparPorDia, corDoCalendario, horaDe, isoLocal, semanaDe } from "../util.js";

const CALS = CONFIG.calendarios || [];

export function Agenda() {
  const [base, setBase] = useState(new Date());
  const [d, setD] = useState(null);
  const [ocultos, setOcultos] = useState(new Set());
  const dias = semanaDe(base);
  const inicio = isoLocal(dias[0]), fim = isoLocal(dias[6]);
  useEffect(() => {
    setD(null);
    get(`/api/agenda?inicio=${inicio}&fim=${fim}`).then(setD).catch((e) => setD({ erro: e.message }));
  }, [inicio]);
  const mover = (n) => setBase(new Date(dias[0].getFullYear(), dias[0].getMonth(), dias[0].getDate() + n * 7));
  const porDia = agruparPorDia((d && d.eventos || []).filter((e) => !ocultos.has(e.calendario)));
  const hoje = isoLocal(new Date());
  const alternar = (c) => setOcultos((s) => { const n = new Set(s); n.has(c) ? n.delete(c) : n.add(c); return n; });
  const titulo = `${dias[0].toLocaleDateString("pt-BR", { day: "numeric", month: "short" })} – ${dias[6].toLocaleDateString("pt-BR", { day: "numeric", month: "short", year: "numeric" })}`;
  return html`<div>
    <header class="cabecalho">
      <div><h1>Agenda</h1><div class="sub">${titulo} · só leitura</div></div>
      <div class="linha-form">
        <button class="botao fantasma" onClick=${() => mover(-1)} aria-label="Semana anterior">←</button>
        <button class="botao fantasma" onClick=${() => setBase(new Date())}>Hoje</button>
        <button class="botao fantasma" onClick=${() => mover(1)} aria-label="Próxima semana">→</button>
      </div>
    </header>
    <div class="chips" style="margin-bottom:16px">
      ${CALS.map((c) => html`<button class="chip ${ocultos.has(c) ? "" : "ativo"}" onClick=${() => alternar(c)}>
        <span class="ponto" style=${{ background: corDoCalendario(c) }}></span>${c}</button>`)}
    </div>
    ${d && d.erro && html`<div class="aviso" style="margin-bottom:16px">${d.erro}</div>`}
    <div class="semana">
      ${dias.map((dia) => {
        const iso = isoLocal(dia);
        const evs = (porDia.get(iso) || []).sort((a, b) => (a.dia_inteiro === b.dia_inteiro ? (a.inicio < b.inicio ? -1 : 1) : a.dia_inteiro ? -1 : 1));
        return html`<div class="dia ${iso === hoje ? "hoje" : ""}" key=${iso}>
          <div class="dia-topo"><span>${dia.toLocaleDateString("pt-BR", { weekday: "short" })}</span><b>${dia.getDate()}</b></div>
          ${!d ? html`<div class="esqueleto"></div>` : evs.map((e) => html`<div class="ev-mini" style=${{ borderColor: corDoCalendario(e.calendario) }}>
            <div class="h">${e.dia_inteiro ? "dia todo" : `${horaDe(e.inicio)}–${horaDe(e.fim)}`}</div>${e.titulo}</div>`)}
        </div>`;
      })}
    </div>
  </div>`;
}
