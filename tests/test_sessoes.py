import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

import tests.apoio  # noqa: F401  (põe bin/ no sys.path)
from cerebrolib.sessoes import resumo_do_dia


def linha(tipo, quando, conteudo, lateral=False):
    return json.dumps({"type": tipo, "timestamp": quando, "isSidechain": lateral,
                       "message": {"role": tipo, "content": conteudo}})


def home_com(sessoes):
    home = Path(tempfile.mkdtemp())
    for projeto, nome, linhas in sessoes:
        pasta = home / ".claude/projects" / projeto
        pasta.mkdir(parents=True, exist_ok=True)
        (pasta / f"{nome}.jsonl").write_text("\n".join(linhas) + "\n")
    return home


class TestSessoes(unittest.TestCase):
    def setUp(self):
        self.home = home_com([
            ("-home-m-proj", "s1", [
                linha("user", "2026-11-25T13:00:00Z", "corrige o relatório X"),
                linha("assistant", "2026-11-25T13:01:00Z", [{"type": "thinking", "thinking": "..."}]),
                linha("user", "2026-11-25T13:02:00Z", [{"type": "tool_result", "content": "lixo"}]),
                linha("user", "2026-11-25T13:03:00Z", [{"type": "text", "text": "agora abre o PR"}]),
                linha("user", "2026-11-25T13:03:30Z", "subtarefa", lateral=True),
                linha("assistant", "2026-11-25T13:04:00Z", [{"type": "text", "text": "PR aberto: #12"}]),
            ]),
            ("-home-m-outro", "s2", [linha("user", "2026-11-20T13:00:00Z", "dia antigo")]),
        ])

    def test_so_sessoes_do_dia(self):
        r = resumo_do_dia(self.home, date(2026, 11, 25))
        self.assertEqual([s["projeto"] for s in r], ["-home-m-proj"])

    def test_pedidos_sem_tool_result_nem_lateral(self):
        r = resumo_do_dia(self.home, date(2026, 11, 25))[0]
        self.assertEqual(r["pedidos"], ["corrige o relatório X", "agora abre o PR"])

    def test_ultima_resposta(self):
        self.assertEqual(resumo_do_dia(self.home, date(2026, 11, 25))[0]["ultima_resposta"], "PR aberto: #12")

    def test_trunca_textos_longos(self):
        home = home_com([("-p", "s", [linha("user", "2026-11-25T13:00:00Z", "a" * 1000)])])
        pedido = resumo_do_dia(home, date(2026, 11, 25))[0]["pedidos"][0]
        self.assertLessEqual(len(pedido), 301)

    def test_limita_quantidade_de_pedidos(self):
        home = home_com([("-p", "s", [linha("user", f"2026-11-25T13:{i:02d}:00Z", f"p{i}") for i in range(20)])])
        self.assertEqual(len(resumo_do_dia(home, date(2026, 11, 25))[0]["pedidos"]), 8)

    def test_ignora_projetos_internos_configurados(self):
        from unittest import mock
        from cerebrolib import sessoes
        home = home_com([("-home-m--plugin-interno", "s", [linha("user", "2026-11-25T13:00:00Z", "x")])])
        self.assertEqual(len(resumo_do_dia(home, date(2026, 11, 25))), 1)
        with mock.patch.object(sessoes, "PROJETOS_INTERNOS", ("-plugin-interno",)):
            self.assertEqual(resumo_do_dia(home, date(2026, 11, 25)), [])

    def test_ignora_linha_invalida(self):
        home = home_com([("-p", "s", ["{quebrado", linha("user", "2026-11-25T13:00:00Z", "ok")])])
        self.assertEqual(resumo_do_dia(home, date(2026, 11, 25))[0]["pedidos"], ["ok"])


if __name__ == "__main__":
    unittest.main()
