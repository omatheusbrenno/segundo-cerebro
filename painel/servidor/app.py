"""Servidor HTTP do painel do cérebro (127.0.0.1:47800, só stdlib).

No Linux pode ser ativado pelo socket do systemd do usuário; em qualquer sistema
roda direto (`cerebro painel`). Encerra sozinho após `ocioso`
segundos sem requisições. Só aceita Host de loopback e POST com Origin igual.
"""
import argparse
import json
import mimetypes
import os
import re
import socket
import sys
import threading
import time
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Callable, Iterator
from urllib.parse import parse_qsl, unquote, urlsplit

AQUI = Path(__file__).resolve().parent
WEB = (AQUI.parent / "web").resolve()
LIMITE_CORPO = 1_000_000


@dataclass
class Resposta:
    status: int
    tipo: str
    corpo: bytes | Iterator[bytes]
    cabecalhos: dict = field(default_factory=dict)


@dataclass
class Ctx:
    raiz: Path
    fontes: dict
    query: dict
    corpo: dict
    params: dict
    servidor: Any = None


ROTAS: list[tuple[str, re.Pattern, Callable[[Ctx], Resposta]]] = []


def rota(metodo: str, padrao: str):
    rx = re.compile("^" + re.sub(r"\{(\w+)\}", r"(?P<\1>\\d+)", padrao) + "$")

    def deco(fn):
        ROTAS.append((metodo, rx, fn))
        return fn
    return deco


def json_resp(dados, status: int = 200) -> Resposta:
    return Resposta(status, "application/json; charset=utf-8",
                    json.dumps(dados, ensure_ascii=False).encode("utf-8"))


def erro(status: int, mensagem: str) -> Resposta:
    return json_resp({"erro": mensagem}, status)


@rota("GET", "/api/saude")
def _saude(ctx: Ctx) -> Resposta:
    return json_resp({"app": "cerebro-painel", "versao": 1})


mimetypes.add_type("text/javascript", ".js")
mimetypes.add_type("text/javascript", ".mjs")
mimetypes.add_type("font/woff2", ".woff2")
CSP = ("default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; "
       "connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'")


def _estatico(caminho: str) -> Resposta:
    rel = "index.html" if caminho == "/" else unquote(caminho[len("/static/"):])
    alvo = (WEB / rel).resolve()
    if not alvo.is_relative_to(WEB) or not alvo.is_file():
        return erro(404, "não encontrado")
    tipo = mimetypes.guess_type(alvo.name)[0] or "application/octet-stream"
    if tipo.startswith("text/") or tipo == "application/json":
        tipo += "; charset=utf-8"
    cab = {"Cache-Control": "no-cache"}
    if alvo.suffix == ".html":
        cab["Content-Security-Policy"] = CSP
    return Resposta(200, tipo, alvo.read_bytes(), cab)


