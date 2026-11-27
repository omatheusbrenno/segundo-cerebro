import json
import tempfile
import unittest
import urllib.error
from pathlib import Path

from tests.apoio import repo_valido
from cerebrolib import instalar, painel_cli


class Executar:
    def __init__(self):
        self.chamadas = []

    def __call__(self, argv, **kw):
        self.chamadas.append(argv)


@unittest.skipUnless(instalar.LINUX, "socket do systemd e atalhos .desktop são só do Linux")
class TestInstalarPainel(unittest.TestCase):
    def setUp(self):
        self.raiz = repo_valido()
        self.home = Path(tempfile.mkdtemp())
        self.exe = Executar()
        self.rel = []
        instalar._painel(self.raiz, self.home, self.rel, executar=self.exe)

    def ler(self, rel):
        return (self.home / rel).read_text()

    def test_instalar_escreve_socket_em_loopback_47800(self):
        s = self.ler(".config/systemd/user/cerebro-painel.socket")
        self.assertIn("ListenStream=127.0.0.1:47800", s)
        self.assertIn("Accept=no", s)
        self.assertIn("WantedBy=sockets.target", s)

    def test_service_aponta_para_raiz(self):
        s = self.ler(".config/systemd/user/cerebro-painel.service")
        self.assertIn(f"ExecStart=/usr/bin/python3 -I {self.raiz}/painel/servidor/app.py --raiz {self.raiz}", s)
        self.assertIn("Environment=PATH=%h/.local/bin:/usr/local/bin:/usr/bin", s)
        self.assertNotIn("[Install]", s)

    def test_atalho_e_autostart(self):
        d = self.ler(".local/share/applications/cerebro.desktop")
        self.assertIn("Name=Cérebro", d)
        self.assertIn(f"Exec=\"{self.raiz}/bin/cerebro\" painel", d)
        a = self.ler(".config/autostart/cerebro.desktop")
        self.assertIn("X-GNOME-Autostart-Delay=5", a)

    def test_autostart_respeita_sem_autoabrir(self):
        home = Path(tempfile.mkdtemp())
        (home / ".config/cerebro").mkdir(parents=True)
        (home / ".config/cerebro/sem-autoabrir").touch()
        instalar._painel(self.raiz, home, [], executar=Executar())
        self.assertFalse((home / ".config/autostart/cerebro.desktop").exists())

    def test_instalar_home_falso_nao_chama_systemctl(self):
        self.assertEqual(self.exe.chamadas, [])

    def test_instalar_idempotente(self):
        rel = []
        instalar._painel(self.raiz, self.home, rel, executar=self.exe)
        self.assertTrue(all(r.startswith("já instalado") for r in rel if "painel" in r), rel)
        self.assertEqual(list((self.home / ".config/systemd/user").glob("*.bak-*")), [])

    def test_arquivo_diferente_ganha_backup(self):
        s = self.home / ".config/systemd/user/cerebro-painel.socket"
        s.write_text("mexido")
        instalar._painel(self.raiz, self.home, [], executar=self.exe)
        self.assertEqual(len(list(s.parent.glob("cerebro-painel.socket.bak-*"))), 1)


class TestPainelCli(unittest.TestCase):
    def test_abrir_com_painel_ativo_usa_o_navegador_padrao(self):
        from unittest import mock
        abertos = []
        with mock.patch.object(painel_cli, "estado", return_value="ativo"):
            codigo = painel_cli.executar("abrir", Path(tempfile.mkdtemp()), Path(tempfile.mkdtemp()),
                                         abrir=abertos.append)
        self.assertEqual((codigo, abertos), (0, [painel_cli.URL]))

    def test_abrir_com_porta_ocupada_nao_abre(self):
        from unittest import mock
        abertos = []
        with mock.patch.object(painel_cli, "estado", return_value="porta-ocupada"):
            codigo = painel_cli.executar("abrir", Path(tempfile.mkdtemp()), Path(tempfile.mkdtemp()),
                                         abrir=abertos.append)
        self.assertEqual((codigo, abertos), (1, []))

    def test_estado_porta_ocupada(self):
        class R:
            def __init__(self, corpo):
                self.corpo = corpo

            def read(self):
                return self.corpo

            def __enter__(self):
                return self

            def __exit__(self, *a):
                pass
        self.assertEqual(painel_cli.estado(lambda *a, **k: R(b'{"app": "cerebro-painel"}')), "ativo")
        self.assertEqual(painel_cli.estado(lambda *a, **k: R(b"<html>outro</html>")), "porta-ocupada")

        def recusa(*a, **k):
            raise urllib.error.URLError(ConnectionRefusedError())
        self.assertEqual(painel_cli.estado(recusa), "parado")

    @unittest.skipUnless(instalar.LINUX, "abrir no login é configurado só no Linux")
    def test_autoabrir_desliga_e_liga(self):
        raiz = repo_valido()
        home = Path(tempfile.mkdtemp())
        instalar._painel(raiz, home, [], executar=Executar())
        auto = home / ".config/autostart/cerebro.desktop"
        painel_cli.autoabrir(home, False, raiz)
        self.assertFalse(auto.exists())
        self.assertTrue((home / ".config/cerebro/sem-autoabrir").exists())
        painel_cli.autoabrir(home, True, raiz)
        self.assertTrue(auto.exists())
        self.assertFalse((home / ".config/cerebro/sem-autoabrir").exists())


class TestPainelForaDoLinux(unittest.TestCase):
    def test_fora_do_linux_so_orienta_e_nao_grava_nada(self):
        from unittest import mock
        home = Path(tempfile.mkdtemp())
        rel = []
        with mock.patch.object(instalar, "LINUX", False):
            instalar._painel(repo_valido(), home, rel)
            msg = painel_cli.autoabrir(home, False, repo_valido())
        self.assertEqual(rel, ["painel: rode `cerebro painel` para abrir (http://127.0.0.1:47800/)"])
        self.assertFalse((home / ".config").exists())
        self.assertIn("só é configurado automaticamente no Linux", msg)


class TestEstadoComOutroPrograma(unittest.TestCase):
    def test_http_erro_e_porta_ocupada(self):
        def responde_501(*a, **k):
            raise urllib.error.HTTPError(painel_cli.URL, 501, "Not Implemented", {}, None)
        self.assertEqual(painel_cli.estado(responde_501), "porta-ocupada")

    def test_resposta_nao_http_e_porta_ocupada(self):
        import http.client

        def ssh(*a, **k):
            raise http.client.BadStatusLine("SSH-2.0-OpenSSH")
        self.assertEqual(painel_cli.estado(ssh), "porta-ocupada")
