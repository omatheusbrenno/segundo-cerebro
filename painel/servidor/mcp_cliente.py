"""Cliente MCP mínimo (stdio, JSON-RPC por linha) para chamar uma ferramenta."""
import json
import subprocess
import threading
from typing import Any


class ErroMCP(Exception):
    pass


def _ler_resposta(proc: subprocess.Popen, ident: int) -> dict:
    for linha in proc.stdout:
        linha = linha.strip()
        if not linha:
            continue
        try:
            msg = json.loads(linha)
        except ValueError:
            continue
        if msg.get("id") == ident:
            if "error" in msg:
                raise ErroMCP(str(msg["error"].get("message", msg["error"])))
            return msg.get("result") or {}
    raise ErroMCP(f"servidor encerrou (código {proc.wait()})")


def _enviar(proc: subprocess.Popen, msg: dict) -> None:
    proc.stdin.write(json.dumps(msg) + "\n")
    proc.stdin.flush()


def chamar_ferramenta(comando: list[str], ferramenta: str, argumentos: dict,
                      env: dict | None = None, timeout: float = 20) -> Any:
    try:
        proc = subprocess.Popen(comando, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL, text=True, env=env)
    except OSError as e:
        raise ErroMCP(f"não consegui iniciar {comando[0]}: {e.strerror}") from e
    estourou = threading.Event()

    def _matar():
        estourou.set()
        proc.kill()
    relogio = threading.Timer(timeout, _matar)
    relogio.start()
    try:
        _enviar(proc, {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
            "protocolVersion": "2025-06-18", "capabilities": {},
            "clientInfo": {"name": "cerebro-painel", "version": "1"}}})
        _ler_resposta(proc, 1)
        _enviar(proc, {"jsonrpc": "2.0", "method": "notifications/initialized"})
        _enviar(proc, {"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                       "params": {"name": ferramenta, "arguments": argumentos}})
        res = _ler_resposta(proc, 2)
    except (BrokenPipeError, OSError, ErroMCP) as e:
        if estourou.is_set():
            raise ErroMCP("tempo esgotado") from e
        if isinstance(e, ErroMCP):
            raise
        raise ErroMCP(f"servidor encerrou (código {proc.poll()})") from e
    finally:
        relogio.cancel()
        try:
            proc.stdin.close()
        except OSError:
            pass
        try:
            proc.wait(timeout=2)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
        proc.stdout.close()
    textos = [c.get("text", "") for c in res.get("content", []) if c.get("type") == "text"]
    if res.get("isError"):
        raise ErroMCP((textos[0] if textos else "erro na ferramenta")[:200])
    if "structuredContent" in res:
        return res["structuredContent"]
    if not textos:
        return None
    try:
        return json.loads(textos[0])
    except ValueError:
        return textos[0]
