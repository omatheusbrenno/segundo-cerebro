import { html, useEffect, useRef, useState } from "../vendor/htm-preact.mjs";
import { Markdown } from "./markdown.js";

// Lê um fluxo SSE (data: "<texto json>") e chama aoPedaco para cada parte.
async function lerFluxo(resposta, aoPedaco) {
  const leitor = resposta.body.getReader();
  const dec = new TextDecoder();
  let buffer = "";
  for (;;) {
    const { done, value } = await leitor.read();
    if (done) break;
    buffer += dec.decode(value, { stream: true });
    let fim;
    while ((fim = buffer.indexOf("\n\n")) >= 0) {
      const bloco = buffer.slice(0, fim);
      buffer = buffer.slice(fim + 2);
      if (bloco.startsWith("event: fim")) return;
      const dado = bloco.split("\n").find((l) => l.startsWith("data: "));
      if (dado) aoPedaco(JSON.parse(dado.slice(6)));
    }
  }
}

export function Perguntar({ foco }) {
  const [pergunta, setPergunta] = useState("");
  const [historico, setHistorico] = useState([]);
  const [ativa, setAtiva] = useState(null);
  const controle = useRef(null);
  const campo = useRef(null);
  useEffect(() => { if (foco && campo.current) campo.current.focus(); }, [foco]);

  async function enviar(e) {
    e && e.preventDefault();
    const p = pergunta.trim();
    if (!p || ativa) return;
    const ctl = new AbortController();
    controle.current = ctl;
    let texto = "";
    setAtiva({ pergunta: p, texto: "" });
    setPergunta("");
    try {
      const r = await fetch("/api/perguntar", {
        method: "POST", signal: ctl.signal,
        headers: { "Content-Type": "application/json" }, body: JSON.stringify({ pergunta: p }),
      });
      if (!r.ok) throw new Error((await r.json().catch(() => ({}))).erro || `erro ${r.status}`);
      await lerFluxo(r, (parte) => { texto += (texto && !texto.endsWith("\n") ? "\n\n" : "") + parte; setAtiva({ pergunta: p, texto }); });
    } catch (err) {
      if (err.name !== "AbortError") texto += `\n\n_${err.message}_`;
      else texto += "\n\n_(interrompido)_";
    } finally {
      setHistorico((h) => [{ pergunta: p, texto: texto || "_Sem resposta._" }, ...h].slice(0, 5));
      setAtiva(null);
      controle.current = null;
    }
  }
  function tecla(e) {
    if (e.key === "Enter" && !e.shiftKey) enviar(e);
  }
  const Bloco = ({ item, vivo }) => html`<div class="resposta">
    <div class="fraco" style="font-size:13px;margin-bottom:4px">Você: ${item.pergunta}</div>
    ${item.texto ? html`<${Markdown} texto=${item.texto} classe=${vivo ? "digitando" : ""} />` : html`<div class="digitando fraco">Pensando</div>`}
  </div>`;
  return html`<div>
    <form class="linha-form" onSubmit=${enviar}>
      <textarea ref=${campo} class="campo" rows="1" style="resize:vertical;min-height:42px" placeholder="Pergunte algo ao seu cérebro… (Enter envia, Shift+Enter quebra linha)"
        value=${pergunta} onInput=${(e) => setPergunta(e.target.value)} onKeyDown=${tecla} maxlength="4000" aria-label="Pergunta"></textarea>
      ${ativa ? html`<button type="button" class="botao fantasma" onClick=${() => controle.current && controle.current.abort()}>Parar</button>`
        : html`<button class="botao" disabled=${!pergunta.trim()}>Perguntar</button>`}
    </form>
    <div class="fraco" style="font-size:12px;margin-top:6px">Usa o Claude Code deste computador, com acesso de leitura ao cérebro. Só gasta quando você pergunta.</div>
    ${ativa && html`<${Bloco} item=${ativa} vivo />`}
    ${historico.map((item, i) => html`<${Bloco} key=${i} item=${item} />`)}
  </div>`;
}
