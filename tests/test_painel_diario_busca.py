import datetime
import json
import types
import unittest

from tests.apoio import pedir, repo_falso, servidor_painel
from servidor.fontes import ErroFonte, busca, diario

DIA = datetime.date(2026, 11, 25)
TEXTO = "# 25/11\n\n## Briefing\n- Agenda: nada\n- Top 3: x\n\n## Pendências\n- y\n"


class TestDiario(unittest.TestCase):
    def test_do_dia_extrai_briefing(self):
        raiz = repo_falso({"memoria/diario/2026/2026-11-25.md": TEXTO})
        d = diario.do_dia(raiz, DIA)
        self.assertEqual(d["data"], "2026-11-25")
        self.assertEqual(d["briefing"], "- Agenda: nada\n- Top 3: x")
        self.assertEqual(d["markdown"], TEXTO)

    def test_do_dia_sem_arquivo(self):
        d = diario.do_dia(repo_falso({}), DIA)
        self.assertEqual(d, {"data": "2026-11-25", "markdown": None, "briefing": None})

    def test_datas_decrescente(self):
        raiz = repo_falso({"memoria/diario/2026/2026-11-24.md": "a", "memoria/diario/2026/2026-11-25.md": "b",
                           "memoria/diario/2025/2025-12-31.md": "c", "memoria/diario/README.md": "x"})
        self.assertEqual(diario.datas(raiz), ["2026-11-25", "2026-11-24", "2025-12-31"])


class TestBusca(unittest.TestCase):
    def setUp(self):
        self.raiz = repo_falso({
            "decisoes/0001-x.md": "# Um segundo cérebro\nUma decisão importante.\n",
            "areas/trabalho/README.md": "# Trabalho\nNada de decisao aqui? Decisão sim.\n",
            "painel/web/vendor/lib.md": "decisão escondida\n",
            ".git/x.md": "decisão\n",
            "notas.txt": "decisão\n",
        })

    def test_busca_ignora_acento_e_caixa(self):
        r = busca.buscar(self.raiz, "decisao")
        self.assertEqual({x["caminho"] for x in r}, {"decisoes/0001-x.md", "areas/trabalho/README.md"})

    def test_busca_titulo_pesa_mais(self):
        r = busca.buscar(self.raiz, "trabalho")
        self.assertEqual(r[0]["caminho"], "areas/trabalho/README.md")
        self.assertGreaterEqual(r[0]["pontos"], 10)
        self.assertEqual(r[0]["titulo"], "Trabalho")

    def test_busca_termo_curto_vazio(self):
        self.assertEqual(busca.buscar(self.raiz, "d"), [])
        self.assertEqual(busca.buscar(self.raiz, "  "), [])

    def test_busca_ignora_vendor(self):
        r = busca.buscar(self.raiz, "escondida")
        self.assertEqual(r, [])

    def test_busca_trecho_e_linha(self):
        r = busca.buscar(self.raiz, "importante")
        self.assertEqual((r[0]["linha"], r[0]["trecho"]), (2, "Uma decisão importante."))


class TestHoje(unittest.TestCase):
    def test_hoje_com_agenda_quebrada_mantem_resto(self):
        def quebra(i, f):
            raise ErroFonte("Agenda indisponível: x")
        tar = types.SimpleNamespace(listar=lambda: [{"numero": 1, "tipo": "tarefa"}])
        raiz = repo_falso({f"memoria/diario/{datetime.date.today():%Y}/{datetime.date.today()}.md": TEXTO})
        srv, porta, _ = servidor_painel(raiz=raiz, fontes={"agenda": quebra, "tarefas": tar})
        try:
            st, _, corpo = pedir(porta, "/api/hoje")
            d = json.loads(corpo)
            self.assertEqual(st, 200)
            self.assertIn("erro", d["agenda"])
            self.assertEqual(d["tarefas"]["tarefas"], [{"numero": 1, "tipo": "tarefa"}])
            self.assertEqual(d["diario"]["briefing"], "- Agenda: nada\n- Top 3: x")
            st, _, corpo = pedir(porta, "/api/busca?q=briefing")
            self.assertEqual(json.loads(corpo)["resultados"][0]["linha"], 3)
            st, _, corpo = pedir(porta, "/api/diario/datas")
            self.assertEqual(len(json.loads(corpo)["datas"]), 1)
        finally:
            srv.shutdown()
            srv.server_close()
