import { html, useEffect, useRef, useState } from "../vendor/htm-preact.mjs";
import { CONFIG, get, ir } from "../api.js";
import { filtrarPaleta } from "../util.js";

const FIXOS = [
  { rotulo: "Ir para Hoje", tipo: "tela", acao: () => ir("#/hoje") },
  { rotulo: "Ir para Tarefas", tipo: "tela", acao: () => ir("#/tarefas") },
  { rotulo: "Ir para Agenda", tipo: "tela", acao: () => ir("#/agenda") },
  { rotulo: "Ir para Cérebro", tipo: "tela", acao: () => ir("#/cerebro") },
  { rotulo: "Ir para Diário", tipo: "tela", acao: () => ir("#/diario") },
  { rotulo: "Nova tarefa", tipo: "ação", acao: () => ir("#/tarefas?nova=1") },
  { rotulo: `Perguntar à ${CONFIG.assistente}`, tipo: "ação", acao: () => ir("#/hoje?perguntar=1") },
];

let tarefasMemo = [];
export function lembrarTarefas(lista) {
  tarefasMemo = lista || [];
}

export function Paleta({ fechar }) {
  const [termo, setTermo] = useState("");
  const [paginas, setPaginas] = useState([]);
  const [sel, setSel] = useState(0);
  const entrada = useRef(null);

  useEffect(() => entrada.current && entrada.current.focus(), []);
  useEffect(() => {
    if (termo.trim().length < 2) return setPaginas([]);
    const t = setTimeout(() => {
      get(`/api/busca?q=${encodeURIComponent(termo)}`)
        .then((d) => setPaginas(d.resultados.map((r) => ({
          rotulo: r.titulo, det: `${r.caminho} · ${r.trecho}`, tipo: "página",
          acao: () => ir(`#/cerebro?p=${encodeURIComponent(r.caminho)}`),
        }))))
        .catch(() => setPaginas([]));
    }, 140);
    return () => clearTimeout(t);
  }, [termo]);

  const tarefas = tarefasMemo.map((t) => ({
    rotulo: t.titulo, det: `#${t.numero}`, tipo: "tarefa", acao: () => window.open(t.url, "_blank", "noopener"),
  }));
  const itens = [...filtrarPaleta([...FIXOS, ...tarefas], termo, 8), ...paginas].slice(0, 14);
  const atual = Math.min(sel, Math.max(0, itens.length - 1));

  function executar(item) {
    if (!item) return;
    fechar();
    item.acao();
  }
  function tecla(e) {
    if (e.key === "ArrowDown") { e.preventDefault(); setSel((atual + 1) % Math.max(1, itens.length)); }
    else if (e.key === "ArrowUp") { e.preventDefault(); setSel((atual - 1 + itens.length) % Math.max(1, itens.length)); }
    else if (e.key === "Enter") { e.preventDefault(); executar(itens[atual]); }
    else if (e.key === "Escape") fechar();
  }
  return html`<div class="veu" onMouseDown=${(e) => e.target === e.currentTarget && fechar()}>
    <div class="paleta" role="dialog" aria-label="Paleta de comandos">
      <input ref=${entrada} value=${termo} placeholder="Buscar no cérebro, tarefas, ações…"
        onInput=${(e) => { setTermo(e.target.value); setSel(0); }} onKeyDown=${tecla} aria-label="Buscar" />
      <ul>
        ${itens.map((it, i) => html`<li class=${i === atual ? "sel" : ""} onMouseEnter=${() => setSel(i)} onClick=${() => executar(it)}>
          <div style="min-width:0"><div>${it.rotulo}</div>${it.det && html`<div class="det">${it.det}</div>`}</div>
          <span class="tipo">${it.tipo}</span>
        </li>`)}
        ${!itens.length && html`<li class="fraco">Nada encontrado.</li>`}
      </ul>
    </div>
  </div>`;
}
