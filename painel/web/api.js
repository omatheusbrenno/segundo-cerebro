// Acesso à API local do painel.
async function tratar(r) {
  const d = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(d.erro || `erro ${r.status}`);
  return d;
}

export function get(caminho) {
  return fetch(caminho, { headers: { Accept: "application/json" } }).then(tratar);
}

export function post(caminho, corpo = {}) {
  return fetch(caminho, {
    method: "POST",
    headers: { "Content-Type": "application/json", Accept: "application/json" },
    body: JSON.stringify(corpo),
  }).then(tratar);
}

export function ir(hash) {
  location.hash = hash;
}

// Configuração do cérebro (cerebro.json): nome da assistente, dono, áreas, calendários.
export const CONFIG = await get("/api/config").catch(() => ({ assistente: "Assistente", dono: "", areas: [], calendarios: [] }));
