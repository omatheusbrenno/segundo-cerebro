import subprocess
import tempfile
import unittest
from pathlib import Path

from tests.apoio import RAIZ
from cerebrolib.sincronizar import sincronizar

GITHUB = "ghp" + "_" + "A1b2C3d4" * 4 + "Zz99"


def git(pasta, *args):
    return subprocess.run(["git", "-C", str(pasta), *args], capture_output=True, text=True, check=True).stdout


def par_de_clones():
    base = Path(tempfile.mkdtemp(prefix="cerebro-sync-"))
    remoto = base / "remoto.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(remoto)], check=True)
    clones = []
    for nome in ("a", "b"):
        c = base / nome
        subprocess.run(["git", "clone", "-q", str(remoto), str(c)], check=True, capture_output=True)
        git(c, "config", "user.email", "t@t")
        git(c, "config", "user.name", "t")
        git(c, "checkout", "-q", "-B", "main")
        clones.append(c)
    a, b = clones
    (a / ".gitattributes").write_text((RAIZ / ".gitattributes").read_text())
    (a / "LOG.md").write_text("# log\n")
    (a / "nota.md").write_text("base\n")
    git(a, "add", "-A")
    git(a, "commit", "-qm", "base")
    git(a, "push", "-q", "-u", "origin", "main")
    git(b, "pull", "-q", "origin", "main")
    git(b, "branch", "-q", "--set-upstream-to=origin/main", "main")
    return a, b, remoto


def ultimo_assunto(pasta):
    return git(pasta, "log", "-1", "--format=%s").strip()


