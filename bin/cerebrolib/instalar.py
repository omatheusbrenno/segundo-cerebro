"""Instala o cérebro numa máquina: links das skills, memória, núcleo global e hooks.

Funciona em Linux, macOS e Windows. Idempotente: rodar de novo não duplica nada.
Nunca apaga: o que estiver no caminho vai para ~/.claude/skills/.backup-AAAAMMDD/.
"""
import datetime
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

NUCLEO_INICIO = "<!-- cerebro:inicio -->"
NUCLEO_FIM = "<!-- cerebro:fim -->"
EVENTOS = ("SessionStart", "Stop", "SessionEnd")
MARCA_HOOK = "sincronizar --evento"
WINDOWS = os.name == "nt"
LINUX = sys.platform.startswith("linux")


def slug_projeto(caminho: Path) -> str:
    return str(caminho).replace("\\", "-").replace("/", "-").replace(":", "-").replace(".", "-")


def ler_config(raiz: Path) -> dict:
    try:
        dados = json.loads((raiz / "cerebro.json").read_text(encoding="utf-8"))
        return dados if isinstance(dados, dict) else {}
    except (OSError, ValueError):
        return {}


def nomes(raiz: Path) -> tuple[str, str]:
    cfg = ler_config(raiz)
    assistente = ((cfg.get("assistente") or {}).get("nome") or "").strip()
    dono = ((cfg.get("dono") or {}).get("nome") or "").strip()
    return assistente or "a assistente (ainda sem nome)", dono or "o dono deste cérebro"


def comando_cli(raiz: Path) -> str:
    """Linha de comando que chama a CLI, para hooks e pre-commit (bash/sh em todo sistema)."""
    if WINDOWS:
        py = Path(sys.executable).as_posix()
        return f'"{py}" -I "{raiz.as_posix()}/bin/cerebrolib/cli.py"'
    return f'"{raiz}/bin/cerebro"'


def _e_link(p: Path) -> bool:
    return p.is_symlink() or (hasattr(p, "is_junction") and p.is_junction())


def _remover_link(p: Path) -> None:
    if hasattr(p, "is_junction") and p.is_junction():
        os.rmdir(p)
    else:
        p.unlink()


def _criar_link(link: Path, alvo: Path) -> None:
    try:
        link.symlink_to(alvo, target_is_directory=alvo.is_dir())
    except OSError:
        # Windows sem modo desenvolvedor: junction para pastas não exige privilégio
        if WINDOWS and alvo.is_dir():
            subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(alvo)], capture_output=True, check=True)
        else:
            raise


def _backup(alvo: Path, pasta_skills: Path) -> Path:
    destino = pasta_skills / f".backup-{datetime.date.today():%Y%m%d}" / alvo.name
    n = 1
    while destino.exists():
        n += 1
        destino = destino.with_name(f"{alvo.name}.{n}")
    destino.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(alvo), str(destino))
    return destino


def _ligar(link: Path, alvo: Path, pasta_backup: Path, rel: list[str], nome: str) -> None:
    if _e_link(link):
        try:
            mesmo = link.resolve() == alvo.resolve()
        except OSError:
            mesmo = False
        if mesmo:
            rel.append(f"já instalado: {nome}")
            return
        _remover_link(link)
        rel.append(f"link corrigido: {nome}")
    elif link.exists():
        rel.append(f"{nome}: pasta existente movida para backup em {_backup(link, pasta_backup)}")
    else:
        rel.append(f"instalado: {nome}")
    link.parent.mkdir(parents=True, exist_ok=True)
    _criar_link(link, alvo)


def _skills(raiz: Path, home: Path, rel: list[str]) -> None:
    pasta = home / ".claude" / "skills"
    for skill in sorted((raiz / "skills").glob("*/SKILL.md")):
        _ligar(pasta / skill.parent.name, skill.parent, pasta, rel, f"skill {skill.parent.name}")


def _memoria(raiz: Path, home: Path, rel: list[str]) -> None:
    destino = raiz / "memoria" / "claude"
    destino.mkdir(parents=True, exist_ok=True)
    mem = home / ".claude" / "projects" / slug_projeto(raiz) / "memory"
    if mem.is_dir() and not _e_link(mem):
        for item in mem.iterdir():
            if not (destino / item.name).exists():
                shutil.move(str(item), str(destino / item.name))
        if not any(mem.iterdir()):
            mem.rmdir()
    _ligar(mem, destino, home / ".claude" / "skills", rel, "memória do Claude Code")


