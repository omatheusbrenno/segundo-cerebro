"""Ponto de entrada da CLI do cérebro."""
import argparse
import datetime
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from cerebrolib import conta, estrutura, instalar, painel_cli, segredos, sessoes, sincronizar  # noqa: E402

VERIFICACOES = {
    "estrutura": lambda a: estrutura.verificar_estrutura(a.raiz),
    "segredos": lambda a: segredos.relatar(
        a.raiz, segredos.achar_segredos(segredos.arquivos_do_git(a.raiz, getattr(a, "staged", False)))),
    "drift": lambda a: conta.relatar(a.raiz, a.home),
}


def _verificar(args) -> int:
    nomes = list(VERIFICACOES) if args.alvo == "tudo" else [args.alvo]
    problemas = []
    for nome in nomes:
        problemas += [f"[{nome}] {p}" for p in VERIFICACOES[nome](args)]
    for p in problemas:
        print(p)
    if not problemas:
        print("ok: " + ", ".join(nomes))
    return 1 if problemas else 0


def _instalar(args) -> int:
    for linha in instalar.instalar(args.raiz, args.home):
        print(linha)
    return 0


def _sincronizar(args) -> int:
    if not (args.raiz / ".git").exists():
        return 0
    return sincronizar.sincronizar(args.raiz, args.evento)


def _empacotar(args) -> int:
    print(conta.empacotar(args.raiz, args.skill, args.destino))
    return 0


def _sessoes(args) -> int:
    print(sessoes.em_markdown(sessoes.resumo_do_dia(args.home, args.data)))
    return 0


def _painel(args) -> int:
    if args.sem_autoabrir or args.com_autoabrir:
        print(painel_cli.autoabrir(args.home, bool(args.com_autoabrir), args.raiz))
        return 0
    return painel_cli.executar(args.acao, args.home, args.raiz)


def montar_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="cerebro", description="Ferramentas do segundo cérebro")
    p.add_argument("--raiz", type=Path, default=None, help="raiz do repositório (padrão: o deste script)")
    p.add_argument("--home", type=Path, default=Path.home(), help="HOME a usar (padrão: $HOME)")
    sub = p.add_subparsers(dest="comando", required=True)
    v = sub.add_parser("verificar", help="verifica estrutura, segredos, drift")
    v.add_argument("alvo", nargs="?", default="tudo", choices=[*VERIFICACOES, "tudo"])
    v.add_argument("--staged", action="store_true", help="segredos: só o que está preparado para commit")
    v.set_defaults(func=_verificar)
    sub.add_parser("instalar", help="liga skills, memória, núcleo e hooks nesta máquina").set_defaults(func=_instalar)
    sc = sub.add_parser("sincronizar", help="chamado pelos hooks: commit local, pull e push")
    sc.add_argument("--evento", required=True, choices=["SessionStart", "Stop", "SessionEnd"])
    sc.set_defaults(func=_sincronizar)
    e = sub.add_parser("empacotar", help="gera <skill>.zip para upload na conta claude.ai")
    e.add_argument("skill")
    e.add_argument("--destino", type=Path, default=Path("distribuicao"))
    e.set_defaults(func=_empacotar)
    ss = sub.add_parser("sessoes", help="resumo curto das sessões do Claude Code de um dia")
    ss.add_argument("--data", type=datetime.date.fromisoformat, default=datetime.date.today())
    ss.set_defaults(func=_sessoes)
    pn = sub.add_parser("painel", help="abre o painel local (127.0.0.1:47800)")
    pn.add_argument("acao", nargs="?", default="abrir", choices=["abrir", "estado", "parar"])
    grupo = pn.add_mutually_exclusive_group()
    grupo.add_argument("--sem-autoabrir", action="store_true", help="não abrir sozinho no login")
    grupo.add_argument("--com-autoabrir", action="store_true", help="abrir sozinho no login")
    pn.set_defaults(func=_painel)
    return p


def main(argv=None) -> int:
    args = montar_parser().parse_args(argv)
    args.raiz = (args.raiz or estrutura.raiz_repo()).resolve()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
