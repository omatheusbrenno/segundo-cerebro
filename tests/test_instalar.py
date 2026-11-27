import json
import tempfile
import unittest
from pathlib import Path

from tests.apoio import RAIZ, repo_falso
from cerebrolib.estrutura import estimar_tokens
from cerebrolib.instalar import NUCLEO_FIM, NUCLEO_INICIO, instalar, slug_projeto


def cenario():
    raiz = repo_falso({
        "skills/alfa/SKILL.md": "alfa",
        "skills/beta/SKILL.md": "beta",
        "assistente/nucleo.md": "Sou {{assistente}}, de {{dono}}.",
        "memoria/claude/.gitkeep": "",
        "bin/cerebro": "",
    })
    home = Path(tempfile.mkdtemp(prefix="cerebro-home-"))
    return raiz, home


class TestInstalar(unittest.TestCase):
    def test_slug_projeto(self):
        self.assertEqual(slug_projeto(Path("/home/m/.config/x")), "-home-m--config-x")

    def test_cria_links_das_skills(self):
        raiz, home = cenario()
        instalar(raiz, home)
        for s in ("alfa", "beta"):
            link = home / ".claude/skills" / s
            self.assertTrue(link.is_symlink())
            self.assertEqual(link.resolve(), (raiz / "skills" / s).resolve())

    def test_pasta_comum_vai_para_backup(self):
        raiz, home = cenario()
        local = home / ".claude/skills/alfa"
        local.mkdir(parents=True)
        (local / "SKILL.md").write_text("versão local mais nova")
        relatorio = instalar(raiz, home)
        backups = list((home / ".claude/skills").glob(".backup-*/alfa/SKILL.md"))
        self.assertEqual(len(backups), 1)
        self.assertEqual(backups[0].read_text(), "versão local mais nova")
        self.assertTrue(local.is_symlink())
        self.assertTrue(any("backup" in l for l in relatorio))

    def test_link_errado_e_substituido(self):
        raiz, home = cenario()
        (home / ".claude/skills").mkdir(parents=True)
        (home / ".claude/skills/alfa").symlink_to("/caminho/inexistente")
        instalar(raiz, home)
        self.assertEqual((home / ".claude/skills/alfa").resolve(), (raiz / "skills/alfa").resolve())

    def test_idempotente(self):
        raiz, home = cenario()
        instalar(raiz, home)
        segunda = instalar(raiz, home)
        self.assertTrue(any("já instalado" in l for l in segunda))
        self.assertFalse(list((home / ".claude/skills").glob(".backup-*")))
        cfg = json.loads((home / ".claude/settings.json").read_text())
        self.assertEqual(len(cfg["hooks"]["Stop"]), 1)

    def test_memoria_existente_e_migrada(self):
        raiz, home = cenario()
        mem = home / ".claude/projects" / slug_projeto(raiz) / "memory"
        mem.mkdir(parents=True)
        (mem / "fato.md").write_text("lembrar disso")
        instalar(raiz, home)
        self.assertEqual((raiz / "memoria/claude/fato.md").read_text(), "lembrar disso")
        self.assertTrue(mem.is_symlink())
        self.assertEqual(mem.resolve(), (raiz / "memoria/claude").resolve())

    def test_nucleo_substituido_entre_marcadores(self):
        raiz, home = cenario()
        cm = home / ".claude/CLAUDE.md"
        cm.parent.mkdir(parents=True)
        cm.write_text(f"antes\n{NUCLEO_INICIO}\nvelho\n{NUCLEO_FIM}\ndepois\n")
        instalar(raiz, home)
        texto = cm.read_text()
        self.assertIn("antes\n", texto)
        self.assertIn("depois\n", texto)
        self.assertIn("Sou a assistente (ainda sem nome), de o dono deste cérebro.", texto)
        self.assertNotIn("velho", texto)
        self.assertEqual(texto.count(NUCLEO_INICIO), 1)

    def test_nucleo_acrescentado_quando_nao_ha_marcadores(self):
        raiz, home = cenario()
        cm = home / ".claude/CLAUDE.md"
        cm.parent.mkdir(parents=True)
        cm.write_text("minhas regras\n")
        instalar(raiz, home)
        self.assertTrue(cm.read_text().startswith("minhas regras\n"))
        self.assertIn("Sou a assistente (ainda sem nome)", cm.read_text())

    def test_hooks_mesclados_sem_duplicar(self):
        raiz, home = cenario()
        st = home / ".claude/settings.json"
        st.parent.mkdir(parents=True)
        alheio = {"hooks": [{"type": "command", "command": "outro-plugin"}]}
        st.write_text(json.dumps({"model": "opus", "hooks": {"Stop": [alheio]}}))
        instalar(raiz, home)
        instalar(raiz, home)
        cfg = json.loads(st.read_text())
        self.assertEqual(cfg["model"], "opus")
        cmds = [h["command"] for g in cfg["hooks"]["Stop"] for h in g["hooks"]]
        self.assertIn("outro-plugin", cmds)
        self.assertEqual(sum("bin/cerebro" in c and "sincronizar" in c for c in cmds), 1)
        for evento in ("SessionStart", "SessionEnd"):
            self.assertIn(evento, cfg["hooks"])
        self.assertIn("--evento Stop", next(c for c in cmds if "sincronizar" in c))

    def test_settings_ganha_backup_antes_de_mudar(self):
        raiz, home = cenario()
        st = home / ".claude/settings.json"
        st.parent.mkdir(parents=True)
        st.write_text('{"model": "opus"}')
        instalar(raiz, home)
        backups = list(st.parent.glob("settings.json.bak-*"))
        self.assertEqual(len(backups), 1)
        self.assertEqual(json.loads(backups[0].read_text()), {"model": "opus"})

    def test_cria_pre_commit_que_verifica_segredos(self):
        raiz, home = cenario()
        (raiz / ".git/hooks").mkdir(parents=True)
        instalar(raiz, home)
        hook = raiz / ".git/hooks/pre-commit"
        self.assertIn("verificar segredos --staged", hook.read_text())
        self.assertTrue(hook.stat().st_mode & 0o111)

    def test_cria_comando_cerebro_no_path(self):
        raiz, home = cenario()
        relatorio = instalar(raiz, home)
        link = home / ".local/bin/cerebro"
        self.assertTrue(link.is_symlink())
        self.assertEqual(link.resolve(), (raiz / "bin/cerebro").resolve())
        self.assertIn("instalado: comando cerebro", relatorio)
        self.assertIn("já instalado: comando cerebro", instalar(raiz, home))

    def test_comando_cerebro_alheio_nao_e_tocado(self):
        raiz, home = cenario()
        alheio = home / ".local/bin/cerebro"
        alheio.parent.mkdir(parents=True)
        alheio.write_text("outro programa")
        relatorio = instalar(raiz, home)
        self.assertFalse(alheio.is_symlink())
        self.assertEqual(alheio.read_text(), "outro programa")
        self.assertTrue(any("não mexi" in r for r in relatorio))

    @unittest.skipUnless((RAIZ / "assistente/nucleo.md").exists(), "sem núcleo")
    def test_nucleo_dentro_do_orcamento(self):
        self.assertLessEqual(estimar_tokens((RAIZ / "assistente/nucleo.md").read_text()), 1000)


if __name__ == "__main__":
    unittest.main()
