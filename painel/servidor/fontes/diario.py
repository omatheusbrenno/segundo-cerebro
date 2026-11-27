"""Diário: memoria/diario/AAAA/AAAA-MM-DD.md, com a seção ## Briefing da rotina das 7h."""
import datetime
import re
from pathlib import Path

PADRAO = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _arquivo(raiz: Path, dia: datetime.date) -> Path:
    return Path(raiz) / "memoria" / "diario" / f"{dia:%Y}" / f"{dia.isoformat()}.md"


def _secao(texto: str, titulo: str) -> str | None:
    linhas, dentro, achou = [], False, False
    for linha in texto.splitlines():
        if linha.startswith("## "):
            if dentro:
                break
            dentro = linha[3:].strip().lower() == titulo.lower()
            achou = achou or dentro
            continue
        if dentro:
            linhas.append(linha)
    return "\n".join(linhas).strip() if achou else None


def do_dia(raiz: Path, dia: datetime.date) -> dict:
    arq = _arquivo(raiz, dia)
    if not arq.is_file():
        return {"data": dia.isoformat(), "markdown": None, "briefing": None}
    texto = arq.read_text(encoding="utf-8", errors="replace")
    return {"data": dia.isoformat(), "markdown": texto, "briefing": _secao(texto, "Briefing")}


def datas(raiz: Path) -> list[str]:
    base = Path(raiz) / "memoria" / "diario"
    if not base.is_dir():
        return []
    return sorted((a.stem for a in base.glob("*/*.md") if PADRAO.match(a.stem)), reverse=True)
