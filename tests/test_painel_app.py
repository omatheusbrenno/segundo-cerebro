import json
import time
import unittest

from tests.apoio import pedir, servidor_painel


class TestPainelApp(unittest.TestCase):
    def setUp(self):
        self.srv, self.porta, self.th = servidor_painel()

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()

    def test_saude_responde_identidade(self):
        st, _, corpo = pedir(self.porta, "/api/saude")
        self.assertEqual(st, 200)
        self.assertEqual(json.loads(corpo), {"app": "cerebro-painel", "versao": 1})

    def test_host_estranho_recebe_403(self):
        st, _, _ = pedir(self.porta, "/api/saude", host="evil.com:47800")
        self.assertEqual(st, 403)

    def test_post_sem_origin_recebe_403(self):
        st, _, _ = pedir(self.porta, "/api/saude", metodo="POST", corpo={})
        self.assertEqual(st, 403)
        st, _, _ = pedir(self.porta, "/api/saude", metodo="POST", corpo={},
                         origin=f"http://127.0.0.1:{self.porta}")
        self.assertIn(st, (404, 405))

    def test_static_nao_sai_de_web(self):
        st, _, _ = pedir(self.porta, "/static/../servidor/app.py")
        self.assertEqual(st, 404)
        st, _, _ = pedir(self.porta, "/static/%2e%2e/servidor/app.py")
        self.assertEqual(st, 404)

    def test_raiz_serve_index(self):
        st, h, corpo = pedir(self.porta, "/")
        self.assertEqual(st, 200)
        self.assertIn("text/html", h["Content-Type"])


class TestOciosidade(unittest.TestCase):
    def test_encerra_por_ociosidade(self):
        srv, porta, th = servidor_painel(ocioso=0.5)
        pedir(porta, "/api/saude")
        th.join(timeout=3)
        self.assertFalse(th.is_alive())
        srv.server_close()
