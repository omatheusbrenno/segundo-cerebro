import json
import subprocess
import types
import unittest

from tests.apoio import pedir, servidor_painel
from servidor.fontes import ErroFonte, tarefas

ISSUES = [
    {"number": 48, "title": "Gmail", "url": "u48", "updatedAt": "2026-11-24T10:00:00Z",
     "labels": [{"name": "tipo:capacidade"}, {"name": "area:negocios"}]},
    {"number": 52, "title": "Bug sync", "url": "u52", "updatedAt": "2026-11-20T10:00:00Z",
     "labels": [{"name": "tipo:bug"}]},
    {"number": 50, "title": "Reuniões", "url": "u50", "updatedAt": "2026-11-25T10:00:00Z", "labels": []},
]


class Rodar:
    def __init__(self, saida="", codigo=0, erro=None):
        self.chamadas, self.saida, self.codigo, self.erro = [], saida, codigo, erro

    def __call__(self, argv, **kw):
        self.chamadas.append(argv)
        if self.erro:
            raise self.erro
        return subprocess.CompletedProcess(argv, self.codigo, self.saida, "falhou")


REPO = "dono/cerebro"
AREAS = ("trabalho", "estudos", "conteudo")


class TestTarefas(unittest.TestCase):
    def test_listar_mapeia_area_e_tipo(self):
        r = tarefas.listar(REPO, rodar=Rodar(json.dumps(ISSUES)))
        gmail = next(t for t in r if t["numero"] == 48)
        self.assertEqual((gmail["area"], gmail["tipo"]), ("negocios", "capacidade"))
        self.assertEqual(gmail["titulo"], "Gmail")

    def test_listar_usa_o_repositorio_configurado(self):
        rodar = Rodar("[]")
        tarefas.listar(REPO, rodar=rodar)
        argv = rodar.chamadas[0]
        self.assertEqual(argv[argv.index("-R") + 1], REPO)

    def test_sem_repositorio_diz_o_que_configurar(self):
        with self.assertRaises(ErroFonte) as cm:
            tarefas.listar("", rodar=Rodar("[]"))
        self.assertIn("github.repositorio", str(cm.exception))

    def test_listar_poe_bugs_primeiro(self):
        r = tarefas.listar(REPO, rodar=Rodar(json.dumps(ISSUES)))
        self.assertEqual([t["numero"] for t in r], [52, 50, 48])

    def test_criar_monta_labels(self):
        rodar = Rodar("https://github.com/dono/cerebro/issues/60\n")
        r = tarefas.criar(REPO, "Comprar pão", "estudos", "ideia", AREAS, rodar=rodar)
        argv = rodar.chamadas[0]
        self.assertEqual(r, {"url": "https://github.com/dono/cerebro/issues/60"})
        for lab in ("tipo:ideia", "area:estudos", "origem:painel"):
            self.assertIn(lab, argv)
        self.assertEqual(argv[argv.index("--title") + 1], "Comprar pão")

    def test_criar_sem_area(self):
        rodar = Rodar("u\n")
        tarefas.criar(REPO, "X", None, areas=AREAS, rodar=rodar)
        self.assertFalse(any(a.startswith("area:") for a in rodar.chamadas[0]))

    def test_criar_titulo_vazio_recusa(self):
        with self.assertRaises(ValueError):
            tarefas.criar(REPO, "   ", None, rodar=Rodar())

    def test_area_precisa_estar_no_cerebro_json(self):
        rodar = Rodar("u\n")
        tarefas.criar(REPO, "Roteiro", "conteudo", areas=AREAS, rodar=rodar)
        self.assertIn("area:conteudo", rodar.chamadas[0])
        with self.assertRaises(ValueError):
            tarefas.criar(REPO, "X", "conteudo-extra", areas=AREAS, rodar=Rodar())

    def test_lembretes_so_tarefas_no_maximo_5(self):
        itens = [{"numero": n, "tipo": "tarefa"} for n in range(1, 8)]
        itens.insert(2, {"numero": 90, "tipo": "capacidade"})
        itens.append({"numero": 91, "tipo": None})
        lem, mais = tarefas.lembretes(itens)
        self.assertEqual([t["numero"] for t in lem], [1, 2, 3, 4, 5])
        self.assertEqual(mais, 2)

    def test_criar_area_ou_tipo_invalido_recusa(self):
        with self.assertRaises(ValueError):
            tarefas.criar(REPO, "X", "festas", areas=AREAS, rodar=Rodar())
        with self.assertRaises(ValueError):
            tarefas.criar(REPO, "X", None, "urgente", AREAS, rodar=Rodar())

    def test_concluir_fecha_como_completed(self):
        rodar = Rodar()
        tarefas.concluir(REPO, 48, rodar=rodar)
        self.assertEqual(rodar.chamadas[0][:3], ["gh", "issue", "close"])
        self.assertIn("completed", rodar.chamadas[0])

    def test_gh_ausente_vira_errofonte(self):
        with self.assertRaises(ErroFonte):
            tarefas.listar(REPO, rodar=Rodar(erro=FileNotFoundError()))
        with self.assertRaises(ErroFonte) as cm:
            tarefas.listar(REPO, rodar=Rodar(codigo=1))
        self.assertTrue(str(cm.exception).startswith("GitHub indisponível"))


class TestRotasTarefas(unittest.TestCase):
    def setUp(self):
        self.criadas = []
        self.lista = [{"numero": 1, "titulo": "A"}]
        falso = types.SimpleNamespace(
            listar=lambda: list(self.lista),
            criar=lambda t, a, tipo="tarefa": self.criadas.append((t, a, tipo)) or {"url": "u"},
            concluir=lambda n: self.lista.clear())
        self.srv, self.porta, _ = servidor_painel(fontes={"tarefas": falso})
        self.origin = f"http://127.0.0.1:{self.porta}"

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()

    def test_rota_criar_responde_201(self):
        st, _, corpo = pedir(self.porta, "/api/tarefas", "POST",
                             {"titulo": "Nova", "area": "estudos", "tipo": "ideia"}, origin=self.origin)
        self.assertEqual(st, 201)
        self.assertEqual(self.criadas, [("Nova", "estudos", "ideia")])

    def test_concluir_invalida_cache(self):
        st, _, corpo = pedir(self.porta, "/api/tarefas")
        self.assertEqual(json.loads(corpo)["tarefas"], [{"numero": 1, "titulo": "A"}])
        st, _, _ = pedir(self.porta, "/api/tarefas/1/concluir", "POST", {}, origin=self.origin)
        self.assertEqual(st, 200)
        st, _, corpo = pedir(self.porta, "/api/tarefas")
        self.assertEqual(json.loads(corpo)["tarefas"], [])

    def test_hoje_mostra_so_lembretes(self):
        self.lista[:] = [{"numero": 1, "titulo": "Prova", "tipo": "tarefa"},
                         {"numero": 2, "titulo": "Gmail", "tipo": "capacidade"}]
        self.srv.fontes["agenda"] = lambda i, f: []
        st, _, corpo = pedir(self.porta, "/api/hoje")
        t = json.loads(corpo)["tarefas"]
        self.assertEqual([x["numero"] for x in t["tarefas"]], [1])
        self.assertEqual(t["mais"], 0)

    def test_criar_invalido_400(self):
        falso = self.srv.fontes["tarefas"]
        falso.criar = lambda t, a, tipo="tarefa": (_ for _ in ()).throw(ValueError("título vazio"))
        st, _, corpo = pedir(self.porta, "/api/tarefas", "POST", {"titulo": ""}, origin=self.origin)
        self.assertEqual(st, 400)