def _comando(raiz: Path, home: Path, rel: list[str]) -> None:
    """Põe `cerebro` no PATH via ~/.local/bin/cerebro -> <raiz>/bin/cerebro (Linux e macOS)."""
    if WINDOWS:
        rel.append(f"comando cerebro: no Windows use {raiz / 'bin' / 'cerebro.cmd'} "
                   f"(ou ponha {raiz / 'bin'} no PATH)")
        return
    link = home / ".local" / "bin" / "cerebro"
    if link.exists() and not link.is_symlink():
        rel.append(f"comando cerebro: {link} já existe e não é deste cérebro; não mexi")
        return
    _ligar(link, raiz / "bin" / "cerebro", link.parent, rel, "comando cerebro")


def montar_nucleo(raiz: Path) -> str:
    assistente, dono = nomes(raiz)
    texto = (raiz / "assistente" / "nucleo.md").read_text(encoding="utf-8").strip()
    return (texto.replace("{{raiz}}", raiz.as_posix()).replace("{{assistente}}", assistente)
            .replace("{{dono}}", dono))


def _nucleo(raiz: Path, home: Path, rel: list[str]) -> None:
    bloco = f"{NUCLEO_INICIO}\n{montar_nucleo(raiz)}\n{NUCLEO_FIM}"
    cm = home / ".claude" / "CLAUDE.md"
    texto = cm.read_text(encoding="utf-8") if cm.exists() else ""
    if NUCLEO_INICIO in texto and NUCLEO_FIM in texto:
        antes, resto = texto.split(NUCLEO_INICIO, 1)
        depois = resto.split(NUCLEO_FIM, 1)[1]
        novo = antes + bloco + depois
    else:
        novo = texto + ("\n" if texto and not texto.endswith("\n") else "") + ("\n" if texto else "") + bloco + "\n"
    cm.parent.mkdir(parents=True, exist_ok=True)
    if novo != texto:
        cm.write_text(novo, encoding="utf-8")
        rel.append("núcleo da assistente atualizado em ~/.claude/CLAUDE.md")
    else:
        rel.append("já instalado: núcleo da assistente")


def _e_nosso(comando: str) -> bool:
    return MARCA_HOOK in comando and "cerebro" in comando


def _hooks(raiz: Path, home: Path, rel: list[str]) -> None:
    st = home / ".claude" / "settings.json"
    cfg = json.loads(st.read_text(encoding="utf-8")) if st.exists() else {}
    hooks = cfg.setdefault("hooks", {})
    for evento in EVENTOS:
        grupos = [g for g in hooks.get(evento, [])
                  if not any(_e_nosso(h.get("command", "")) for h in g.get("hooks", []))]
        cmd = f"{comando_cli(raiz)} sincronizar --evento {evento}"
        grupos.append({"hooks": [{"type": "command", "command": cmd, "timeout": 30}]})
        hooks[evento] = grupos
    novo = json.dumps(cfg, indent=2, ensure_ascii=False) + "\n"
    st.parent.mkdir(parents=True, exist_ok=True)
    if not st.exists() or st.read_text(encoding="utf-8") != novo:
        if st.exists():
            shutil.copy2(st, st.with_name(f"settings.json.bak-{datetime.datetime.now():%Y%m%d-%H%M%S}"))
        temporario = st.with_name("settings.json.cerebro-tmp")
        temporario.write_text(novo, encoding="utf-8")
        os.replace(temporario, st)
        rel.append("hooks de sincronização gravados em ~/.claude/settings.json (backup ao lado)")
    else:
        rel.append("já instalado: hooks de sincronização")


PRE_COMMIT = """#!/bin/sh
# Instalado pelo cérebro: bloqueia commits com segredos (inclusive manuais).
exec {comando} verificar segredos --staged
"""


def _pre_commit(raiz: Path, rel: list[str]) -> None:
    hooks = raiz / ".git" / "hooks"
    if not hooks.is_dir():
        return
    hook = hooks / "pre-commit"
    conteudo = PRE_COMMIT.format(comando=comando_cli(raiz))
    if hook.exists() and hook.read_text() == conteudo:
        rel.append("já instalado: pre-commit de segredos")
        return
    if hook.exists():
        shutil.copy2(hook, hook.with_name("pre-commit.antes-do-cerebro"))
    hook.write_text(conteudo, newline="\n")
    hook.chmod(0o755)
    rel.append("pre-commit de segredos instalado")


