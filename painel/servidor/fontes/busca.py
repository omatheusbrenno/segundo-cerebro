"""Busca simples no Markdown do cérebro, sem acento e sem diferenciar maiúsculas."""
import os
import unicodedata
from pathlib import Path

IGNORAR = ("distribuicao/", "painel/web/vendor/")
PASTAS_OCULTAS = {".git", ".cerebro", ".superpowers", "node_modules", "__pycache__"}


def normalizar(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", texto) if not unicodedata.combining(c)).lower()


def arquivos_md(raiz: Path):
    raiz = Path(raiz)
    for pasta, subpastas, nomes in os.walk(raiz):
        rel_pasta = os.path.relpath(pasta, raiz)
        rel_pasta = "" if rel_pasta == "." else rel_pasta.replace(os.sep, "/") + "/"
        subpastas[:] = [s for s in subpastas
                        if s not in PASTAS_OCULTAS and not (rel_pasta + s + "/").startswith(IGNORAR)]
        for nome in nomes:
            if nome.endswith(".md"):
                yield rel_pasta + nome, Path(pasta) / nome


def buscar(raiz: Path, termo: str, limite: int = 30) -> list[dict]:
    alvo = normalizar((termo or "").strip())
    if len(alvo) < 2:
        return []
    achados = []
    for rel, arq in arquivos_md(raiz):
        try:
            linhas = arq.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        titulo = next((ln[2:].strip() for ln in linhas if ln.startswith("# ")), Path(rel).stem)
        pontos = 10 if (alvo in normalizar(rel) or alvo in normalizar(titulo)) else 0
        primeira = None
        for n, ln in enumerate(linhas, 1):
            if alvo in normalizar(ln):
                pontos += 1
                if primeira is None:
                    primeira = (n, ln.strip()[:160])
        if pontos:
            linha, trecho = primeira or (1, titulo)
            achados.append({"caminho": rel, "titulo": titulo, "linha": linha, "trecho": trecho, "pontos": pontos})
    achados.sort(key=lambda a: (-a["pontos"], a["caminho"]))
    return achados[:limite]
