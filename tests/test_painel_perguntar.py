import json
import unittest
from pathlib import Path

from tests.apoio import pedir, servidor_painel
from servidor.fontes import perguntar

LINHAS = [
    {"type": "system", "subtype": "init"},
    {"type": "assistant", "message": {"content": [{"type": "text", "text": "Suas áreas são "}]}},
    {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Read"}]}},
    {"type": "assistant", "message": {"content": [{"type": "text", "text": "Trabalho e Estudos."}]}},
    {"type": "result", "result": "Suas áreas são Trabalho e Estudos."},
]


class Proc:
    def __init__(self, linhas, registro):
        self.stdout = iter([json.dumps(x) + "\n" for x in linhas] + ["lixo não json\n"])
        self.registro = registro
        self.returncode = 0
        self.stdin = self

    def write(self, texto):
        self.registro["stdin"] = self.registro.get("stdin", "") + texto

    def close(self):
        self.registro["stdin_fechado"] = True

    def wait(self, timeout=None):
        return 0

    def poll(self):
        return 0

    def kill(self):
        self.registro["morto"] = True


def popen_falso(linhas, registro):
    def popen(argv, **kw):
        registro["argv"], registro["cwd"] = argv, kw.get("cwd")
        return Proc(linhas, registro)
    return popen


class TestPerguntar(unittest.TestCase):
    def test_emite_texto_dos_assistentes(self):
        reg = {}
        partes = list(perguntar.perguntar("Quais minhas áreas?", Path("/r"), popen=popen_falso(LINHAS, reg)))
        self.assertEqual([p for p in partes if p], ["Suas áreas são ", "Trabalho e Estudos."])
        self.assertEqual(reg["argv"][:2], ["claude", "-p"])
        self.assertIn("stream-json", reg["argv"])
        self.assertEqual(reg["cwd"], Path("/r"))

    def test_cai_no_result(self):
        reg = {}
        linhas = [LINHAS[0], LINHAS[4]]
        self.assertEqual([p for p in perguntar.perguntar("x", Path("/r"), popen=popen_falso(linhas, reg)) if p],
                         ["Suas áreas são Trabalho e Estudos."])

    def test_pergunta_vazia_recusa(self):
        with self.assertRaises(ValueError):
            perguntar.validar("   ")
        with self.assertRaises(ValueError):
            perguntar.validar("x" * 4001)

    def test_claude_ausente_mensagem(self):
        def popen(argv, **kw):
            raise FileNotFoundError()
        self.assertEqual(list(perguntar.perguntar("x", Path("/r"), popen=popen)),
                         ["Não encontrei o `claude` neste computador."])

    def test_fechar_mata_o_processo(self):
        reg = {}
        g = perguntar.perguntar("x", Path("/r"), popen=popen_falso(LINHAS, reg))
        next(g)
        g.close()
        self.assertTrue(reg.get("morto"))

    def test_rota_sse_formata_eventos(self):
        srv, porta, _ = servidor_painel(fontes={"perguntar": lambda p, raiz: iter(["Olá", " mundo"])})
        try:
            origin = f"http://127.0.0.1:{porta}"
            st, h, corpo = pedir(porta, "/api/perguntar", "POST", {"pergunta": "oi"}, origin=origin)
            self.assertEqual(st, 200)
            self.assertIn("text/event-stream", h["Content-Type"])
            texto = corpo.decode()
            self.assertIn('data: "Olá"\n\n', texto)
            self.assertIn('data: " mundo"\n\n', texto)
            self.assertTrue(texto.endswith("event: fim\ndata: {}\n\n"))
            st, _, _ = pedir(porta, "/api/perguntar", "POST", {"pergunta": ""}, origin=origin)
            self.assertEqual(st, 400)
        finally:
            srv.shutdown()
            srv.server_close()


class TestPerguntarRobustez(unittest.TestCase):
    def test_pergunta_vai_pelo_stdin_e_nao_vira_opcao(self):
        reg = {}
        list(perguntar.perguntar("-h me ajuda", Path("/r"), popen=popen_falso(LINHAS, reg)))
        self.assertNotIn("-h me ajuda", reg["argv"])
        self.assertEqual(reg["stdin"], "-h me ajuda")
        self.assertTrue(reg["stdin_fechado"])

    def test_linha_sem_texto_gera_batida(self):
        reg = {}
        partes = list(perguntar.perguntar("x", Path("/r"), popen=popen_falso(LINHAS, reg)))
        self.assertIn(None, partes)  # tool_use/system viram batida para detectar desistência

    def test_rota_envia_batida_como_comentario_sse(self):
        srv, porta, _ = servidor_painel(fontes={"perguntar": lambda p, raiz: iter([None, "Oi"])})
        try:
            st, _, corpo = pedir(porta, "/api/perguntar", "POST", {"pergunta": "oi"},
                                 origin=f"http://127.0.0.1:{porta}")
            self.assertTrue(corpo.decode().startswith(': .\n\ndata: "Oi"'))
        finally:
            srv.shutdown()
            srv.server_close()
