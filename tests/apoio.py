import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "bin"))
sys.path.insert(0, str(RAIZ / "painel"))


def repo_falso(arquivos: dict) -> Path:
    """Cria um diretório temporário com os arquivos {caminho: conteúdo}."""
    base = Path(tempfile.mkdtemp(prefix="cerebro-teste-"))
    for caminho, conteudo in arquivos.items():
        alvo = base / caminho
        alvo.parent.mkdir(parents=True, exist_ok=True)
        alvo.write_text(conteudo, encoding="utf-8")
    return base


def repo_valido(**extra) -> Path:
    arquivos = {
        "AGENTS.md": "# Cérebro\n",
        "INDICE.md": "- [areas](areas/) — áreas\n- [skills](skills/) — skills\n",
        "areas/README.md": "x",
        "skills/x/SKILL.md": "x",
    }
    arquivos.update(extra)
    return repo_falso(arquivos)


def servidor_painel(raiz=None, ocioso=900, fontes=None):
    """Sobe o painel numa porta efêmera numa thread. Devolve (servidor, porta, thread)."""
    import socket
    import threading
    from servidor import app
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    sock.listen(16)
    porta = sock.getsockname()[1]
    srv = app.criar_servidor(raiz or RAIZ, sock=sock, porta=porta, ocioso=ocioso, fontes=fontes)
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    return srv, porta, th


def pedir(porta, caminho, metodo="GET", corpo=None, host=None, origin=None):
    """Faz uma requisição crua e devolve (status, headers, bytes)."""
    import http.client
    import json
    c = http.client.HTTPConnection("127.0.0.1", porta, timeout=10)
    h = {"Host": host or f"127.0.0.1:{porta}"}
    if origin:
        h["Origin"] = origin
    dados = None
    if corpo is not None:
        dados = json.dumps(corpo).encode()
        h["Content-Type"] = "application/json"
    c.request(metodo, caminho, body=dados, headers=h)
    r = c.getresponse()
    return r.status, dict(r.getheaders()), r.read()
