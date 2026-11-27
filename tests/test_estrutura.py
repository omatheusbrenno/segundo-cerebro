import unittest

from tests.apoio import repo_falso, repo_valido
from cerebrolib.estrutura import estimar_tokens, verificar_estrutura


class TestEstrutura(unittest.TestCase):
    def test_repo_valido_sem_problemas(self):
        self.assertEqual(verificar_estrutura(repo_valido()), [])

    def test_pasta_de_topo_sem_linha_no_indice(self):
        raiz = repo_valido(**{"INDICE.md": "- [skills](skills/) — skills\n"})
        problemas = verificar_estrutura(raiz)
        self.assertTrue(any("areas/" in p for p in problemas), problemas)

    def test_pastas_tecnicas_ignoradas_pelo_indice(self):
        raiz = repo_valido(**{"bin/x": "", "tests/x": "", "docs/x": "", ".cerebro/x": ""})
        self.assertEqual(verificar_estrutura(raiz), [])

    def test_agents_acima_de_120_linhas(self):
        raiz = repo_valido(**{"AGENTS.md": "l\n" * 121})
        self.assertIn("AGENTS.md: 121 linhas (máx 120)", verificar_estrutura(raiz))

    def test_orcamento_de_tokens(self):
        indice = "- [areas](areas/) — a\n- [skills](skills/) — s\n"
        agents = "x" * (12004 - len(indice))
        raiz = repo_valido(**{"AGENTS.md": agents, "INDICE.md": indice})
        problemas = verificar_estrutura(raiz)
        self.assertTrue(any("3001 tokens (máx 3000)" in p for p in problemas), problemas)

    def test_pasta_proibida(self):
        raiz = repo_valido(**{"areas/arquivo/velho.md": "x"})
        self.assertTrue(any("arquivo/" in p for p in verificar_estrutura(raiz)))

    def test_pasta_arquivo_dentro_de_skill_permitida(self):
        raiz = repo_valido(**{"skills/x/registro/arquivo/a.md": "x"})
        self.assertEqual(verificar_estrutura(raiz), [])

    def test_nome_com_acento(self):
        raiz = repo_valido(**{"areas/decisões.md": "x"})
        self.assertTrue(any("decisões.md" in p for p in verificar_estrutura(raiz)))

    def test_estimar_tokens_arredonda_para_cima(self):
        self.assertEqual(estimar_tokens("abcde"), 2)


if __name__ == "__main__":
    unittest.main()
