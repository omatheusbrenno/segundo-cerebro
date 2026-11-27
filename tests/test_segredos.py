import subprocess
import unittest

from tests.apoio import RAIZ, repo_falso
from cerebrolib.segredos import achar_segredos

# Montados em tempo de execução para este arquivo não conter segredos literais.
GITHUB = "ghp" + "_" + "A1b2C3d4" * 4 + "Zz99"
ANTHROPIC = "sk-" + "ant-api03-" + "x" * 40
AWS = "AK" + "IA" + "ABCDEFGHIJKLMNOP"
CHAVE = "-----BEGIN " + "OPENSSH PRIVATE KEY-----"


def achar(arquivos):
    raiz = repo_falso(arquivos)
    return achar_segredos([raiz / c for c in arquivos]), raiz


class TestSegredos(unittest.TestCase):
    def tipos(self, conteudo, nome="a.md"):
        achados, _ = achar({nome: conteudo})
        return [t for _, _, t in achados]

    def test_github_token(self):
        self.assertEqual(self.tipos(f"x\ntoken = {GITHUB}\n"), ["github-token"])

    def test_anthropic_key(self):
        self.assertEqual(self.tipos(ANTHROPIC), ["anthropic-key"])

    def test_aws_key(self):
        self.assertEqual(self.tipos(AWS), ["aws-key"])

    def test_chave_privada(self):
        self.assertEqual(self.tipos(CHAVE), ["chave-privada"])

    def test_arquivo_env(self):
        self.assertEqual(self.tipos("A=1", ".env"), ["arquivo-sensivel"])

    def test_arquivo_credentials(self):
        self.assertEqual(self.tipos("{}", "x.credentials.json"), ["arquivo-sensivel"])

    def test_ignora_exemplo(self):
        self.assertEqual(self.tipos("SENHA=", "conexoes.env.exemplo"), [])

    def test_linha_correta(self):
        achados, _ = achar({"a.md": f"um\ndois\n{GITHUB}\n"})
        self.assertEqual(achados[0][1], 3)

    def test_ignora_binario(self):
        raiz = repo_falso({})
        (raiz / "b.bin").write_bytes(b"\xff\xfe\x00" + GITHUB.encode())
        self.assertEqual(achar_segredos([raiz / "b.bin"]), [])

    def test_saida_nao_contem_o_valor(self):
        achados, raiz = achar({"a.md": GITHUB})
        self.assertNotIn(GITHUB, str(achados))
        subprocess.run(["git", "init", "-q", str(raiz)], check=True)
        subprocess.run(["git", "-C", str(raiz), "add", "-A"], check=True)
        r = subprocess.run([str(RAIZ / "bin" / "cerebro"), "--raiz", str(raiz), "verificar", "segredos"],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)
        self.assertNotIn(GITHUB, r.stdout + r.stderr)
        self.assertIn("a.md:1", r.stdout)


if __name__ == "__main__":
    unittest.main()
