import { html } from "../vendor/htm-preact.mjs";
import { corDoCalendario, horaDe } from "../util.js";

export function ListaEventos({ eventos }) {
  if (!eventos || !eventos.length) return html`<div class="vazio">Agenda livre.</div>`;
  const ord = [...eventos].sort((a, b) => (a.dia_inteiro === b.dia_inteiro ? (a.inicio < b.inicio ? -1 : 1) : a.dia_inteiro ? -1 : 1));
  return html`${ord.map((e, i) => html`<div class="evento" key=${i}>
    <div class="barra" style=${{ background: corDoCalendario(e.calendario) }}></div>
    <div class="hora">${e.dia_inteiro ? "dia todo" : horaDe(e.inicio)}</div>
    <div>
      <div class="titulo">${e.titulo}</div>
      <div class="meta">${[e.calendario, e.local].filter(Boolean).join(" · ")}${!e.dia_inteiro && e.fim ? ` · até ${horaDe(e.fim)}` : ""}</div>
    </div>
  </div>`)}`;
}
