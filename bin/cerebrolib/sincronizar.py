"""Sincronização automática do cérebro com o GitHub, chamada pelos hooks do Claude Code.

Stop: commit local (sem rede). SessionEnd: commit + push. SessionStart: pull --rebase + push
e mostra avisos pendentes. Sempre retorna 0: sincronizar nunca trava uma sessão.
Só age no branch padrão com upstream e nunca durante merge, rebase ou cherry-pick.
"""
import datetime
import os
import subprocess
from pathlib import Path

from cerebrolib import segredos

TEMPO = 15
MARCAS_OPERACAO = ("rebase-merge", "rebase-apply", "MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD")


def _ambiente() -> dict:
    env = dict(os.environ)
    env["GIT_TERMINAL_PROMPT"] = "0"
    env["GIT_SSH_COMMAND"] = "ssh -o BatchMode=yes"
    return env


def _git(raiz: Path, *args, timeout=TEMPO):
    return subprocess.run(["git", "-C", str(raiz), *args], capture_output=True, text=True,
                          timeout=timeout, env=_ambiente())


def _avisar(raiz: Path, texto: str) -> None:
    pasta = raiz / ".cerebro"
    pasta.mkdir(exist_ok=True)
    exclude = raiz / ".git" / "info" / "exclude"
    if exclude.parent.exists() and ".cerebro/" not in (exclude.read_text() if exclude.exists() else ""):
        with open(exclude, "a") as f:
            f.write("\n.cerebro/\n")
    avisos = pasta / "avisos.md"
    if avisos.exists() and texto in avisos.read_text(encoding="utf-8"):
        return
    with open(avisos, "a", encoding="utf-8") as f:
        f.write(f"- [{datetime.datetime.now():%Y-%m-%d %H:%M}] {texto}\n")
    print(f"cerebro: {texto}")


def _operacao_em_andamento(raiz: Path) -> bool:
    return any((raiz / ".git" / m).exists() for m in MARCAS_OPERACAO) or \
        bool(_git(raiz, "diff", "--name-only", "--diff-filter=U").stdout.strip())


def _branch_padrao(raiz: Path) -> bool:
    atual = _git(raiz, "symbolic-ref", "--short", "-q", "HEAD").stdout.strip()
    origem = _git(raiz, "symbolic-ref", "--short", "-q", "refs/remotes/origin/HEAD").stdout.strip()
    padrao = origem.split("/", 1)[1] if "/" in origem else "main"
    tem_upstream = _git(raiz, "rev-parse", "--abbrev-ref", "@{u}").returncode == 0
    return atual == padrao and tem_upstream


def _commit_local(raiz: Path) -> None:
    if not _git(raiz, "status", "--porcelain").stdout.strip():
        return
    _git(raiz, "add", "-A")
    achados = segredos.achar_segredos(segredos.arquivos_do_git(raiz, staged=True))
    if achados:
        _git(raiz, "reset", "-q")
        _avisar(raiz, "commit bloqueado, possível segredo em: " + ", ".join(segredos.relatar(raiz, achados)))
        return
    nomes = _git(raiz, "diff", "--cached", "--name-only").stdout.split()
    topo = sorted({n.split("/")[0] for n in nomes})
    rotulo = "arquivo" if len(nomes) == 1 else "arquivos"
    _git(raiz, "commit", "-q", "--no-verify", "-m", f"cerebro: {len(nomes)} {rotulo} ({', '.join(topo)})")


def _enviar(raiz: Path) -> None:
    r = _git(raiz, "push", "-q")
    if r.returncode != 0:
        _avisar(raiz, "push não foi feito (sem rede ou remoto recusou); tento de novo na próxima sessão")


def _puxar(raiz: Path) -> None:
    r = _git(raiz, "pull", "-q", "--rebase", "--autostash")
    if r.returncode == 0:
        return
    if (raiz / ".git" / "rebase-merge").exists() or (raiz / ".git" / "rebase-apply").exists():
        _git(raiz, "rebase", "--abort")
        _avisar(raiz, "conflito ao puxar do GitHub; rebase abortado, trabalho local intacto — resolver manualmente")
    else:
        _avisar(raiz, "pull não foi feito (sem rede?); sigo com a cópia local")


def _mostrar_avisos(raiz: Path) -> None:
    avisos = raiz / ".cerebro" / "avisos.md"
    if not avisos.exists() or not avisos.read_text(encoding="utf-8").strip():
        return
    texto = avisos.read_text(encoding="utf-8")
    print("Avisos pendentes do cérebro:\n" + texto)
    with open(raiz / ".cerebro" / "avisos-vistos.md", "a", encoding="utf-8") as f:
        f.write(texto)
    avisos.write_text("", encoding="utf-8")


def sincronizar(raiz: Path, evento: str) -> int:
    try:
        if evento == "SessionStart":
            _mostrar_avisos(raiz)
        if _operacao_em_andamento(raiz) or not _branch_padrao(raiz):
            return 0
        if evento == "Stop":
            _commit_local(raiz)
        elif evento == "SessionEnd":
            _commit_local(raiz)
            _enviar(raiz)
        elif evento == "SessionStart":
            _puxar(raiz)
            if _git(raiz, "rev-list", "--count", "@{u}..HEAD").stdout.strip() not in ("", "0"):
                _enviar(raiz)
    except Exception as erro:  # um hook nunca pode derrubar a sessão
        try:
            _avisar(raiz, f"sincronização interrompida ({type(erro).__name__}); sigo sem ela")
        except Exception:
            pass
    return 0
