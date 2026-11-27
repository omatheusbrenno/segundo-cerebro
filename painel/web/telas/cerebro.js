import { html, useEffect, useMemo, useRef, useState } from "../vendor/htm-preact.mjs";
import { get, ir } from "../api.js";
import { semAcento } from "../util.js";
import { Markdown } from "../componentes/markdown.js";

export const CAMADAS = [
  ["contexto", "Contexto", "#a78bfa", "quem somos e como funciono"],
  ["areas", "Áreas", "#f59e0b", "o que fazemos"],
  ["memoria", "Memória", "#34d399", "o que aconteceu e o que decidimos"],
  ["acao", "Ação", "#60a5fa", "skills, rotinas e ferramentas"],
  ["outros", "Outros", "#9ca3af", ""],
];
const cor = (c) => (CAMADAS.find(([k]) => k === c) || CAMADAS[4])[2];
const raio = (n) => Math.min(3 + Math.sqrt(n.grau) * 1.5, 11);
const abrir = (id) => ir(`#/cerebro?p=${encodeURIComponent(id)}`);

function Rede({ dados, selecionado, foco }) {
  const caixa = useRef(null);
  const grafo = useRef(null);
  const vizinhos = useMemo(() => {
    const m = new Map(dados.nos.map((n) => [n.id, new Set()]));
    for (const a of dados.arestas) { m.get(a.de)?.add(a.para); m.get(a.para)?.add(a.de); }
    return m;
  }, [dados]);
  const destaque = useRef(null);
  const selRef = useRef(selecionado);
  const focoRef = useRef(foco);
  selRef.current = selecionado; // o canvas lê sempre o valor atual (o grafo é criado uma vez só)
  focoRef.current = foco;

  useEffect(() => {
    const el = caixa.current;
    const claro = document.documentElement.dataset.tema === "claro";
    const g = window.ForceGraph()(el)
      .graphData({ nodes: dados.nos.map((n) => ({ ...n })), links: dados.arestas.map((a) => ({ source: a.de, target: a.para, tipo: a.tipo })) })
      .nodeId("id")
      .nodeLabel(() => "")
      .backgroundColor("rgba(0,0,0,0)")
      .cooldownTicks(120)
      .linkColor((l) => {
        const h = destaque.current;
        const ativo = h && (l.source.id === h || l.target.id === h);
        if (ativo) return claro ? "rgba(79,95,224,.8)" : "rgba(167,139,250,.85)";
        return l.tipo === "pasta" ? (claro ? "rgba(0,0,0,.07)" : "rgba(255,255,255,.06)") : (claro ? "rgba(0,0,0,.16)" : "rgba(255,255,255,.14)");
      })
      .linkWidth((l) => (destaque.current && (l.source.id === destaque.current || l.target.id === destaque.current) ? 1.6 : 0.8))
      .linkDirectionalParticles((l) => (destaque.current && (l.source.id === destaque.current || l.target.id === destaque.current) ? 2 : 0))
      .linkDirectionalParticleWidth(2)
      .nodeCanvasObject((n, ctx, escala) => {
        const h = destaque.current;
        const apagado = h && h !== n.id && !vizinhos.get(h)?.has(n.id);
        const r = raio(n);
        ctx.globalAlpha = apagado ? 0.18 : 1;
        ctx.shadowColor = cor(n.camada);
        ctx.shadowBlur = n.id === h || n.id === focoRef.current ? 22 : 10;
        ctx.beginPath();
        ctx.arc(n.x, n.y, r, 0, 2 * Math.PI);
        ctx.fillStyle = cor(n.camada);
        ctx.fill();
        ctx.shadowBlur = 0;
        if (n.id === selRef.current) {
          ctx.lineWidth = 1.5 / escala;
          ctx.strokeStyle = claro ? "#171a22" : "#fff";
          ctx.stroke();
        }
        if (escala > 2.4 || n.id === h || n.id === selRef.current || (escala > 1.2 && n.grau >= 8) || (h && vizinhos.get(h)?.has(n.id))) {
          const fonte = Math.max(10 / escala, 2.5);
          ctx.font = `500 ${fonte}px Inter, system-ui, sans-serif`;
          ctx.textAlign = "center";
          ctx.textBaseline = "top";
          ctx.fillStyle = claro ? "rgba(23,26,34,.9)" : "rgba(231,233,239,.92)";
          ctx.fillText(n.titulo.length > 34 ? n.titulo.slice(0, 32) + "…" : n.titulo, n.x, n.y + r + 2);
        }
        ctx.globalAlpha = 1;
      })
      .nodePointerAreaPaint((n, c, ctx) => {
        ctx.fillStyle = c;
        ctx.beginPath();
        ctx.arc(n.x, n.y, raio(n) + 3, 0, 2 * Math.PI);
        ctx.fill();
      })
      .onNodeHover((n) => { destaque.current = n ? n.id : null; el.style.cursor = n ? "pointer" : ""; })
      .onNodeClick((n) => abrir(n.id))
      .onEngineStop(() => {});
    g.d3Force("charge").strength(-90);
    g.d3Force("link").distance((l) => (l.tipo === "pasta" ? 26 : 42));
    const ajustar = () => g.width(el.clientWidth).height(el.clientHeight);
    ajustar();
    const ro = new ResizeObserver(ajustar);
    ro.observe(el);
    setTimeout(() => g.zoomToFit(600, 50), 900);
    grafo.current = g;
    return () => { ro.disconnect(); g._destructor && g._destructor(); el.innerHTML = ""; };
  }, [dados]);

  useEffect(() => {
    const g = grafo.current;
    if (!g || !foco) return;
    const n = g.graphData().nodes.find((x) => x.id === foco);
    if (n && n.x != null) { g.centerAt(n.x, n.y, 700); g.zoom(3.2, 700); }
  }, [foco]);

  return html`<div class="palco"><div ref=${caixa} style="position:absolute;inset:0"></div>
    <div class="legenda">${CAMADAS.slice(0, 4).map(([k, n, c]) => html`<span><i class="ponto" style=${{ background: c, width: "8px", height: "8px", borderRadius: "50%", display: "inline-block" }}></i>${n}</span>`)}</div>
  </div>`;
}

