"""Configuração do cérebro (`cerebro.json` na raiz), com padrões seguros.

Nada aqui é pessoal por padrão: nome da assistente, dono, áreas, repositório de
tarefas e servidor de agenda são preenchidos pelo dono (ou pela IA, na primeira conversa).
"""
import json
from pathlib import Path

PADRAO = {
    "assistente": {"nome": ""},
    "dono": {"nome": ""},
    "idioma": "pt-BR",
    "github": {"repositorio": ""},
    "areas": [],
    "agenda": {"servidor_mcp": "", "ferramenta": "search_events", "calendarios": []},
}


def ler(raiz: Path) -> dict:
    try:
        dados = json.loads((Path(raiz) / "cerebro.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        dados = {}
    if not isinstance(dados, dict):
        dados = {}
    cfg = {}
    for chave, padrao in PADRAO.items():
        valor = dados.get(chave, padrao)
        if isinstance(padrao, dict):
            valor = {**padrao, **(valor if isinstance(valor, dict) else {})}
        elif type(valor) is not type(padrao):
            valor = padrao
        cfg[chave] = valor
    cfg["areas"] = [{"id": str(a.get("id", "")), "nome": str(a.get("nome") or a.get("id", ""))}
                    for a in cfg["areas"] if isinstance(a, dict) and a.get("id")]
    return cfg


def nome_assistente(cfg: dict) -> str:
    return (cfg.get("assistente") or {}).get("nome", "").strip() or "Assistente"


def publico(cfg: dict) -> dict:
    """O que o navegador precisa saber (sem caminhos nem comandos)."""
    return {"assistente": nome_assistente(cfg), "dono": cfg["dono"].get("nome", ""),
            "idioma": cfg["idioma"], "repositorio": cfg["github"].get("repositorio", ""),
            "areas": cfg["areas"], "calendarios": cfg["agenda"].get("calendarios", []),
            "agenda_ligada": bool(cfg["agenda"].get("servidor_mcp"))}
