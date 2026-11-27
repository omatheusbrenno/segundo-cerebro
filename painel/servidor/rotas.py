"""Rotas da API do painel. Cada `bloco_*` devolve um dict pronto (com "erro" se falhar)."""
import datetime
from pathlib import Path

from servidor.app import Ctx, json_resp, rota
from servidor.cache import Cache
from servidor.fontes import ErroFonte

TTL_AGENDA = 600
TTL_TAREFAS = 120


def cache_de(ctx: Ctx) -> Cache:
    srv = ctx.servidor
    if "cache" not in srv.dados:
        # com fontes injetadas (testes) o cache fica só em memória
        pasta = None if srv.fontes else Path(srv.raiz) / ".cerebro" / "cache"
        srv.dados["cache"] = Cache(pasta)
    return srv.dados["cache"]


def fonte(ctx: Ctx, nome: str, padrao):
    return ctx.fontes.get(nome) or padrao


def data_param(ctx: Ctx, nome: str, padrao: datetime.date) -> datetime.date:
    v = ctx.query.get(nome)
    if not v:
        return padrao
    try:
        return datetime.date.fromisoformat(v)
    except ValueError:
        raise ValueError(f"data inválida em '{nome}' (use AAAA-MM-DD)") from None


def config_de(ctx: Ctx) -> dict:
    from servidor import config
    return config.ler(ctx.raiz)


@rota("GET", "/api/config")
def _config(ctx: Ctx):
    from servidor import config
    return json_resp(config.publico(config_de(ctx)))


def bloco_agenda(ctx: Ctx, inicio: datetime.date, fim: datetime.date) -> dict:
    from servidor.fontes import agenda

    def real(i, f):
        ag = config_de(ctx)["agenda"]
        return agenda.eventos(i, f, agenda.chamador(ag.get("servidor_mcp", "")),
                              ag.get("ferramenta") or "search_events")
    f = fonte(ctx, "agenda", real)
    try:
        eventos, idade = cache_de(ctx).obter(f"agenda-{inicio}-{fim}", TTL_AGENDA, lambda: f(inicio, fim))
        return {"eventos": eventos, "idade": round(idade)}
    except ErroFonte as e:
        return {"erro": str(e)}


@rota("GET", "/api/agenda")
def _agenda(ctx: Ctx):
    hoje = datetime.date.today()
    inicio = data_param(ctx, "inicio", hoje)
    fim = data_param(ctx, "fim", inicio + datetime.timedelta(days=7))
    if fim < inicio or (fim - inicio).days > 62:
        raise ValueError("intervalo inválido (máximo 62 dias)")
    return json_resp(bloco_agenda(ctx, inicio, fim))


class _Tarefas:
    """Liga as funções de `fontes.tarefas` ao repositório e às áreas de cerebro.json."""

    def __init__(self, cfg: dict):
        from servidor.fontes import tarefas
        self.m, self.repo = tarefas, cfg["github"].get("repositorio", "")
        self.areas = tuple(a["id"] for a in cfg["areas"])

    def listar(self):
        return self.m.listar(self.repo)

    def criar(self, titulo, area, tipo="tarefa"):
        return self.m.criar(self.repo, titulo, area, tipo, self.areas)

    def concluir(self, numero):
        return self.m.concluir(self.repo, numero)


def _fonte_tarefas(ctx: Ctx):
    return ctx.fontes.get("tarefas") or _Tarefas(config_de(ctx))


def bloco_tarefas(ctx: Ctx) -> dict:
    f = _fonte_tarefas(ctx)
    try:
        itens, idade = cache_de(ctx).obter("tarefas", TTL_TAREFAS, f.listar)
        return {"tarefas": itens, "idade": round(idade)}
    except ErroFonte as e:
        return {"erro": str(e)}


@rota("GET", "/api/tarefas")
def _tarefas(ctx: Ctx):
    return json_resp(bloco_tarefas(ctx))


