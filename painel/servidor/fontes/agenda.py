"""Agenda via qualquer servidor MCP de calendário configurado no Claude Code (só leitura).

O nome do servidor e da ferramenta vêm de `agenda` em cerebro.json.
"""
import datetime
import json
import os
from pathlib import Path
from typing import Callable

from servidor.fontes import ErroFonte
from servidor.mcp_cliente import ErroMCP, chamar_ferramenta


def config_mcp(servidor: str, home: Path | None = None) -> tuple[list[str], dict]:
    if not servidor:
        raise ErroFonte("Agenda não configurada: defina agenda.servidor_mcp em cerebro.json")
    home = home or Path.home()
    try:
        conf = json.loads((home / ".claude.json").read_text(encoding="utf-8"))
        srv = conf["mcpServers"][servidor]
    except (OSError, ValueError, KeyError, TypeError):
        raise ErroFonte(f"Agenda indisponível: servidor MCP '{servidor}' não encontrado no Claude Code") from None
    proprio = {k: str(v) for k, v in (srv.get("env") or {}).items()}
    for valor in proprio.values():
        if valor.startswith("file://") and not Path(valor[len("file://"):]).is_file():
            raise ErroFonte(f"Agenda indisponível: falta um arquivo de credencial do servidor '{servidor}'")
    env = {**os.environ, **proprio}
    return [srv["command"], *srv.get("args", [])], env


def chamador(servidor: str) -> Callable:
    def _chamar_real(ferramenta: str, argumentos: dict):
        cmd, env = config_mcp(servidor)
        return chamar_ferramenta(cmd, ferramenta, argumentos, env=env)
    return _chamar_real


def _lista(dados, *chaves) -> list:
    if isinstance(dados, list):
        return dados
    if isinstance(dados, dict):
        for k in chaves:
            if isinstance(dados.get(k), list):
                return dados[k]
    return []


def _primeiro(d: dict, *chaves, padrao=None):
    for k in chaves:
        v = d.get(k)
        if v not in (None, ""):
            return v
    return padrao


def _texto_data(v) -> str:
    if isinstance(v, dict):  # ex.: {"dateTime": ...} ou {"date": ...}
        v = _primeiro(v, "dateTime", "date", "value", padrao="")
    return str(v or "")


def _normalizar(e: dict) -> dict:
    inicio = _texto_data(_primeiro(e, "start", "startDate", "dtstart", padrao=""))
    fim = _texto_data(_primeiro(e, "end", "endDate", "dtend", padrao=""))
    dia_inteiro = bool(_primeiro(e, "allDay", "all_day", "isAllDay", padrao=False)) or (len(inicio) == 10)
    cal = _primeiro(e, "calendar", "calendarName", "calendar_name", padrao="")
    if isinstance(cal, dict):
        cal = _primeiro(cal, "name", "displayName", padrao="")
    return {
        "titulo": _primeiro(e, "summary", "title", padrao="(sem título)"),
        "inicio": inicio,
        "fim": fim,
        "dia_inteiro": dia_inteiro,
        "calendario": cal,
        "local": _primeiro(e, "location", padrao=""),
    }


def _chamar(chamar: Callable, ferramenta: str, argumentos: dict):
    try:
        return chamar(ferramenta, argumentos)
    except ErroMCP as e:
        raise ErroFonte(f"Agenda indisponível: {str(e)[:120]}") from None


def eventos(inicio: datetime.date, fim: datetime.date, chamar: Callable, ferramenta: str = "search_events") -> list[dict]:
    dados = _chamar(chamar, ferramenta, {"start": f"{inicio.isoformat()}T00:00:00",
                                              "end": f"{fim.isoformat()}T23:59:59"})
    itens = [_normalizar(e) for e in _lista(dados, "events", "items", "results") if isinstance(e, dict)]
    return sorted(itens, key=lambda e: e["inicio"])


def calendarios(chamar: Callable) -> list[str]:
    dados = _chamar(chamar, "list_calendars", {})
    nomes = []
    for c in _lista(dados, "calendars", "items"):
        if isinstance(c, dict):
            nomes.append(_primeiro(c, "name", "displayName", padrao=""))
        elif isinstance(c, str):
            nomes.append(c)
    return [n for n in nomes if n]
