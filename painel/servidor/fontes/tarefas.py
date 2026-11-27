"""Tarefas = issues abertas do repositório do cérebro no GitHub (`github.repositorio` em cerebro.json), via `gh`."""
import json
import subprocess

from servidor.fontes import ErroFonte

TIPOS = ("tarefa", "ideia", "decisao", "capacidade", "bug")


def _repo(repo: str) -> str:
    if not repo:
        raise ErroFonte("Tarefas indisponíveis: defina github.repositorio em cerebro.json")
    return repo


def _gh(rodar, argv: list[str]) -> str:
    try:
        r = rodar(argv, capture_output=True, text=True, timeout=15)
    except FileNotFoundError:
        raise ErroFonte("GitHub indisponível: comando gh não encontrado") from None
    except subprocess.TimeoutExpired:
        raise ErroFonte("GitHub indisponível: tempo esgotado") from None
    if r.returncode != 0:
        motivo = (r.stderr or "").strip().splitlines()[-1:] or ["erro desconhecido"]
        raise ErroFonte(f"GitHub indisponível: {motivo[0][:120]}")
    return r.stdout


def _prefixo(labels: list[str], prefixo: str):
    for lab in labels:
        if lab.startswith(prefixo):
            return lab[len(prefixo):]
    return None


def listar(repo: str, rodar=subprocess.run) -> list[dict]:
    saida = _gh(rodar, ["gh", "issue", "list", "-R", _repo(repo), "--state", "open", "--limit", "100",
                        "--json", "number,title,labels,url,updatedAt"])
    try:
        issues = json.loads(saida or "[]")
    except ValueError:
        raise ErroFonte("GitHub indisponível: resposta inesperada do gh") from None
    itens = []
    for i in issues:
        labels = [lab["name"] for lab in i.get("labels", [])]
        itens.append({"numero": i["number"], "titulo": i["title"], "url": i.get("url", ""),
                      "area": _prefixo(labels, "area:"), "tipo": _prefixo(labels, "tipo:"),
                      "labels": labels, "atualizada": i.get("updatedAt", "")})
    itens.sort(key=lambda t: t["atualizada"], reverse=True)
    itens.sort(key=lambda t: t["tipo"] != "bug")  # estável: bugs primeiro
    return itens


def lembretes(itens: list[dict], limite: int = 5) -> tuple[list[dict], int]:
    """Só o que é dele e crítico (tipo:tarefa), no máximo `limite`; devolve também quantos sobraram."""
    so = [t for t in itens if t.get("tipo") == "tarefa"]
    return so[:limite], max(0, len(so) - limite)


def criar(repo: str, titulo: str, area: str | None, tipo: str = "tarefa", areas=(), rodar=subprocess.run) -> dict:
    titulo = (titulo or "").strip()
    if not titulo:
        raise ValueError("o título não pode ficar vazio")
    if len(titulo) > 256:
        raise ValueError("título longo demais (máximo 256 caracteres)")
    if area and area not in areas:
        raise ValueError(f"área desconhecida: {area}")
    if tipo not in TIPOS:
        raise ValueError(f"tipo desconhecido: {tipo}")
    argv = ["gh", "issue", "create", "-R", _repo(repo), "--title", titulo, "--body", "Criada pelo painel.",
            "--label", f"tipo:{tipo}", "--label", "origem:painel"]
    if area:
        argv += ["--label", f"area:{area}"]
    saida = _gh(rodar, argv)
    return {"url": saida.strip().splitlines()[-1] if saida.strip() else ""}


def concluir(repo: str, numero: int, rodar=subprocess.run) -> None:
    _gh(rodar, ["gh", "issue", "close", str(int(numero)), "-R", _repo(repo), "--reason", "completed"])
