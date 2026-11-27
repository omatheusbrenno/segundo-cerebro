import { html, useState } from "../vendor/htm-preact.mjs";
import { CONFIG, post } from "../api.js";
import { avisar } from "./avisos.js";

export const AREAS = (CONFIG.areas || []).map((a) => [a.id, a.nome]);
export const TIPOS = [
  ["tarefa", "Tarefa"],
  ["ideia", "Ideia"],
  ["decisao", "Decisão"],
  ["capacidade", "Capacidade"],
  ["bug", "Bug do cérebro"],
];
export const nomeArea = (a) => (AREAS.find(([k]) => k === a) || [, a])[1];

export function ListaTarefas({ tarefas, max, aoMudar }) {
  const [feitas, setFeitas] = useState(new Set());
  const itens = (tarefas || []).filter((t) => !feitas.has(t.numero)).slice(0, max || 999);
  async function concluir(t) {
    setFeitas((s) => new Set([...s, t.numero]));
    try {
      await post(`/api/tarefas/${t.numero}/concluir`);
      avisar(`Concluída: #${t.numero} ${t.titulo}`);
      aoMudar && aoMudar();
    } catch (e) {
      setFeitas((s) => new Set([...s].filter((n) => n !== t.numero)));
      avisar(e.message, "erro");
    }
  }
  if (!itens.length) return html`<div class="vazio">Nada pendente. ✨</div>`;
  return html`${itens.map((t) => html`<div class="tarefa" key=${t.numero}>
    <button class="check" title="Concluir" aria-label=${`Concluir ${t.titulo}`} onClick=${() => concluir(t)}></button>
    <div class="titulo"><a href=${t.url} target="_blank" rel="noopener noreferrer">${t.titulo}</a></div>
    ${t.area && html`<span class="etiqueta">${nomeArea(t.area)}</span>`}
    ${t.tipo && t.tipo !== "tarefa" && html`<span class="etiqueta ${t.tipo}">${t.tipo}</span>`}
    <span class="num">#${t.numero}</span>
  </div>`)}`;
}

export function NovaTarefa({ tipoPadrao = "tarefa", comTipo = false, aoCriar, autoFocus, rotulo = "Adicionar" }) {
  const [titulo, setTitulo] = useState("");
  const [area, setArea] = useState("");
  const [tipo, setTipo] = useState(tipoPadrao);
  const [enviando, setEnviando] = useState(false);
  async function enviar(e) {
    e.preventDefault();
    if (!titulo.trim() || enviando) return;
    setEnviando(true);
    try {
      const r = await post("/api/tarefas", { titulo, area: area || null, tipo });
      avisar(html`Criada. <a href=${r.url} target="_blank" rel="noopener noreferrer">abrir</a>`);
      setTitulo("");
      aoCriar && aoCriar();
    } catch (err) {
      avisar(err.message, "erro");
    } finally {
      setEnviando(false);
    }
  }
  return html`<form class="linha-form" onSubmit=${enviar}>
    <input class="campo" placeholder="O que está na cabeça?" value=${titulo} autoFocus=${autoFocus}
      onInput=${(e) => setTitulo(e.target.value)} maxlength="256" aria-label="Título" />
    ${AREAS.length > 0 && html`<select class="campo" value=${area} onChange=${(e) => setArea(e.target.value)} aria-label="Área">
      <option value="">Sem área</option>
      ${AREAS.map(([k, n]) => html`<option value=${k}>${n}</option>`)}
    </select>`}
    ${comTipo && html`<select class="campo" value=${tipo} onChange=${(e) => setTipo(e.target.value)} aria-label="Tipo">
      ${TIPOS.map(([k, n]) => html`<option value=${k}>${n}</option>`)}
    </select>`}
    <button class="botao" disabled=${!titulo.trim() || enviando}>${enviando ? "…" : rotulo}</button>
  </form>`;
}