function Camadas({ dados, selecionado }) {
  return html`<div class="palco"><div class="faixas">
    ${CAMADAS.map(([k, nome, c, desc]) => {
      const nos = dados.nos.filter((n) => n.camada === k);
      if (!nos.length) return null;
      const grupos = new Map();
      for (const n of nos) {
        const g = n.id.includes("/") ? n.id.split("/")[0] + "/" : "raiz";
        if (!grupos.has(g)) grupos.set(g, []);
        grupos.get(g).push(n);
      }
      return html`<section class="faixa" style=${{ borderLeft: `3px solid ${c}` }}>
        <h3><span style=${{ color: c }}>●</span>${nome} <span class="fraco" style="font-weight:400">${desc} · ${nos.length}</span></h3>
        ${[...grupos.entries()].map(([g, lista]) => html`<div style="margin-bottom:8px">
          <div class="fraco" style="font-size:12px;margin-bottom:4px">${g}</div>
          <div class="nos">${lista.sort((a, b) => b.grau - a.grau).map((n) => html`<button class="no-cartao ${n.id === selecionado ? "sel" : ""}" title=${n.id} onClick=${() => abrir(n.id)}>${n.titulo}</button>`)}</div>
        </div>`)}
      </section>`;
    })}
  </div></div>`;
}

export function Cerebro({ q }) {
  const [dados, setDados] = useState(null);
  const [modo, setModo] = useState(() => { try { return localStorage.getItem("cerebro-modo") || "rede"; } catch { return "rede"; } });
  const [busca, setBusca] = useState("");
  const [foco, setFoco] = useState(null);
  const [pag, setPag] = useState(null);
  const p = q.get("p");
  useEffect(() => { get("/api/cerebro").then(setDados).catch((e) => setDados({ erro: e.message })); }, []);
  useEffect(() => { try { localStorage.setItem("cerebro-modo", modo); } catch { /* ok */ } }, [modo]);
  useEffect(() => { if (p) setFoco(p); }, [p]); // abrir pela paleta ou por link também centraliza
  useEffect(() => {
    if (!p) return setPag(null);
    setPag({ carregando: true });
    get(`/api/pagina?caminho=${encodeURIComponent(p)}`).then(setPag).catch((e) => setPag({ erro: e.message }));
  }, [p]);
  const achados = dados && dados.nos && busca.trim().length >= 2
    ? dados.nos.filter((n) => semAcento(n.titulo + " " + n.id).includes(semAcento(busca))).slice(0, 8) : [];
  function procurar(e) {
    if (e.key === "Enter" && achados[0]) { setFoco(achados[0].id); abrir(achados[0].id); setBusca(""); }
  }
  const titulo = pag && pag.markdown ? (pag.markdown.match(/^# (.+)$/m) || [, p])[1] : p;
  return html`<div>
    <header class="cabecalho">
      <div><h1>Cérebro</h1><div class="sub">${dados && dados.nos ? `${dados.nos.length} páginas · ${dados.arestas.length} ligações` : "Mapa do repositório"}</div></div>
      <div class="linha-form" style="position:relative">
        <input class="campo" style="width:240px" placeholder="Achar página…" value=${busca} onInput=${(e) => setBusca(e.target.value)} onKeyDown=${procurar} aria-label="Achar página" />
        ${achados.length > 0 && html`<div class="paleta" style="position:absolute;top:44px;left:0;width:320px;z-index:5"><ul>
          ${achados.map((n) => html`<li onClick=${() => { setFoco(n.id); abrir(n.id); setBusca(""); }}><div style="min-width:0"><div>${n.titulo}</div><div class="det">${n.id}</div></div></li>`)}
        </ul></div>`}
        <div class="chips">
          <button class="chip ${modo === "rede" ? "ativo" : ""}" onClick=${() => setModo("rede")}>Rede</button>
          <button class="chip ${modo === "camadas" ? "ativo" : ""}" onClick=${() => setModo("camadas")}>Camadas</button>
        </div>
      </div>
    </header>
    ${!dados ? html`<div class="esqueleto"></div>` : dados.erro ? html`<div class="aviso">${dados.erro}</div>` : html`<div class="cerebro ${p ? "" : "sem-pagina"}">
      ${modo === "rede" ? html`<${Rede} dados=${dados} selecionado=${p} foco=${foco} />` : html`<${Camadas} dados=${dados} selecionado=${p} />`}
      ${p && html`<aside class="cartao lado">
        <div class="cartao-topo"><h2 style="text-transform:none;letter-spacing:0;color:var(--texto);font-size:15px">${titulo}</h2>
          <button class="botao fantasma" style="padding:4px 10px" onClick=${() => ir("#/cerebro")} aria-label="Fechar página">✕</button></div>
        <div class="fraco" style="font-size:12px;margin:-6px 0 10px">${p}</div>
        ${pag && pag.erro ? html`<div class="aviso">${pag.erro}</div>` : pag && pag.markdown != null ? html`<${Markdown} texto=${pag.markdown} base=${p} />` : html`<div class="esqueleto"></div>`}
      </aside>`}
    </div>`}
  </div>`;
}
