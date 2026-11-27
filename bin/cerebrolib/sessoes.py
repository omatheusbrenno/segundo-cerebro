"""Resumo barato das sessões do Claude Code de um dia, para a ingestão diária.

Lê ~/.claude/projects/*/*.jsonl e devolve só os pedidos do dono (truncados) e a
última resposta de cada sessão — nunca a transcrição inteira.
"""
import json
from datetime import date, datetime
from pathlib import Path

MAX_TEXTO = 300
MAX_RESPOSTA = 500
MAX_PEDIDOS = 8
PROJETOS_INTERNOS: tuple[str, ...] = ()  # sufixos de projetos a ignorar
PREFIXOS_SISTEMA = ("<command-", "<local-command", "<system-reminder", "<bash-", "Caveat:")


def _texto(conteudo) -> str:
    if isinstance(conteudo, str):
        return conteudo.strip()
    if isinstance(conteudo, list):
        return " ".join(b.get("text", "") for b in conteudo if isinstance(b, dict) and b.get("type") == "text").strip()
    return ""


def _dia_local(carimbo: str):
    try:
        return datetime.fromisoformat(carimbo.replace("Z", "+00:00")).astimezone().date()
    except (ValueError, AttributeError):
        return None


def _cortar(texto: str, limite: int) -> str:
    texto = " ".join(texto.split())
    return texto if len(texto) <= limite else texto[:limite] + "…"


def resumo_do_dia(home: Path, dia: date) -> list[dict]:
    resultado = []
    for arq in sorted((home / ".claude" / "projects").glob("*/*.jsonl")):
        if PROJETOS_INTERNOS and arq.parent.name.endswith(PROJETOS_INTERNOS):
            continue
        pedidos, ultima = [], ""
        for bruta in arq.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                d = json.loads(bruta)
            except json.JSONDecodeError:
                continue
            if d.get("isSidechain") or d.get("type") not in ("user", "assistant"):
                continue
            if _dia_local(d.get("timestamp", "")) != dia:
                continue
            texto = _texto(d.get("message", {}).get("content"))
            if not texto or texto.startswith(PREFIXOS_SISTEMA):
                continue
            if d["type"] == "user":
                if len(pedidos) < MAX_PEDIDOS:
                    pedidos.append(_cortar(texto, MAX_TEXTO))
            else:
                ultima = texto
        if pedidos:
            resultado.append({"projeto": arq.parent.name, "sessao": arq.stem,
                              "pedidos": pedidos, "ultima_resposta": _cortar(ultima, MAX_RESPOSTA)})
    return resultado


def em_markdown(resumo: list[dict]) -> str:
    linhas = []
    for s in resumo:
        linhas.append(f"### {s['projeto']} ({s['sessao'][:8]})")
        linhas += [f"- pediu: {p}" for p in s["pedidos"]]
        if s["ultima_resposta"]:
            linhas.append(f"- última resposta: {s['ultima_resposta']}")
        linhas.append("")
    return "\n".join(linhas) or "(nenhuma sessão neste dia)"
