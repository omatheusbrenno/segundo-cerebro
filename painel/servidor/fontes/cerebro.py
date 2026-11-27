"""O cérebro como grafo: páginas Markdown (nós) e links entre elas (arestas)."""
import posixpath
import re
from pathlib import Path
from urllib.parse import unquote

from servidor.fontes.busca import arquivos_md

CAMADAS = (
    ("contexto", ("AGENTS.md", "INDICE.md", "CLAUDE.md", "README.md", "glossario.md", "eu/", "assistente/")),
    ("memoria", ("memoria/", "decisoes/", "fontes/", "LOG.md")),
    ("acao", ("skills/", "rotinas/", "ferramentas/", "bin/", "painel/")),
    ("areas", ("areas/", "projetos/")),
)
LINK = re.compile(r"\[[^\]]*\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
WIKI = re.compile(r"\[\[([^\]|#]+)(?:[#|][^\]]*)?\]\]")


def camada(rel: str) -> str:
    for nome, prefixos in CAMADAS:
        for p in prefixos:
            if (p.endswith("/") and rel.startswith(p)) or rel == p:
                return nome
    return "outros"


def _entra(rel: str) -> bool:
    if rel.startswith("docs/superpowers/"):
        return False
    if rel.startswith("skills/"):
        partes = rel.split("/")
        return rel == "skills/README.md" or (len(partes) == 3 and partes[2] == "SKILL.md")
    return True


def paginas(raiz: Path) -> dict[str, Path]:
    return {rel: arq for rel, arq in arquivos_md(raiz) if _entra(rel)}


def _titulo(texto: str, rel: str) -> str:
    for ln in texto.splitlines():
        if ln.startswith("# "):
            return ln[2:].strip()
    return Path(rel).stem


def _alvo(origem: str, href: str) -> str | None:
    if re.match(r"^[a-z][a-z0-9+.-]*:", href, re.I) or href.startswith(("#", "/")):
        return None
    alvo = unquote(href.split("#")[0].split("?")[0])
    if not alvo:
        return None
    if alvo.endswith("/"):
        alvo += "README.md"
    junto = posixpath.normpath(posixpath.join(posixpath.dirname(origem), alvo))
    return None if junto.startswith("..") else junto


def _readme_acima(rel: str, nos: dict) -> str | None:
    """README.md da pasta mais próxima acima (o próprio README sobe um nível); na raiz, o INDICE.md."""
    if rel in ("INDICE.md",):
        return None
    pasta = posixpath.dirname(rel)
    if posixpath.basename(rel) == "README.md":
        pasta = posixpath.dirname(pasta) if pasta else None
        if pasta is None:
            return "INDICE.md" if "INDICE.md" in nos else None
    while pasta:
        candidato = f"{pasta}/README.md"
        if candidato in nos and candidato != rel:
            return candidato
        pasta = posixpath.dirname(pasta)
    return "INDICE.md" if "INDICE.md" in nos and rel != "INDICE.md" else None


def grafo(raiz: Path) -> dict:
    pags = paginas(raiz)
    por_nome: dict[str, str] = {}
    for rel in sorted(pags):
        por_nome.setdefault(Path(rel).stem.lower(), rel)
    nos, arestas, vistos = {}, [], set()
    textos = {}
    for rel, arq in pags.items():
        try:
            textos[rel] = arq.read_text(encoding="utf-8", errors="replace")
        except OSError:
            textos[rel] = ""
        nos[rel] = {"id": rel, "titulo": _titulo(textos[rel], rel), "camada": camada(rel), "grau": 0}
    for rel, texto in textos.items():
        alvos = [_alvo(rel, h) for h in LINK.findall(texto)]
        alvos += [por_nome.get(w.strip().lower()) for w in WIKI.findall(texto)]
        for alvo in alvos:
            if not alvo or alvo == rel or alvo not in nos or (rel, alvo) in vistos:
                continue
            vistos.add((rel, alvo))
            arestas.append({"de": rel, "para": alvo, "tipo": "link"})
            nos[rel]["grau"] += 1
            nos[alvo]["grau"] += 1
    for rel in nos:
        pai = _readme_acima(rel, nos)
        if pai and (rel, pai) not in vistos and (pai, rel) not in vistos:
            vistos.add((rel, pai))
            arestas.append({"de": rel, "para": pai, "tipo": "pasta"})
            nos[rel]["grau"] += 1
            nos[pai]["grau"] += 1
    return {"nos": sorted(nos.values(), key=lambda n: n["id"]), "arestas": arestas}


def assinatura(raiz: Path) -> str:
    pags = paginas(raiz)
    maior = max((a.stat().st_mtime for a in pags.values()), default=0)
    return f"{len(pags)}-{int(maior)}"


def pagina(raiz: Path, caminho: str) -> dict:
    raiz = Path(raiz).resolve()
    if not caminho or not caminho.endswith(".md") or caminho.startswith("/"):
        raise ValueError("caminho inválido")
    alvo = (raiz / caminho).resolve()
    if not alvo.is_relative_to(raiz) or not alvo.is_file():
        raise ValueError("página não encontrada")
    rel = alvo.relative_to(raiz).as_posix()
    if rel.split("/")[0] in (".git", ".cerebro", ".superpowers"):
        raise ValueError("página não encontrada")
    return {"caminho": rel, "markdown": alvo.read_text(encoding="utf-8", errors="replace")}
