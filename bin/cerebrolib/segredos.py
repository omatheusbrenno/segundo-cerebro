"""Detecta segredos antes que entrem no git. Nunca devolve o valor encontrado."""
import re
import subprocess
from pathlib import Path

MAX_BYTES = 2 * 1024 * 1024
PADROES = [
    ("github-token", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{36}\b|\bgithub_pat_[A-Za-z0-9_]{60,}")),
    ("anthropic-key", re.compile(r"\bsk-ant-[A-Za-z0-9_-]{20,}")),
    ("aws-key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("chave-privada", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
]


def _sensivel(nome: str) -> bool:
    return nome == ".env" or nome.startswith(".env.") and not nome.endswith((".exemplo", ".example")) \
        or nome.endswith(".credentials.json")


def achar_segredos(arquivos: list[Path]) -> list[tuple[Path, int, str]]:
    achados = []
    for arq in arquivos:
        if not arq.is_file():
            continue
        if _sensivel(arq.name):
            achados.append((arq, 0, "arquivo-sensivel"))
            continue
        if arq.stat().st_size > MAX_BYTES:
            continue
        try:
            texto = arq.read_bytes().decode("utf-8")
        except UnicodeDecodeError:
            continue
        for n, linha in enumerate(texto.splitlines(), 1):
            for tipo, padrao in PADROES:
                if padrao.search(linha):
                    achados.append((arq, n, tipo))
    return achados


def arquivos_do_git(raiz: Path, staged: bool) -> list[Path]:
    cmd = ["git", "-C", str(raiz), "diff", "--cached", "--name-only", "--diff-filter=ACMR"] if staged \
        else ["git", "-C", str(raiz), "ls-files"]
    saida = subprocess.run(cmd, capture_output=True, text=True, check=True).stdout
    return [raiz / linha for linha in saida.splitlines() if linha]


def relatar(raiz: Path, achados) -> list[str]:
    return [f"{a.relative_to(raiz).as_posix()}:{n} {t}" for a, n, t in achados]
