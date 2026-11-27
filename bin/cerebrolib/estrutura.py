"""Verificação da estrutura do cérebro: índice, orçamento de tokens, nomes."""
import math
from pathlib import Path

MAX_LINHAS_AGENTS = 120
MAX_TOKENS_FIXOS = 3000
TOPO_TECNICO = {".git", ".cerebro", ".superpowers", "bin", "tests", "docs"}
IGNORAR = {".git", ".cerebro", ".superpowers", "__pycache__", "node_modules", "motor", "work"}
PROIBIDAS = {"arquivo", "deprecated"}


def raiz_repo() -> Path:
    atual = Path(__file__).resolve().parent
    for pasta in [atual, *atual.parents]:
        if (pasta / "AGENTS.md").exists() or (pasta / ".git").exists():
            return pasta
    raise FileNotFoundError("raiz do repositório do cérebro não encontrada")


def estimar_tokens(texto: str) -> int:
    return math.ceil(len(texto) / 4)


def _ler(caminho: Path) -> str:
    return caminho.read_text(encoding="utf-8") if caminho.exists() else ""


def _percorrer(raiz: Path):
    for item in sorted(raiz.iterdir()):
        if item.name in IGNORAR:
            continue
        yield item
        if item.is_dir() and not item.is_symlink():
            yield from _percorrer(item)


def verificar_estrutura(raiz: Path) -> list[str]:
    problemas = []
    agents, indice = _ler(raiz / "AGENTS.md"), _ler(raiz / "INDICE.md")

    linhas = len(agents.splitlines())
    if linhas > MAX_LINHAS_AGENTS:
        problemas.append(f"AGENTS.md: {linhas} linhas (máx {MAX_LINHAS_AGENTS})")

    tokens = estimar_tokens(agents + indice)
    if tokens > MAX_TOKENS_FIXOS:
        problemas.append(f"AGENTS.md + INDICE.md: {tokens} tokens (máx {MAX_TOKENS_FIXOS})")

    for pasta in sorted(p for p in raiz.iterdir() if p.is_dir()):
        if pasta.name in TOPO_TECNICO or pasta.name.startswith("."):
            continue
        if f"({pasta.name}/)" not in indice:
            problemas.append(f"INDICE.md: falta a linha da pasta {pasta.name}/")

    for item in _percorrer(raiz):
        rel = item.relative_to(raiz).as_posix()
        if item.is_dir() and item.name in PROIBIDAS and not rel.startswith("skills/"):
            problemas.append(f"pasta proibida: {rel}/ (o git é o arquivo)")
        if not item.name.isascii():
            problemas.append(f"nome com acento ou não-ASCII: {rel}")
    return problemas
