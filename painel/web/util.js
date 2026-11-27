// Funções puras do painel (testadas com node --test).

// Cores estáveis por nome de calendário (o mesmo nome sempre ganha a mesma cor).
const PALETA = ["#60a5fa", "#f472b6", "#f59e0b", "#34d399", "#a78bfa", "#f87171", "#22d3ee"];
export const CINZA = "#9ca3af";

export function corDoCalendario(nome) {
  if (!nome) return CINZA;
  let h = 0;
  for (const c of String(nome)) h = (h * 31 + c.codePointAt(0)) >>> 0;
  return PALETA[h % PALETA.length];
}

export function semAcento(texto) {
  return String(texto ?? "").normalize("NFKD").replace(/[̀-ͯ]/g, "").toLowerCase();
}

export function diaDoEvento(ev) {
  return String(ev.inicio || "").slice(0, 10);
}

export function agruparPorDia(eventos) {
  const m = new Map();
  for (const ev of eventos || []) {
    const d = diaDoEvento(ev);
    if (!m.has(d)) m.set(d, []);
    m.get(d).push(ev);
  }
  return new Map([...m.entries()].sort(([a], [b]) => (a < b ? -1 : 1)));
}

function subsequencia(alvo, termo) {
  let i = 0;
  for (const c of alvo) if (c === termo[i]) i++;
  return i === termo.length;
}

export function filtrarPaleta(itens, termo, max = 12) {
  const t = semAcento(termo).trim();
  if (!t) return itens.slice(0, max);
  const pontuados = [];
  for (const it of itens) {
    const r = semAcento(it.rotulo);
    const p = r.startsWith(t) ? 3 : r.includes(t) ? 2 : t.length <= 4 && subsequencia(r, t) ? 1 : 0;
    if (p) pontuados.push([p, it]);
  }
  return pontuados.sort((a, b) => b[0] - a[0]).slice(0, max).map(([, it]) => it);
}

export function saudacao(hora) {
  if (hora >= 5 && hora <= 11) return "Bom dia";
  if (hora >= 12 && hora <= 17) return "Boa tarde";
  return "Boa noite";
}

export function idadeLegivel(segundos) {
  const s = Number(segundos) || 0;
  if (s < 60) return "agora";
  if (s < 3600) return `há ${Math.round(s / 60)} min`;
  return `há ${Math.round(s / 3600)} h`;
}

export function semanaDe(data) {
  const d = new Date(data.getFullYear(), data.getMonth(), data.getDate());
  const desloc = (d.getDay() + 6) % 7; // segunda = 0
  d.setDate(d.getDate() - desloc);
  return Array.from({ length: 7 }, (_, i) => new Date(d.getFullYear(), d.getMonth(), d.getDate() + i));
}

export function isoLocal(data) {
  const p = (n) => String(n).padStart(2, "0");
  return `${data.getFullYear()}-${p(data.getMonth() + 1)}-${p(data.getDate())}`;
}

export function horaDe(iso) {
  const m = /T(\d{2}):(\d{2})/.exec(iso || "");
  return m ? `${m[1]}:${m[2]}` : "";
}

// Resolve um link relativo de uma página Markdown para um caminho do repo (ou null).
export function resolverCaminho(base, href) {
  if (!href || /^[a-z][a-z0-9+.-]*:/i.test(href) || href.startsWith("#") || href.startsWith("/")) return null;
  let alvo;
  try {
    alvo = decodeURIComponent(href.split("#")[0].split("?")[0]);
  } catch {
    return null; // % malformado: trata como link comum
  }
  if (alvo.endsWith("/")) alvo += "README.md";
  if (!alvo.endsWith(".md")) return null;
  const partes = (base || "").split("/").slice(0, -1);
  for (const p of alvo.split("/")) {
    if (p === "" || p === ".") continue;
    if (p === "..") {
      if (!partes.length) return null;
      partes.pop();
    } else partes.push(p);
  }
  return partes.join("/");
}
