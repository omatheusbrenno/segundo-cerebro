import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from tests.apoio import repo_falso
from cerebrolib.conta import comparar_conta, empacotar, hash_skill, relatar

ORG = "org1_user1"


def cenario(repo_skills, conta_skills, fontes=None):
    raiz = repo_falso({f"skills/{n}/{a}": c for n, arqs in repo_skills.items() for a, c in arqs.items()})
    home = Path(tempfile.mkdtemp())
    org = home / ".claude/skills/synced" / ORG
    for n, arqs in conta_skills.items():
        for a, c in arqs.items():
            (org / n / a).parent.mkdir(parents=True, exist_ok=True)
            (org / n / a).write_text(c)
    fontes = fontes or {}
    manifesto = {"skills": [{"name": n, "source": fontes.get(n, "plugin")} for n in conta_skills]}
    org.mkdir(parents=True, exist_ok=True)
    (org / "manifest.json").write_text(json.dumps(manifesto))
    return raiz, home


def estados(raiz, home):
    return {(r["skill"], r["estado"]) for r in comparar_conta(raiz, home)}


class TestConta(unittest.TestCase):
    def test_igual(self):
        raiz, home = cenario({"a": {"SKILL.md": "x"}}, {"a": {"SKILL.md": "x"}})
        self.assertEqual(estados(raiz, home), {("a", "igual")})

    def test_diferente(self):
        raiz, home = cenario({"a": {"SKILL.md": "x"}}, {"a": {"SKILL.md": "y"}})
        self.assertEqual(estados(raiz, home), {("a", "diferente")})

    def test_so_na_conta(self):
        raiz, home = cenario({}, {"b": {"SKILL.md": "x"}})
        self.assertEqual(estados(raiz, home), {("b", "so-na-conta")})

    def test_so_no_repo(self):
        raiz, home = cenario({"a": {"SKILL.md": "x"}}, {})
        self.assertEqual(estados(raiz, home), {("a", "so-no-repo")})

    def test_so_no_repo_nao_e_problema(self):
        raiz, home = cenario({"a": {"SKILL.md": "x"}}, {})
        self.assertEqual(relatar(raiz, home), [])

    def test_relatorio_distingue_orgs(self):
        raiz, home = cenario({"a": {"SKILL.md": "x"}}, {"a": {"SKILL.md": "y"}})
        self.assertIn("org1_user1", relatar(raiz, home)[0])

    def test_terceiros_omitidos(self):
        raiz, home = cenario({}, {"pdf": {"SKILL.md": "x"}}, {"pdf": "anthropic"})
        self.assertEqual(estados(raiz, home), set())

    def test_ignora_registro(self):
        raiz, home = cenario({"a": {"SKILL.md": "x", "registro/d.md": "novo"}}, {"a": {"SKILL.md": "x"}})
        self.assertEqual(estados(raiz, home), {("a", "igual")})

    def test_variante_conta_usada_na_comparacao(self):
        raiz, home = cenario({"a": {"SKILL.md": "completa", "conta/SKILL.md": "leve"}},
                             {"a": {"SKILL.md": "leve"}})
        self.assertEqual(estados(raiz, home), {("a", "igual")})

    def test_hash_estavel(self):
        raiz, _ = cenario({"a": {"SKILL.md": "x", "r/b.md": "y"}}, {})
        self.assertEqual(hash_skill(raiz / "skills/a"), hash_skill(raiz / "skills/a"))

    def test_zip_tem_skill_md_na_raiz_da_pasta(self):
        raiz, _ = cenario({"a": {"SKILL.md": "x", "refs/r.md": "y", "registro/d.md": "z"}}, {})
        z = empacotar(raiz, "a", Path(tempfile.mkdtemp()))
        nomes = zipfile.ZipFile(z).namelist()
        self.assertIn("a/SKILL.md", nomes)
        self.assertIn("a/refs/r.md", nomes)
        self.assertNotIn("a/registro/d.md", nomes)

    def test_zip_usa_variante_conta(self):
        raiz, _ = cenario({"a": {"SKILL.md": "completa", "conta/SKILL.md": "leve"}}, {})
        z = zipfile.ZipFile(empacotar(raiz, "a", Path(tempfile.mkdtemp())))
        self.assertEqual(z.read("a/SKILL.md").decode(), "leve")
        self.assertEqual([n for n in z.namelist()], ["a/SKILL.md"])


if __name__ == "__main__":
    unittest.main()
