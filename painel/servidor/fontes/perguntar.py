"""Perguntar à assistente: `claude -p` local no diretório do cérebro, com a resposta em partes."""
import json
import subprocess
import threading
from pathlib import Path
from typing import Iterator

LIMITE = 4000


def validar(pergunta: str) -> str:
    p = (pergunta or "").strip()
    if not p:
        raise ValueError("escreva uma pergunta")
    if len(p) > LIMITE:
        raise ValueError(f"pergunta longa demais (máximo {LIMITE} caracteres)")
    return p


def perguntar(pergunta: str, raiz: Path, popen=subprocess.Popen, timeout: float = 300) -> Iterator[str | None]:
    """Emite os textos da resposta; emite None a cada linha sem texto (batida para o servidor
    perceber quando o navegador desistiu e encerrar o processo)."""
    argv = ["claude", "-p", "--output-format", "stream-json", "--verbose"]  # pergunta vai pelo stdin
    try:
        proc = popen(argv, cwd=raiz, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                     stderr=subprocess.DEVNULL, text=True)
    except FileNotFoundError:
        yield "Não encontrei o `claude` neste computador."
        return
    try:
        proc.stdin.write(pergunta)
        proc.stdin.close()
    except OSError:
        pass
    relogio = threading.Timer(timeout, proc.kill)
    relogio.start()
    emitiu, final = False, None
    try:
        for linha in proc.stdout:
            try:
                msg = json.loads(linha)
            except ValueError:
                continue
            textos = []
            if msg.get("type") == "assistant":
                textos = [b["text"] for b in (msg.get("message") or {}).get("content", [])
                          if b.get("type") == "text" and b.get("text")]
            elif msg.get("type") == "result":
                final = msg.get("result")
            for texto in textos:
                emitiu = True
                yield texto
            if not textos:
                yield None
        if not emitiu and final:
            yield final
    finally:
        relogio.cancel()
        proc.kill()  # inofensivo se já terminou; encerra se o navegador desistiu
        try:
            proc.wait(timeout=2)
        except subprocess.TimeoutExpired:
            pass
