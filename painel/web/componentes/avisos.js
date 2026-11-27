import { html, useEffect, useState } from "../vendor/htm-preact.mjs";

const ouvintes = new Set();
let seq = 0;

export function avisar(texto, tipo = "ok") {
  const aviso = { id: ++seq, texto, tipo };
  ouvintes.forEach((f) => f(aviso));
}

export function Avisos() {
  const [lista, setLista] = useState([]);
  useEffect(() => {
    const f = (a) => {
      setLista((l) => [...l, a]);
      setTimeout(() => setLista((l) => l.filter((x) => x.id !== a.id)), 4000);
    };
    ouvintes.add(f);
    return () => ouvintes.delete(f);
  }, []);
  return html`<div class="toasts" role="status" aria-live="polite">
    ${lista.map((a) => html`<div class="toast ${a.tipo}" key=${a.id}>${a.texto}</div>`)}
  </div>`;
}
