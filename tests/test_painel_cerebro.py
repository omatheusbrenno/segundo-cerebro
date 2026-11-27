import json
import unittest

from tests.apoio import pedir, repo_falso, servidor_painel
from servidor.fontes import cerebro

REPO = {
    "AGENTS.md": "# Cérebro\nVer [índice](INDICE.md) e [áreas](areas/).\n",
    "INDICE.md": "# Índice\n- [Trabalho](areas/trabalho/README.md#pessoas)\n- [site](https://x.com/a.md)\n- [topo](#topo)\n- [[licoes]]\n- [eu](eu/)\n",
    "areas/README.md": "# Áreas\n[Trabalho](trabalho/README.md)\n",
    "areas/trabalho/README.md": "# Trabalho\nVolta ao [índice](../../INDICE.md). Laço: [aqui](README.md)\n",
    "memoria/licoes.md": "# Lições\n",
    "skills/README.md": "# Skills\n[x](x/SKILL.md)\n",
    "skills/x/SKILL.md": "---\nname: x\n---\n# Skill X\n",
    "skills/x/referencias/longa.md": "# Não entra\n",
    "docs/superpowers/plans/p.md": "# Plano\n",
    "segredo.txt": "não é md",
}


class TestCerebro(unittest.TestCase):
    def setUp(self):
        self.raiz = repo_falso(REPO)
        self.g = cerebro.grafo(self.raiz)
        self.ids = {n["id"] for n in self.g["nos"]}
        self.arestas = {(a["de"], a["para"]) for a in self.g["arestas"]}

    def test_camadas_por_pasta(self):
        self.assertEqual(cerebro.camada("AGENTS.md"), "contexto")
        self.assertEqual(cerebro.camada("eu/preferencias.md"), "contexto")
        self.assertEqual(cerebro.camada("memoria/licoes.md"), "memoria")
        self.assertEqual(cerebro.camada("LOG.md"), "memoria")
        self.assertEqual(cerebro.camada("skills/x/SKILL.md"), "acao")
        self.assertEqual(cerebro.camada("areas/trabalho/README.md"), "areas")
        self.assertEqual(cerebro.camada("glossario.md"), "contexto")
        self.assertEqual(cerebro.camada("docs/x.md"), "outros")

    def test_grafo_resolve_link_relativo_e_pasta(self):
        self.assertIn(("AGENTS.md", "INDICE.md"), self.arestas)
        self.assertIn(("AGENTS.md", "areas/README.md"), self.arestas)
        self.assertIn(("INDICE.md", "areas/trabalho/README.md"), self.arestas)
        self.assertIn(("areas/trabalho/README.md", "INDICE.md"), self.arestas)

    def test_grafo_resolve_wikilink(self):
        self.assertIn(("INDICE.md", "memoria/licoes.md"), self.arestas)

    def test_grafo_ignora_externos_ancoras_e_lacos(self):
        self.assertFalse(any(p.startswith("http") or p.startswith("#") for _, p in self.arestas))
        self.assertNotIn(("areas/trabalho/README.md", "areas/trabalho/README.md"), self.arestas)
        self.assertFalse(any(d == p for d, p in self.arestas))
        self.assertNotIn(("INDICE.md", "eu/README.md"), self.arestas)  # alvo inexistente

    def test_grafo_skills_so_skill_md(self):
        self.assertIn("skills/x/SKILL.md", self.ids)
        self.assertNotIn("skills/x/referencias/longa.md", self.ids)
        self.assertNotIn("docs/superpowers/plans/p.md", self.ids)

    def test_titulo_e_grau(self):
        no = next(n for n in self.g["nos"] if n["id"] == "skills/x/SKILL.md")
        self.assertEqual(no["titulo"], "Skill X")
        indice = next(n for n in self.g["nos"] if n["id"] == "INDICE.md")
        self.assertGreaterEqual(indice["grau"], 3)

    def test_pagina_le_md(self):
        self.assertEqual(cerebro.pagina(self.raiz, "memoria/licoes.md")["markdown"], "# Lições\n")

    def test_pagina_recusa_fora_da_raiz(self):
        with self.assertRaises(ValueError):
            cerebro.pagina(self.raiz, "../../etc/passwd")
        with self.assertRaises(ValueError):
            cerebro.pagina(self.raiz, "/etc/hosts.md")

    def test_pagina_recusa_nao_md(self):
        with self.assertRaises(ValueError):
            cerebro.pagina(self.raiz, "segredo.txt")
        with self.assertRaises(ValueError):
            cerebro.pagina(self.raiz, "nao/existe.md")

    def test_rotas(self):
        srv, porta, _ = servidor_painel(raiz=self.raiz)
        try:
            st, _, corpo = pedir(porta, "/api/pagina?caminho=../../.ssh/id_rsa")
            self.assertEqual(st, 400)
            st, _, corpo = pedir(porta, "/api/pagina?caminho=INDICE.md")
            self.assertEqual(json.loads(corpo)["caminho"], "INDICE.md")
            st, _, corpo = pedir(porta, "/api/cerebro")
            self.assertIn("INDICE.md", {n["id"] for n in json.loads(corpo)["nos"]})
        finally:
            srv.shutdown()
            srv.server_close()


class TestArestasDePasta(unittest.TestCase):
    def test_pagina_liga_ao_readme_da_pasta_acima(self):
        extra = {"areas/trabalho/pessoas.md": "# Pessoas\n", "skills/y/SKILL.md": "# Y\n",
                 "memoria/diario/2026/2026-11-25.md": "# Dia\n"}
        g = cerebro.grafo(repo_falso({**REPO, **extra}))
        pasta = {(a["de"], a["para"]) for a in g["arestas"] if a.get("tipo") == "pasta"}
        self.assertIn(("areas/trabalho/pessoas.md", "areas/trabalho/README.md"), pasta)
        self.assertIn(("skills/y/SKILL.md", "skills/README.md"), pasta)
        self.assertIn(("memoria/diario/2026/2026-11-25.md", "INDICE.md"), pasta)  # sem README: sobe ao índice
        todas = {(a["de"], a["para"]) for a in g["arestas"]}
        self.assertNotIn(("areas/trabalho/README.md", "areas/README.md"), pasta)  # já ligados por link
        self.assertIn(("areas/README.md", "areas/trabalho/README.md"), todas)
        self.assertTrue(all(a.get("tipo") in ("link", "pasta") for a in g["arestas"]))
