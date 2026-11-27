import { test } from "node:test";
import assert from "node:assert/strict";
import { corDoCalendario, agruparPorDia, filtrarPaleta, saudacao, idadeLegivel, semanaDe } from "../../painel/web/util.js";

test("corDoCalendario é estável por nome e cai no cinza sem nome", () => {
  assert.equal(corDoCalendario("Pessoal"), corDoCalendario("Pessoal"));
  assert.match(corDoCalendario("Trabalho"), /^#[0-9a-f]{6}$/);
  assert.equal(corDoCalendario(undefined), "#9ca3af");
  assert.equal(corDoCalendario(""), "#9ca3af");
});

test("agruparPorDia agrupa por data local", () => {
  const m = agruparPorDia([
    { titulo: "a", inicio: "2026-11-25T09:00:00-03:00" },
    { titulo: "b", inicio: "2026-11-25" },
    { titulo: "c", inicio: "2026-11-26T22:30:00-03:00" },
  ]);
  assert.deepEqual([...m.keys()], ["2026-11-25", "2026-11-26"]);
  assert.equal(m.get("2026-11-25").length, 2);
});

test("filtrarPaleta ignora acento e prioriza prefixo", () => {
  const itens = [{ rotulo: "Nova tarefa", tipo: "acao" }, { rotulo: "Decisões", tipo: "pagina" },
    { rotulo: "Minha decisao antiga", tipo: "pagina" }];
  const r = filtrarPaleta(itens, "decis");
  assert.deepEqual(r.map((i) => i.rotulo), ["Decisões", "Minha decisao antiga"]);
  assert.equal(filtrarPaleta(itens, "").length, 3);
  assert.equal(filtrarPaleta(itens, "ntf")[0].rotulo, "Nova tarefa");
  assert.ok(filtrarPaleta(Array.from({ length: 30 }, (_, i) => ({ rotulo: "x" + i })), "x").length <= 12);
});

test("saudacao por faixa", () => {
  assert.equal(saudacao(5), "Bom dia");
  assert.equal(saudacao(11), "Bom dia");
  assert.equal(saudacao(12), "Boa tarde");
  assert.equal(saudacao(17), "Boa tarde");
  assert.equal(saudacao(18), "Boa noite");
  assert.equal(saudacao(3), "Boa noite");
});

test("idadeLegivel", () => {
  assert.equal(idadeLegivel(20), "agora");
  assert.equal(idadeLegivel(300), "há 5 min");
  assert.equal(idadeLegivel(7200), "há 2 h");
});

test("semanaDe começa na segunda", () => {
  const s = semanaDe(new Date(2026, 10, 26)); // quinta
  assert.equal(s.length, 7);
  assert.equal(s[0].getDay(), 1);
  assert.equal(s[0].getDate(), 23);
  assert.equal(s[6].getDate(), 29);
  assert.equal(semanaDe(new Date(2026, 10, 29))[0].getDate(), 23); // domingo
});

import { resolverCaminho } from "../../painel/web/util.js";

test("resolverCaminho junta relativo, pasta e ignora externo", () => {
  assert.equal(resolverCaminho("areas/trabalho/README.md", "../negocios/plano.md"), "areas/negocios/plano.md");
  assert.equal(resolverCaminho("INDICE.md", "areas/"), "areas/README.md");
  assert.equal(resolverCaminho("INDICE.md", "decisoes/0001-x.md#contexto"), "decisoes/0001-x.md");
  assert.equal(resolverCaminho("a/b.md", "https://x.com/y.md"), null);
  assert.equal(resolverCaminho("a/b.md", "#ancora"), null);
  assert.equal(resolverCaminho("a/b.md", "../../../etc/x.md"), null);
  assert.equal(resolverCaminho("a/b.md", "foto.png"), null);
});

test("filtrarPaleta não casa letras soltas em termo longo", () => {
  const itens = [{ rotulo: "Capacidade: agenda com tags (família, pessoal...)" }, { rotulo: "Decisões" }];
  assert.deepEqual(filtrarPaleta(itens, "decis").map((i) => i.rotulo), ["Decisões"]);
});

test("resolverCaminho não quebra com % malformado", () => {
  assert.equal(resolverCaminho("a/b.md", "50%"), null);
  assert.equal(resolverCaminho("a/b.md", "100%.md"), null);
});
