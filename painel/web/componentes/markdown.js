// Markdown sem HTML bruto: tags viram texto, links internos navegam no painel.
import { html, useMemo } from "../vendor/htm-preact.mjs";
import { Marked } from "../vendor/marked.esm.js";
import { resolverCaminho } from "../util.js";

const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);

function criar(base) {
  return new Marked({
    gfm: true,
    renderer: {
      html({ text }) {
        return esc(text);
      },
      image({ text }) {
        return esc(text || "");
      },
      link({ href, tokens }) {
        const texto = this.parser.parseInline(tokens);
        const interno = resolverCaminho(base, href);
        if (interno) return `<a href="#/cerebro?p=${encodeURIComponent(interno)}">${texto}</a>`;
        if (/^https?:\/\//i.test(href || "")) return `<a href="${esc(href)}" target="_blank" rel="noopener noreferrer">${texto}</a>`;
        return texto;
      },
    },
  });
}

export function Markdown({ texto, base = "", classe = "" }) {
  const conteudo = useMemo(() => {
    try {
      return criar(base).parse(texto || "");
    } catch {
      return `<pre>${esc(texto)}</pre>`; // nunca derruba a tela por causa de um texto estranho
    }
  }, [texto, base]);
  return html`<div class="md ${classe}" dangerouslySetInnerHTML=${{ __html: conteudo }}></div>`;
}
