"""`cerebro painel`: abrir, ver estado, parar e ligar/desligar o abrir no login."""
import http.client
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path

from cerebrolib import instalar

URL = "http://127.0.0.1:47800/"


def estado(abrir_url=urllib.request.urlopen) -> str:
    try:
        with abrir_url(URL + "api/saude", timeout=5) as r:
            corpo = r.read()
    except urllib.error.HTTPError:
        return "porta-ocupada"  # respondeu HTTP, mas não é o painel
    except http.client.HTTPException:
        return "porta-ocupada"  # algo que nem fala HTTP
    except (urllib.error.URLError, OSError):
        return "parado"
    try:
        return "ativo" if json.loads(corpo).get("app") == "cerebro-painel" else "porta-ocupada"
    except (ValueError, AttributeError):
        return "porta-ocupada"


def _systemd() -> bool:
    return instalar.LINUX and bool(shutil.which("systemctl"))


def subir_servidor(raiz: Path) -> subprocess.Popen:
    """Sobe o servidor em segundo plano (qualquer sistema). Ele encerra sozinho após 15 min parado."""
    argv = [sys.executable, "-I", str(raiz / "painel" / "servidor" / "app.py"), "--raiz", str(raiz)]
    extra = {"creationflags": subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP} \
        if os.name == "nt" else {"start_new_session": True}
    return subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL, **extra)


def autoabrir(home: Path, ligado: bool, raiz: Path) -> str:
    if not instalar.LINUX:
        return "abrir no login só é configurado automaticamente no Linux; use `cerebro painel`"
    marca = home / ".config" / "cerebro" / "sem-autoabrir"
    auto = home / ".config" / "autostart" / "cerebro.desktop"
    if ligado:
        marca.unlink(missing_ok=True)
        instalar.escrever_painel(auto, instalar.desktop_painel(raiz, True), [], "abrir no login")
        return "o painel vai abrir sozinho no login"
    marca.parent.mkdir(parents=True, exist_ok=True)
    marca.touch()
    auto.unlink(missing_ok=True)
    return "o painel não abre mais sozinho no login (continua em `cerebro painel` e no menu)"


def executar(acao: str, home: Path, raiz: Path, abrir=webbrowser.open, esperar: float = 6) -> int:
    if acao == "estado":
        print({"ativo": "ativo em " + URL, "parado": "parado (abre com `cerebro painel`)",
               "porta-ocupada": "porta 47800 ocupada por outro programa"}[estado()])
        return 0
    if acao == "parar":
        if _systemd():
            subprocess.run(["systemctl", "--user", "stop", "cerebro-painel.service"], capture_output=True)
        print("painel parado ou parando (ele também encerra sozinho após 15 min sem uso)")
        return 0
    st = estado()
    if st == "porta-ocupada":
        print("porta 47800 ocupada por outro programa; o painel não foi aberto")
        return 1
    if st == "parado":
        subir_servidor(raiz)
        limite = time.monotonic() + esperar
        while time.monotonic() < limite and estado() != "ativo":
            time.sleep(0.2)
        if estado() != "ativo":
            print("o painel não respondeu; rode `cerebro instalar` e tente de novo")
            return 1
    abrir(URL)
    print("painel aberto em " + URL)
    return 0