def _prerequisitos(rel: list[str]) -> None:
    for nome, cmd in (("git", ["git", "--version"]), ("gh autenticado (opcional: tarefas)", ["gh", "auth", "status"]),
                      ("claude (Claude Code)", ["claude", "--version"])):
        try:
            ok = subprocess.run(cmd, capture_output=True, timeout=15).returncode == 0
        except (OSError, subprocess.TimeoutExpired):
            ok = False
        rel.append(f"{'ok' if ok else 'FALTA'}: {nome}")


SOCKET_PAINEL = """[Unit]
Description=Painel do cérebro (socket em 127.0.0.1:47800)

[Socket]
ListenStream=127.0.0.1:47800
Accept=no

[Install]
WantedBy=sockets.target
"""

SERVICO_PAINEL = """[Unit]
Description=Painel do cérebro
Requires=cerebro-painel.socket

[Service]
ExecStart=/usr/bin/python3 -I {raiz}/painel/servidor/app.py --raiz {raiz}
Environment=PATH=%h/.local/bin:/usr/local/bin:/usr/bin
"""


def desktop_painel(raiz: Path, autostart: bool = False) -> str:
    texto = ("[Desktop Entry]\nType=Application\nName=Cérebro\nComment=Painel do segundo cérebro\n"
             f'Exec="{raiz}/bin/cerebro" painel\nIcon=user-available-symbolic\nCategories=Utility;\nTerminal=false\n')
    if autostart:
        texto += "X-GNOME-Autostart-enabled=true\nX-GNOME-Autostart-Delay=5\n"
    return texto


def escrever_painel(alvo: Path, conteudo: str, rel: list[str], nome: str) -> bool:
    """Grava se mudou (com backup .bak-AAAAMMDD do anterior). Devolve True se gravou."""
    if alvo.exists() and alvo.read_text(encoding="utf-8") == conteudo:
        rel.append(f"já instalado: painel {nome}")
        return False
    alvo.parent.mkdir(parents=True, exist_ok=True)
    if alvo.exists():
        shutil.copy2(alvo, alvo.with_name(f"{alvo.name}.bak-{datetime.date.today():%Y%m%d}"))
    alvo.write_text(conteudo, encoding="utf-8")
    rel.append(f"instalado: painel {nome}")
    return True


def _painel(raiz: Path, home: Path, rel: list[str], executar=subprocess.run) -> None:
    """Linux com systemd: o painel fica sempre a um clique. Outros sistemas: `cerebro painel` o sobe na hora."""
    if not LINUX:
        rel.append("painel: rode `cerebro painel` para abrir (http://127.0.0.1:47800/)")
        return
    unidades = home / ".config" / "systemd" / "user"
    mudou = escrever_painel(unidades / "cerebro-painel.socket", SOCKET_PAINEL, rel, "socket")
    mudou |= escrever_painel(unidades / "cerebro-painel.service", SERVICO_PAINEL.format(raiz=raiz), rel, "serviço")
    escrever_painel(home / ".local" / "share" / "applications" / "cerebro.desktop", desktop_painel(raiz), rel, "atalho")
    if not (home / ".config" / "cerebro" / "sem-autoabrir").exists():
        escrever_painel(home / ".config" / "autostart" / "cerebro.desktop", desktop_painel(raiz, True), rel,
                        "abrir no login")
    # só mexe no systemd real quando é a HOME de verdade (testes usam HOME falso)
    if home.resolve() != Path.home().resolve() or not shutil.which("systemctl"):
        return
    try:
        executar(["systemctl", "--user", "daemon-reload"], capture_output=True, timeout=30)
        executar(["systemctl", "--user", "enable", "--now", "cerebro-painel.socket"], capture_output=True, timeout=30)
        if mudou:
            executar(["systemctl", "--user", "stop", "cerebro-painel.service"], capture_output=True, timeout=30)
        rel.append("painel ativo em http://127.0.0.1:47800/ (cerebro painel)")
    except (OSError, subprocess.TimeoutExpired) as e:
        rel.append(f"painel: não consegui ativar o socket ({e})")


def instalar(raiz: Path, home: Path) -> list[str]:
    rel: list[str] = []
    _skills(raiz, home, rel)
    _memoria(raiz, home, rel)
    _comando(raiz, home, rel)
    _nucleo(raiz, home, rel)
    _hooks(raiz, home, rel)
    _pre_commit(raiz, rel)
    _painel(raiz, home, rel)
    _prerequisitos(rel)
    return rel