class Handler(BaseHTTPRequestHandler):
    server_version = "CerebroPainel/1"

    def log_message(self, *args):  # silencioso
        pass

    def do_GET(self):
        self._tratar("GET")

    def do_POST(self):
        self._tratar("POST")

    def _tratar(self, metodo: str) -> None:
        srv = self.server
        srv.tocar(+1)
        try:
            self._enviar(self._resolver(metodo))
        finally:
            srv.tocar(-1)

    def _resolver(self, metodo: str) -> Resposta:
        srv = self.server
        host = self.headers.get("Host", "")
        if host not in srv.hosts:
            return erro(403, "host não permitido")
        if metodo == "POST" and self.headers.get("Origin") != f"http://{host}":
            return erro(403, "origem não permitida")
        url = urlsplit(self.path)
        if metodo == "GET" and (url.path == "/" or url.path.startswith("/static/")):
            return _estatico(url.path)
        corpo: dict = {}
        if metodo == "POST":
            n = int(self.headers.get("Content-Length") or 0)
            if n > LIMITE_CORPO:
                return erro(413, "corpo grande demais")
            if n:
                try:
                    corpo = json.loads(self.rfile.read(n) or b"{}")
                except ValueError:
                    return erro(400, "JSON inválido")
                if not isinstance(corpo, dict):
                    return erro(400, "JSON inválido")
        existe = False
        for m, rx, fn in ROTAS:
            achou = rx.match(url.path)
            if not achou:
                continue
            existe = True
            if m != metodo:
                continue
            ctx = Ctx(srv.raiz, srv.fontes, dict(parse_qsl(url.query)), corpo,
                      achou.groupdict(), srv)
            try:
                return fn(ctx)
            except ValueError as e:
                return erro(400, str(e) or "pedido inválido")
            except Exception as e:  # nunca 500 com traceback para o navegador
                print(f"painel: erro em {url.path}: {e!r}", file=sys.stderr)
                return erro(500, "erro interno do painel")
        return erro(405 if existe else 404, "rota não encontrada" if not existe else "método não permitido")

    def _enviar(self, r: Resposta) -> None:
        try:
            self.send_response(r.status)
            self.send_header("Content-Type", r.tipo)
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            for k, v in r.cabecalhos.items():
                self.send_header(k, v)
            if isinstance(r.corpo, (bytes, bytearray)):
                self.send_header("Content-Length", str(len(r.corpo)))
                self.end_headers()
                self.wfile.write(r.corpo)
                return
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            for pedaco in r.corpo:
                self.wfile.write(pedaco)
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError):
            pass
        finally:
            fechar = getattr(r.corpo, "close", None)
            if fechar and not isinstance(r.corpo, (bytes, bytearray)):
                fechar()


class Servidor(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, sock: socket.socket, raiz: Path, porta: int, ocioso: float, fontes: dict | None):
        super().__init__(sock.getsockname()[:2], Handler, bind_and_activate=False)
        self.socket.close()
        self.socket = sock
        self.raiz = Path(raiz)
        self.porta = porta
        self.ocioso = ocioso
        self.fontes = fontes or {}
        self.hosts = {f"127.0.0.1:{porta}", f"localhost:{porta}"}
        self._trava = threading.Lock()
        self._ativos = 0
        self._ultimo = time.monotonic()
        self.dados: dict = {}  # estado compartilhado das rotas (cache etc.)
        threading.Thread(target=self._vigiar, daemon=True).start()

    def tocar(self, delta: int) -> None:
        with self._trava:
            self._ativos += delta
            self._ultimo = time.monotonic()

    def _vigiar(self) -> None:
        passo = max(0.1, min(5.0, self.ocioso / 4))
        while True:
            time.sleep(passo)
            with self._trava:
                parado = self._ativos == 0 and time.monotonic() - self._ultimo > self.ocioso
            if parado:
                self.shutdown()
                return


def criar_servidor(raiz: Path, sock: socket.socket | None = None, porta: int = 47800,
                   ocioso: float = 900, fontes: dict | None = None) -> Servidor:
    if sock is None:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind(("127.0.0.1", porta))
        sock.listen(64)
    return Servidor(sock, raiz, porta, ocioso, fontes)


def _socket_do_systemd() -> socket.socket | None:
    if os.environ.get("LISTEN_FDS") == "1" and os.environ.get("LISTEN_PID") == str(os.getpid()):
        return socket.socket(fileno=3)
    return None


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="cerebro-painel")
    p.add_argument("--raiz", type=Path, default=AQUI.parent.parent)
    p.add_argument("--porta", type=int, default=47800)
    p.add_argument("--ocioso", type=float, default=900)
    a = p.parse_args(argv)
    srv = criar_servidor(a.raiz.resolve(), _socket_do_systemd(), a.porta, a.ocioso)
    srv.serve_forever()
    srv.server_close()
    return 0


if __name__ == "__main__":
    sys.path.insert(0, str(AQUI.parent))
    from servidor import app as _app  # registra rotas num único módulo
    sys.exit(_app.main())


from servidor import rotas  # noqa: E402,F401  (registra as rotas)