@rota("POST", "/api/tarefas")
def _criar_tarefa(ctx: Ctx):
    c = ctx.corpo
    try:
        r = _fonte_tarefas(ctx).criar(c.get("titulo", ""), c.get("area") or None, c.get("tipo") or "tarefa")
    except ErroFonte as e:
        return json_resp({"erro": str(e)}, 502)
    cache_de(ctx).invalidar("tarefas")
    return json_resp(r, 201)


@rota("POST", "/api/tarefas/{n}/concluir")
def _concluir_tarefa(ctx: Ctx):
    try:
        _fonte_tarefas(ctx).concluir(int(ctx.params["n"]))
    except ErroFonte as e:
        return json_resp({"erro": str(e)}, 502)
    cache_de(ctx).invalidar("tarefas")
    return json_resp({"ok": True})


def bloco_diario(ctx: Ctx, dia: datetime.date) -> dict:
    from servidor.fontes import diario
    return fonte(ctx, "diario", diario.do_dia)(ctx.raiz, dia)


@rota("GET", "/api/diario")
def _diario(ctx: Ctx):
    return json_resp(bloco_diario(ctx, data_param(ctx, "data", datetime.date.today())))


@rota("GET", "/api/diario/datas")
def _diario_datas(ctx: Ctx):
    from servidor.fontes import diario
    return json_resp({"datas": diario.datas(ctx.raiz)})


@rota("GET", "/api/busca")
def _busca(ctx: Ctx):
    from servidor.fontes import busca
    return json_resp({"resultados": fonte(ctx, "busca", busca.buscar)(ctx.raiz, ctx.query.get("q", ""))})


@rota("GET", "/api/hoje")
def _hoje(ctx: Ctx):
    hoje = datetime.date.today()
    return json_resp({"data": hoje.isoformat(), "agenda": bloco_agenda(ctx, hoje, hoje),
                      "tarefas": _so_lembretes(bloco_tarefas(ctx)), "diario": bloco_diario(ctx, hoje)})


def _so_lembretes(bloco: dict) -> dict:
    from servidor.fontes import tarefas
    if "tarefas" not in bloco:
        return bloco
    lem, mais = tarefas.lembretes(bloco["tarefas"])
    return {**bloco, "tarefas": lem, "mais": mais}


@rota("GET", "/api/cerebro")
def _cerebro(ctx: Ctx):
    from servidor.fontes import cerebro
    f = fonte(ctx, "cerebro", cerebro.grafo)
    chave = f"cerebro-{cerebro.assinatura(ctx.raiz)}"
    valor, _ = cache_de(ctx).obter(chave, 3600, lambda: f(ctx.raiz))
    return json_resp(valor)


@rota("GET", "/api/pagina")
def _pagina(ctx: Ctx):
    from servidor.fontes import cerebro
    return json_resp(cerebro.pagina(ctx.raiz, ctx.query.get("caminho", "")))


@rota("POST", "/api/perguntar")
def _perguntar(ctx: Ctx):
    import json as _json
    from servidor.app import Resposta
    from servidor.fontes import perguntar
    texto = perguntar.validar(ctx.corpo.get("pergunta", ""))
    gerador = fonte(ctx, "perguntar", perguntar.perguntar)(texto, ctx.raiz)

    def eventos():
        try:
            for parte in gerador:
                if parte is None:
                    yield b": .\n\n"  # comentário SSE: se o navegador saiu, a escrita falha e o claude é encerrado
                    continue
                yield f"data: {_json.dumps(parte, ensure_ascii=False)}\n\n".encode("utf-8")
            yield b"event: fim\ndata: {}\n\n"
        finally:
            fechar = getattr(gerador, "close", None)
            if fechar:
                fechar()
    return Resposta(200, "text/event-stream; charset=utf-8", eventos(), {"X-Accel-Buffering": "no"})
