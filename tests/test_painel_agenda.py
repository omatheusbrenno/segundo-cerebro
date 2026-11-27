import datetime
import json
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

from tests.apoio import RAIZ, pedir, servidor_painel
from servidor import cache as cache_mod
from servidor import mcp_cliente
from servidor.fontes import ErroFonte, agenda

FALSO = [sys.executable, "-I", str(RAIZ / "tests" / "mcp_falso.py")]


def chamar_falso(ferramenta, argumentos):
    return mcp_cliente.chamar_ferramenta(FALSO, ferramenta, argumentos)


class TestCache(unittest.TestCase):
    def test_cache_fresco_nao_chama_produtor(self):
        c = cache_mod.Cache(None)
        chamadas = []
        c.obter("k", 60, lambda: chamadas.append(1) or 1)
        valor, idade = c.obter("k", 60, lambda: chamadas.append(1) or 2)
        self.assertEqual((valor, len(chamadas)), (1, 1))
        self.assertLess(idade, 1)

    def test_cache_vencido_devolve_velho_e_atualiza(self):
        c = cache_mod.Cache(Path(tempfile.mkdtemp()))
        c.obter("k", 0.01, lambda: "velho")
        time.sleep(0.05)
        valor, _ = c.obter("k", 0.01, lambda: "novo")
        self.assertEqual(valor, "velho")
        time.sleep(0.2)
        self.assertEqual(c.obter("k", 60, lambda: "x")[0], "novo")

    def test_cache_produtor_falha_mantem_velho(self):
        c = cache_mod.Cache(None)
        c.obter("k", 0.01, lambda: "velho")
        time.sleep(0.05)

        def falha():
            raise RuntimeError("sem rede")
        self.assertEqual(c.obter("k", 0.01, falha)[0], "velho")
        time.sleep(0.1)
        self.assertEqual(c.obter("k", 0.01, falha)[0], "velho")

    def test_cache_persiste_em_disco(self):
        pasta = Path(tempfile.mkdtemp())
        cache_mod.Cache(pasta).obter("k", 60, lambda: {"a": 1})
        self.assertEqual(cache_mod.Cache(pasta).obter("k", 60, lambda: None)[0], {"a": 1})


class TestMcp(unittest.TestCase):
    def test_mcp_chama_ferramenta_no_servidor_falso(self):
        r = chamar_falso("list_calendars", {})
        self.assertEqual(r["calendars"][0]["name"], "Pessoal")

    def test_mcp_falha_vira_erromcp(self):
        with self.assertRaises(mcp_cliente.ErroMCP):
            mcp_cliente.chamar_ferramenta(FALSO, "x", {}, env={**os.environ, "MCP_FALSO_FALHA": "1"})
        with self.assertRaises(mcp_cliente.ErroMCP):
            chamar_falso("quebra", {})


class TestAgenda(unittest.TestCase):
    def test_eventos_normaliza_e_ordena(self):
        ev = agenda.eventos(datetime.date(2026, 11, 25), datetime.date(2026, 11, 26), chamar=chamar_falso)
        self.assertEqual([e["titulo"] for e in ev], ["Daily", "Culto"])
        self.assertEqual(ev[0]["calendario"], "Trabalho · Empresa")
        self.assertEqual(ev[0]["local"], "Teams")
        self.assertFalse(ev[0]["dia_inteiro"])

    def test_eventos_dia_inteiro(self):
        def chamar(f, a):
            return {"events": [{"title": "Aniversário", "start": "2026-11-25", "allDay": True,
                                "calendarName": "Família"}]}
        ev = agenda.eventos(datetime.date(2026, 11, 25), datetime.date(2026, 11, 26), chamar=chamar)
        self.assertTrue(ev[0]["dia_inteiro"])
        self.assertEqual(ev[0]["calendario"], "Família")

    def test_calendarios(self):
        self.assertEqual(agenda.calendarios(chamar=chamar_falso), ["Pessoal", "Família"])

    def test_erro_mcp_vira_errofonte(self):
        def chamar(f, a):
            raise mcp_cliente.ErroMCP("autenticação falhou")
        with self.assertRaises(ErroFonte) as cm:
            agenda.eventos(datetime.date(2026, 11, 25), datetime.date(2026, 11, 26), chamar=chamar)
        self.assertTrue(str(cm.exception).startswith("Agenda indisponível"))

    def test_agenda_sem_servidor_configurado(self):
        with self.assertRaises(ErroFonte) as cm:
            agenda.config_mcp("", Path(tempfile.mkdtemp()))
        self.assertIn("agenda.servidor_mcp", str(cm.exception))

    def test_servidor_ausente_no_claude_json(self):
        with self.assertRaises(ErroFonte):
            agenda.config_mcp("calendario", Path(tempfile.mkdtemp()))

    def test_config_lida_do_claude_json(self):
        home = Path(tempfile.mkdtemp())
        (home / ".claude.json").write_text(json.dumps({"mcpServers": {"calendario": {
            "command": "/x/agenda-mcp", "args": [], "env": {"AGENDA_SO_LEITURA": "true"}}}}))
        cmd, env = agenda.config_mcp("calendario", home)
        self.assertEqual(cmd, ["/x/agenda-mcp"])
        self.assertEqual(env["AGENDA_SO_LEITURA"], "true")


class TestRotaAgenda(unittest.TestCase):
    def test_agenda_sem_servidor_responde_erro_amigavel(self):
        def quebra(inicio, fim):
            raise ErroFonte("Agenda indisponível: servidor não configurado")
        srv, porta, _ = servidor_painel(fontes={"agenda": quebra})
        try:
            st, _, corpo = pedir(porta, "/api/agenda")
            self.assertEqual(st, 200)
            self.assertTrue(json.loads(corpo)["erro"].startswith("Agenda indisponível"))
        finally:
            srv.shutdown()
            srv.server_close()

    def test_agenda_com_fonte_devolve_eventos(self):
        visto = {}

        def fonte(inicio, fim):
            visto["intervalo"] = (inicio, fim)
            return [{"titulo": "X"}]
        srv, porta, _ = servidor_painel(fontes={"agenda": fonte})
        try:
            st, _, corpo = pedir(porta, "/api/agenda?inicio=2026-11-24&fim=2026-11-30")
            dados = json.loads(corpo)
            self.assertEqual(dados["eventos"], [{"titulo": "X"}])
            self.assertEqual(visto["intervalo"], (datetime.date(2026, 11, 24), datetime.date(2026, 11, 30)))
            st, _, _ = pedir(porta, "/api/agenda?inicio=ontem")
            self.assertEqual(st, 400)
        finally:
            srv.shutdown()
            srv.server_close()


class TestCredenciais(unittest.TestCase):
    def test_arquivo_de_senha_ausente_diz_o_que_falta(self):
        home = Path(tempfile.mkdtemp())
        (home / ".claude.json").write_text(json.dumps({"mcpServers": {"calendario": {
            "command": "/x/agenda-mcp", "env": {"SENHA": f"file://{home}/nao-existe"}}}}))
        with self.assertRaises(ErroFonte) as cm:
            agenda.config_mcp("calendario", home)
        self.assertIn("arquivo de credencial", str(cm.exception))
