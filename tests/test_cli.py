import subprocess
import unittest

from tests.apoio import RAIZ, repo_valido

CEREBRO = str(RAIZ / "bin" / "cerebro")


def rodar(*args):
    return subprocess.run([CEREBRO, *args], capture_output=True, text=True)


class TestCli(unittest.TestCase):
    def test_verificar_estrutura_ok_sai_com_zero(self):
        r = rodar("--raiz", str(repo_valido()), "verificar", "estrutura")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_verificar_estrutura_com_problema_sai_com_um(self):
        raiz = repo_valido(**{"AGENTS.md": "l\n" * 121})
        r = rodar("--raiz", str(raiz), "verificar", "estrutura")
        self.assertEqual(r.returncode, 1)
        self.assertIn("121 linhas", r.stdout)

    def test_instalar_pela_cli(self):
        import tempfile
        raiz = repo_valido(**{"assistente/nucleo.md": "Sou {{assistente}}.", "bin/cerebro": ""})
        home = tempfile.mkdtemp()
        r = rodar("--raiz", str(raiz), "--home", home, "instalar")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("instalado: skill x", r.stdout)

    def test_sincronizar_fora_de_repo_git_sai_com_zero(self):
        import tempfile
        r = rodar("--raiz", tempfile.mkdtemp(), "sincronizar", "--evento", "Stop")
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_empacotar_pela_cli(self):
        import tempfile
        destino = tempfile.mkdtemp()
        r = rodar("--raiz", str(repo_valido()), "empacotar", "x", "--destino", destino)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("x.zip", r.stdout)

    def test_verificar_drift_pela_cli(self):
        import tempfile
        r = rodar("--raiz", str(repo_valido()), "--home", tempfile.mkdtemp(), "verificar", "drift")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_sessoes_pela_cli_sem_sessoes(self):
        import tempfile
        r = rodar("--home", tempfile.mkdtemp(), "sessoes", "--data", "2026-11-25")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("nenhuma sessão", r.stdout)


if __name__ == "__main__":
    unittest.main()
