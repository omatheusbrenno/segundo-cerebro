"""Compara as skills autorais do repositório com as cópias que a conta claude.ai
sincroniza em ~/.claude/skills/synced/<org>/ e empacota skills para upload."""
import hashlib
import json
import zipfile
from pathlib import Path

IGNORAR = {"__pycache__", "registro", "work", "motor", "conta"}


def _arquivos_da_versao_conta(pasta: Path) -> dict[str, Path]:
    variante = pasta / "conta" / "SKILL.md"
    if variante.exists():
        return {"SKILL.md": variante}
    arquivos = {}
    for arq in sorted(pasta.rglob("*")):
        rel = arq.relative_to(pasta)
        if arq.is_file() and not (set(rel.parts) & IGNORAR) and arq.suffix != ".pyc":
            arquivos[rel.as_posix()] = arq
    return arquivos


def _hash(arquivos: dict[str, Path]) -> str:
    h = hashlib.sha256()
    for rel in sorted(arquivos):
        h.update(rel.encode() + b"\0" + arquivos[rel].read_bytes() + b"\0")
    return h.hexdigest()


def hash_skill(pasta: Path) -> str:
    return _hash(_arquivos_da_versao_conta(pasta))


def _hash_conta(pasta: Path) -> str:
    return _hash({a.relative_to(pasta).as_posix(): a for a in sorted(pasta.rglob("*"))
                  if a.is_file() and "__pycache__" not in a.parts})


def comparar_conta(raiz: Path, home: Path) -> list[dict]:
    repo = {p.parent.name: p.parent for p in (raiz / "skills").glob("*/SKILL.md")}
    resultado = []
    for org in sorted(p for p in (home / ".claude" / "skills" / "synced").glob("*") if p.is_dir()):
        manifesto = org / "manifest.json"
        fontes = {s["name"]: s.get("source") for s in json.loads(manifesto.read_text()).get("skills", [])} \
            if manifesto.exists() else {}
        autorais = {n for n, f in fontes.items() if f == "plugin"}
        for nome in sorted(autorais | set(repo)):
            if nome not in fontes:
                estado = "so-no-repo"
            elif nome not in repo:
                estado = "so-na-conta"
            else:
                estado = "igual" if hash_skill(repo[nome]) == _hash_conta(org / nome) else "diferente"
            resultado.append({"skill": nome, "org": org.name, "estado": estado})
    return resultado


def relatar(raiz: Path, home: Path) -> list[str]:
    rotulo = lambda org: "_".join(parte[:8] for parte in org.split("_"))  # noqa: E731
    return [f"{r['skill']}: {r['estado']} na conta {rotulo(r['org'])}" for r in comparar_conta(raiz, home)
            if r["estado"] in ("diferente", "so-na-conta")]


def empacotar(raiz: Path, skill: str, destino: Path) -> Path:
    arquivos = _arquivos_da_versao_conta(raiz / "skills" / skill)
    destino.mkdir(parents=True, exist_ok=True)
    zip_path = destino / f"{skill}.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for rel, arq in arquivos.items():
            z.write(arq, f"{skill}/{rel}")
    return zip_path
