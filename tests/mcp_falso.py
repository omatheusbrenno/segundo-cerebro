"""Servidor MCP stdio falso para testes do painel."""
import json
import os
import sys

if os.environ.get("MCP_FALSO_FALHA") == "1":
    sys.exit(1)

RESPOSTAS = {
    "list_calendars": {"calendars": [{"name": "Pessoal"}, {"name": "Família"}]},
    "search_events": {"events": [
        {"summary": "Culto", "start": "2026-11-25T19:00:00-03:00", "end": "2026-11-25T21:00:00-03:00",
         "calendar": "Pessoal"},
        {"summary": "Daily", "start": "2026-11-25T09:00:00-03:00", "end": "2026-11-25T09:15:00-03:00",
         "calendar": "Trabalho · Empresa", "location": "Teams"},
    ]},
}

for linha in sys.stdin:
    msg = json.loads(linha)
    if "id" not in msg:
        continue
    if msg["method"] == "initialize":
        res = {"protocolVersion": "2025-06-18", "capabilities": {}, "serverInfo": {"name": "falso"}}
    elif msg["method"] == "tools/call":
        nome = msg["params"]["name"]
        if nome == "quebra":
            res = {"isError": True, "content": [{"type": "text", "text": "autenticação falhou"}]}
        else:
            res = {"content": [{"type": "text", "text": json.dumps(RESPOSTAS[nome])}]}
    else:
        res = {}
    print(json.dumps({"jsonrpc": "2.0", "id": msg["id"], "result": res}), flush=True)