class TestSincronizar(unittest.TestCase):
    def test_stop_commita_sem_rede(self):
        a, _, _ = par_de_clones()
        git(a, "remote", "set-url", "origin", "/caminho/que/nao/existe.git")
        (a / "nota.md").write_text("mudou\n")
        self.assertEqual(sincronizar(a, "Stop"), 0)
        self.assertTrue(ultimo_assunto(a).startswith("cerebro: 1 arquivo"))

    def test_stop_sem_mudancas_nao_commita(self):
        a, _, _ = par_de_clones()
        sincronizar(a, "Stop")
        self.assertEqual(ultimo_assunto(a), "base")

    def test_stop_bloqueia_segredo(self):
        a, _, _ = par_de_clones()
        (a / "vaza.md").write_text(GITHUB)
        self.assertEqual(sincronizar(a, "Stop"), 0)
        self.assertEqual(ultimo_assunto(a), "base")
        self.assertTrue((a / "vaza.md").exists())
        aviso = (a / ".cerebro/avisos.md").read_text()
        self.assertIn("vaza.md:1", aviso)
        self.assertNotIn(GITHUB, aviso)

    def test_session_end_faz_push(self):
        a, _, remoto = par_de_clones()
        (a / "nota.md").write_text("fim\n")
        sincronizar(a, "SessionEnd")
        self.assertTrue(git(remoto, "log", "-1", "--format=%s").startswith("cerebro:"))

    def test_session_start_puxa_e_envia(self):
        a, b, remoto = par_de_clones()
        (b / "outro.md").write_text("de b\n")
        git(b, "add", "-A")
        git(b, "commit", "-qm", "de b")
        git(b, "push", "-q")
        (a / "local.md").write_text("de a\n")
        git(a, "add", "-A")
        git(a, "commit", "-qm", "de a")
        self.assertEqual(sincronizar(a, "SessionStart"), 0)
        self.assertTrue((a / "outro.md").exists())
        self.assertEqual(git(remoto, "log", "-1", "--format=%s").strip(), "de a")

    def test_conflito_aborta_rebase(self):
        a, b, _ = par_de_clones()
        (b / "nota.md").write_text("versão b\n")
        git(b, "commit", "-qam", "b")
        git(b, "push", "-q")
        (a / "nota.md").write_text("versão a\n")
        git(a, "commit", "-qam", "a")
        self.assertEqual(sincronizar(a, "SessionStart"), 0)
        self.assertEqual((a / "nota.md").read_text(), "versão a\n")
        self.assertFalse((a / ".git/rebase-merge").exists())
        self.assertIn("conflito", (a / ".cerebro/avisos.md").read_text())

    def test_log_union_sem_conflito(self):
        a, b, _ = par_de_clones()
        with open(b / "LOG.md", "a") as f:
            f.write("## [2026-11-24] ingest | de b\n")
        git(b, "commit", "-qam", "b")
        git(b, "push", "-q")
        with open(a / "LOG.md", "a") as f:
            f.write("## [2026-11-24] ingest | de a\n")
        git(a, "commit", "-qam", "a")
        sincronizar(a, "SessionStart")
        log = (a / "LOG.md").read_text()
        self.assertIn("de a", log)
        self.assertIn("de b", log)

    def test_session_start_nao_aborta_rebase_do_usuario(self):
        a, b, _ = par_de_clones()
        git(a, "checkout", "-q", "-b", "tema")
        (a / "nota.md").write_text("tema\n")
        git(a, "commit", "-qam", "tema")
        git(a, "checkout", "-q", "main")
        (a / "nota.md").write_text("main\n")
        git(a, "commit", "-qam", "main")
        git(a, "checkout", "-q", "tema")
        subprocess.run(["git", "-C", str(a), "rebase", "main"], capture_output=True)
        (a / "nota.md").write_text("resolvido à mão\n")
        git(a, "add", "nota.md")
        sincronizar(a, "SessionStart")
        self.assertTrue((a / ".git/rebase-merge").exists() or (a / ".git/rebase-apply").exists())
        self.assertEqual((a / "nota.md").read_text(), "resolvido à mão\n")

    def test_stop_nao_commita_conflito(self):
        a, b, _ = par_de_clones()
        git(a, "checkout", "-q", "-b", "outra")
        (a / "nota.md").write_text("outra\n")
        git(a, "commit", "-qam", "outra")
        git(a, "checkout", "-q", "main")
        (a / "nota.md").write_text("main\n")
        git(a, "commit", "-qam", "main")
        subprocess.run(["git", "-C", str(a), "merge", "outra"], capture_output=True)
        sincronizar(a, "Stop")
        self.assertEqual(ultimo_assunto(a), "main")
        self.assertIn("UU", git(a, "status", "--porcelain"))

    def test_stop_ignora_branch_que_nao_e_padrao(self):
        a, _, _ = par_de_clones()
        git(a, "checkout", "-q", "-b", "feature")
        (a / "nota.md").write_text("meio feito\n")
        sincronizar(a, "Stop")
        self.assertEqual(ultimo_assunto(a), "base")

    def test_avisos_mostrados_saem_da_fila(self):
        a, _, _ = par_de_clones()
        (a / ".cerebro").mkdir()
        (a / ".cerebro/avisos.md").write_text("- velho\n")
        sincronizar(a, "SessionStart")
        self.assertFalse((a / ".cerebro/avisos.md").read_text().strip() if (a / ".cerebro/avisos.md").exists() else "")
        self.assertIn("velho", (a / ".cerebro/avisos-vistos.md").read_text())

    def test_aviso_repetido_nao_duplica(self):
        a, _, _ = par_de_clones()
        (a / "vaza.md").write_text(GITHUB)
        sincronizar(a, "Stop")
        sincronizar(a, "Stop")
        self.assertEqual((a / ".cerebro/avisos.md").read_text().count("vaza.md:1"), 1)

    def test_erro_inesperado_nao_derruba_o_hook(self):
        from unittest import mock
        a, _, _ = par_de_clones()
        (a / "nota.md").write_text("x\n")
        with mock.patch("cerebrolib.segredos.arquivos_do_git",
                        side_effect=subprocess.CalledProcessError(1, "git")):
            self.assertEqual(sincronizar(a, "Stop"), 0)

    def test_git_roda_sem_prompt_interativo(self):
        from cerebrolib import sincronizar as mod
        self.assertEqual(mod._ambiente()["GIT_TERMINAL_PROMPT"], "0")


if __name__ == "__main__":
    unittest.main()
