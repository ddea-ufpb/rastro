"""API pública de consulta (/api/v1): municípios, emendas, citação e origem dos dados.

Lê só contratos de leitura: nucleo.emenda_por_lote, nucleo.lote_publicado,
nucleo.emenda_vigente, nucleo.termo_vigente, ingestao.municipio,
ingestao.verificacao, ingestao.favorecido_por_lote e
ingestao.favorecido_nao_identificado_por_lote. O app entrega a conexão em `request.app.state.pool`.

Dinheiro sai como texto decimal em reais ("1500.00"), nunca como float.
Previsto e recebido nunca se somam: a v0.1 só tem o bloco "destinadas" (C-03).
"""

import os
import unicodedata
from collections.abc import Iterator
from datetime import datetime
from typing import Annotated, Any, Literal
from urllib.parse import quote

import psycopg
from fastapi import APIRouter, Depends, HTTPException, Path, Query, Request
from fastapi.responses import RedirectResponse
from psycopg.rows import dict_row
from pydantic import BaseModel

POR_PAGINA = 50
URL_PORTAL = "https://portaldatransparencia.gov.br/emendas/detalhe?codigoEmenda="
URL_DOWNLOAD = "https://portaldatransparencia.gov.br/download-de-dados/emendas-parlamentares/UNICO"
AVISO_PAGO = (
    "Pago quer dizer que o dinheiro saiu do governo federal. Não diz nada sobre o que foi"
    " comprado ou contratado com ele: para isso, confira no Portal da Transparência e no"
    " município."
)
MESES = ("jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez")
Categoria = Literal[
    "prefeitura_ou_fundo_municipal",
    "governo_estadual",
    "orgao_federal",
    "intermediario_financeiro",
    "entidade_sem_fins_lucrativos",
    "empresa",
    "outro",
    "pessoa_fisica",
    "empresario_individual",
]
Estado = Literal["paga", "paga_em_parte", "cancelada", "liquidada", "empenhada", "sem_execucao"]
CodigoIbge = Annotated[str, Path(pattern=r"^25[0-9]{5}$")]
IdEmenda = Annotated[str, Path(pattern=r"^([0-9]{12}|SI-[0-9]{4}-[0-9a-f]{8})$")]
ID_EMENDA = r"^([0-9]{12}|SI-[0-9]{4}-[0-9a-f]{8})$"

router = APIRouter(prefix="/api/v1")


def conexao(request: Request) -> Iterator[psycopg.Connection]:
    with request.app.state.pool.connection() as c:
        c.row_factory = dict_row
        yield c


Conexao = Annotated[psycopg.Connection, Depends(conexao)]


def reais(centavos: int | None) -> str:
    centavos = int(centavos or 0)  # sum() do PostgreSQL chega como Decimal
    sinal = "-" if centavos < 0 else ""
    return f"{sinal}{abs(centavos) // 100}.{abs(centavos) % 100:02d}"


def _normal(texto: str) -> str:
    sem_acento = unicodedata.normalize("NFKD", texto.lower())
    return "".join(c for c in sem_acento if not unicodedata.combining(c))


# --- Modelos de resposta (viram o OpenAPI) ---


class Erro(BaseModel):
    detail: str


class Municipio(BaseModel):
    codigo_ibge: str
    nome: str
    uf: Literal["PB"] = "PB"


class ListaMunicipios(BaseModel):
    itens: list[Municipio]


class Totais(BaseModel):
    quantidade: int
    valor_final: str
    valor_pago_total: str


class PorEstado(BaseModel):
    estado: Estado
    quantidade: int


class Area(BaseModel):
    funcao: str
    quantidade: int
    valor_final: str


class PrincipalFavorecido(BaseModel):
    nome: str
    categoria: Categoria
    favorecido_codigo: str | None
    valor_recebido: str
    pagamentos: int


class ResumoMunicipio(Municipio):
    versao: int
    ano: int | None
    anos_disponiveis: list[int]
    manchete: str
    destinadas: Totais
    por_estado: list[PorEstado]
    areas: list[Area]
    funcoes_disponiveis: list[Area]
    principais_favorecidos: list[PrincipalFavorecido]
    sem_municipio_unico: int


class EmendaResumo(BaseModel):
    id_emenda: str
    codigo_oficial: bool
    ano: int
    autor_nome: str | None
    autor_tipo: str
    funcao: str
    abrangencia: Literal["municipal", "estadual", "multiplo"]
    municipio_codigo_ibge: str | None
    localidade: str
    estado: Estado
    valor_final: str
    valor_pago_total: str


class PaginaEmendas(BaseModel):
    versao: int
    pagina: int
    por_pagina: int
    total: int
    itens: list[EmendaResumo]


class ListaEmendas(BaseModel):
    itens: list[EmendaResumo]


class Valores(BaseModel):
    empenhado: str
    liquidado: str
    pago: str
    rap_inscrito: str
    rap_cancelado: str
    rap_pago: str
    valor_final: str
    valor_pago_total: str


class Fase(BaseModel):
    estado: Estado
    traducao: str
    explicacao: str
    termo_slug: str


class Origem(BaseModel):
    fonte: str
    arquivo: str
    linha: int
    lote: int
    data_referencia: str
    extraido_em: datetime
    url_fonte: str


class FavorecidoPago(BaseModel):
    favorecido_codigo: str
    nome: str
    categoria: Categoria
    uf: str | None
    municipio: str | None
    valor_recebido: str
    pagamentos: int
    primeiro_mes: str
    ultimo_mes: str


class NaoIdentificado(BaseModel):
    categoria: Literal["pessoa_fisica", "empresario_individual"]
    pagamentos: int
    valor_recebido: str


class EmendaDetalhe(EmendaResumo):
    tipo_emenda: str
    autor_codigo: str | None
    subfuncao: str
    acao: str
    municipio_nome: str | None
    resposta: str
    fase: Fase
    valores: Valores
    favorecidos: list[FavorecidoPago]
    nao_identificados: list[NaoIdentificado]
    origem: Origem
    aviso: str


class Citacao(BaseModel):
    id_emenda: str
    texto: str
    url_permanente: str
    url_fonte: str
    dados_de: str


class VersaoAtiva(BaseModel):
    lote: int
    data_referencia: str
    publicado_em: datetime
    emendas: int
    ultima_verificacao: datetime | None
    ultimo_resultado: str | None


class Verificacao(BaseModel):
    iniciada_em: datetime
    resultado: str
    motivo: str | None
    lote_id: int | None


class ListaVerificacoes(BaseModel):
    itens: list[Verificacao]


ERROS: dict[int | str, dict[str, Any]] = {
    404: {"model": Erro, "description": "Não encontrado na versão ativa"},
    503: {"model": Erro, "description": "Ainda não há dados publicados"},
}

# --- Consultas ---

EMENDA = """
SELECT codigo, codigo_oficial, ano, autor_nome, autor_tipo, autor_codigo, tipo_emenda,
    funcao_nome, subfuncao_nome, acao_nome, abrangencia, municipio_codigo_ibge, localidade,
    estado, empenhado_centavos, liquidado_centavos, pago_centavos, rap_inscrito_centavos,
    rap_cancelado_centavos, rap_pago_centavos, arquivo, linha, lote_id, data_referencia,
    extraido_em,
    empenhado_centavos - rap_cancelado_centavos AS final_centavos,
    pago_centavos + rap_pago_centavos AS pago_total_centavos
FROM nucleo.emenda_por_lote
"""


def _vigente(c: psycopg.Connection) -> int:
    linha = c.execute("SELECT lote_id FROM nucleo.emenda_vigente LIMIT 1").fetchone()
    if linha is None:
        raise HTTPException(503, "Ainda não há dados publicados.")
    return linha["lote_id"]


def _resumo(e: dict[str, Any]) -> EmendaResumo:
    return EmendaResumo(
        id_emenda=e["codigo"],
        codigo_oficial=e["codigo_oficial"],
        ano=e["ano"],
        autor_nome=e["autor_nome"],
        autor_tipo=e["autor_tipo"],
        funcao=e["funcao_nome"],
        abrangencia=e["abrangencia"],
        municipio_codigo_ibge=e["municipio_codigo_ibge"],
        localidade=e["localidade"],
        estado=e["estado"],
        valor_final=reais(e["final_centavos"]),
        valor_pago_total=reais(e["pago_total_centavos"]),
    )


def _municipio(c: psycopg.Connection, codigo_ibge: str) -> dict[str, Any]:
    m = c.execute(
        "SELECT codigo_ibge, nome FROM ingestao.municipio WHERE codigo_ibge = %s",
        (codigo_ibge,),
    ).fetchone()
    if m is None:
        raise HTTPException(404, "Município não encontrado na Paraíba.")
    return m


def _filtros(funcao: str | None, ano: int | None, estado: str | None) -> tuple[str, list[Any]]:
    sql, args = "", []
    for coluna, valor in (("funcao_nome", funcao), ("ano", ano), ("estado", estado)):
        if valor is not None:
            sql += f" AND {coluna} = %s"
            args.append(valor)
    return sql, args


def _pagina(
    c: psycopg.Connection,
    request: Request,
    onde: str,
    args: list[Any],
    pagina: int,
    versao: int | None,
) -> PaginaEmendas | RedirectResponse:
    lote = _vigente(c)
    if versao is not None:
        publicado = c.execute(
            "SELECT 1 FROM nucleo.lote_publicado WHERE lote_id = %s", (versao,)
        ).fetchone()
        if publicado is None:
            # Versão que não existe mais: volta à versão ativa, sem o parâmetro.
            return RedirectResponse(str(request.url.remove_query_params("versao")), 303)
        lote = versao
    total = c.execute(
        f"SELECT count(*) AS n FROM nucleo.emenda_por_lote WHERE lote_id = %s {onde}",
        [lote, *args],
    ).fetchone()["n"]
    linhas = c.execute(
        f"{EMENDA} WHERE lote_id = %s {onde}"
        " ORDER BY ano DESC, final_centavos DESC, codigo LIMIT %s OFFSET %s",
        [lote, *args, POR_PAGINA, (pagina - 1) * POR_PAGINA],
    ).fetchall()
    return PaginaEmendas(
        versao=lote,
        pagina=pagina,
        por_pagina=POR_PAGINA,
        total=total,
        itens=[_resumo(e) for e in linhas],
    )


def _brl(centavos: int) -> str:
    centavos = int(centavos)
    inteiro = f"{abs(centavos) // 100:,}".replace(",", ".")
    return f"R$ {inteiro},{abs(centavos) % 100:02d}"


def _mes(d: Any) -> str:
    return f"{MESES[d.month - 1]}/{d.year}"


def _resposta(e: dict[str, Any], favorecidos: list[dict[str, Any]]) -> str:
    """Frase-resposta da REQ-64 e da REQ-70, na ordem das regras (a) a (d)."""
    pago, final = e["pago_total_centavos"], e["final_centavos"]
    ate = _mes(e["data_referencia"])
    if e["estado"] == "cancelada":
        if pago > 0:
            return f"A reserva desta emenda foi cancelada depois de pagar {_brl(pago)}."
        return "A reserva desta emenda foi cancelada. Nenhum valor foi pago."
    if e["estado"] == "sem_execucao":
        return f"Esta emenda não tinha dinheiro reservado nem pago até {ate}."
    if pago == 0:
        return f"{_brl(final)} estão reservados para esta emenda, mas nada foi pago até {ate}."
    if not favorecidos:
        return f"{_brl(pago)} desta emenda já foram pagos. A fonte não informa a quem."
    maior = favorecidos[0]
    banco = maior["categoria"] == "intermediario_financeiro"
    quem = maior["nome"] + (", banco que repassa o dinheiro" if banco else "")
    outros = len(favorecidos) - 1
    if outros:
        quem += f" e mais {outros}"
    inicio = min(f["primeiro"] for f in favorecidos)
    fim = max(f["ultimo"] for f in favorecidos)
    quando = f"em {_mes(inicio)}" if inicio == fim else f"entre {_mes(inicio)} e {_mes(fim)}"
    frase = f"{_brl(pago)} desta emenda já foram pagos a {quem}, {quando}."
    if e["estado"] == "paga_em_parte" and final > pago:
        frase += f" Faltam {_brl(final - pago)}."
    if banco:
        frase += " O destino final não aparece nos dados."
    return frase


def _data(d: Any) -> str:
    return d.strftime("%d/%m/%Y")


# --- Rotas ---


@router.get("/saude", tags=["dados"])
def saude() -> dict[str, str]:
    """Vida do processo, sem tocar no banco (o Neon dorme quando ninguém consulta)."""
    return {"status": "ok", "versao": os.environ.get("RASTRO_VERSAO", "local")}


@router.get("/municipios", tags=["municipios"], response_model=ListaMunicipios)
def listar_municipios(
    c: Conexao,
    q: Annotated[str | None, Query(min_length=2, max_length=60)] = None,
    limite: Annotated[int, Query(ge=1, le=223)] = 223,
) -> ListaMunicipios:
    todos = c.execute("SELECT codigo_ibge, nome FROM ingestao.municipio ORDER BY nome").fetchall()
    if q:
        alvo = _normal(q.strip())
        comeca = [m for m in todos if _normal(m["nome"]).startswith(alvo)]
        contem = [m for m in todos if alvo in _normal(m["nome"]) and m not in comeca]
        todos = comeca + contem
    return ListaMunicipios(itens=[Municipio(**m) for m in todos[:limite]])


@router.get(
    "/municipios/{codigo_ibge}",
    tags=["municipios"],
    response_model=ResumoMunicipio,
    responses=ERROS,
)
def obter_municipio(
    c: Conexao,
    codigo_ibge: CodigoIbge,
    ano: Annotated[int | None, Query(ge=2014, le=2100)] = None,
) -> ResumoMunicipio:
    m = _municipio(c, codigo_ibge)
    lote = _vigente(c)
    base = "FROM nucleo.emenda_por_lote WHERE lote_id = %s AND municipio_codigo_ibge = %s"
    args: list[Any] = [lote, codigo_ibge]
    anos = [
        r["ano"]
        for r in c.execute(f"SELECT DISTINCT ano {base} ORDER BY ano DESC", args).fetchall()
    ]
    filtro = " AND ano = %s" if ano else ""
    fargs = [*args, ano] if ano else args
    tot = c.execute(
        "SELECT count(*) AS n, coalesce(sum(empenhado_centavos - rap_cancelado_centavos), 0)"
        " AS final, coalesce(sum(pago_centavos + rap_pago_centavos), 0) AS pago, min(ano) AS"
        f" desde {base}{filtro}",
        fargs,
    ).fetchone()
    estados = c.execute(
        f"SELECT estado, count(*) AS quantidade {base}{filtro} GROUP BY estado ORDER BY 2 DESC",
        fargs,
    ).fetchall()
    areas = c.execute(
        "SELECT funcao_nome AS funcao, count(*) AS quantidade,"
        f" sum(empenhado_centavos - rap_cancelado_centavos) AS final {base}{filtro}"
        " GROUP BY funcao_nome ORDER BY final DESC, funcao_nome",
        fargs,
    ).fetchall()
    todas = [
        Area(funcao=a["funcao"], quantidade=a["quantidade"], valor_final=reais(a["final"]))
        for a in sorted(areas, key=lambda a: a["funcao"])
    ]
    if len(areas) > 6:
        resto = areas[5:]
        areas = areas[:5] + [
            {
                "funcao": "Outras áreas",
                "quantidade": sum(a["quantidade"] for a in resto),
                "final": sum(a["final"] for a in resto),
            }
        ]
    principais = c.execute(
        "WITH destinadas AS (SELECT codigo FROM nucleo.emenda_por_lote WHERE lote_id = %(l)s"
        f" AND municipio_codigo_ibge = %(m)s{filtro.replace('%s', '%(a)s')}),"
        " pagos AS ("
        "  SELECT max(f.favorecido_nome) AS nome, max(f.categoria) AS categoria,"
        "   f.favorecido_codigo, sum(f.valor_centavos) AS valor, count(*) AS pagamentos"
        "  FROM ingestao.favorecido_por_lote f JOIN destinadas USING (codigo)"
        "  WHERE f.lote_id = %(l)s GROUP BY f.favorecido_codigo"
        "  UNION ALL"
        "  SELECT n.motivo, n.motivo, NULL, sum(n.valor_centavos), sum(n.pagamentos)"
        "  FROM ingestao.favorecido_nao_identificado_por_lote n JOIN destinadas USING (codigo)"
        "  WHERE n.lote_id = %(l)s AND n.motivo IN ('pessoa_fisica', 'empresario_individual')"
        "  GROUP BY n.motivo)"
        " SELECT * FROM pagos ORDER BY valor DESC, nome LIMIT 5",
        {"l": lote, "m": codigo_ibge, "a": ano},
    ).fetchall()
    rotulo = {
        "pessoa_fisica": "Pessoas físicas",
        "empresario_individual": "Empresários individuais",
    }
    sem_unico = c.execute(
        "SELECT count(*) AS n FROM nucleo.emenda_por_lote WHERE lote_id = %s"
        f" AND abrangencia <> 'municipal'{filtro}",
        [lote, ano] if ano else [lote],
    ).fetchone()["n"]
    if tot["n"]:
        inicio = f"Em {ano}," if ano else f"Desde {tot['desde']},"
        manchete = (
            f"{inicio} {tot['n']} emendas tiveram {m['nome']} como destino:"
            f" {_brl(tot['final'])} reservados, {_brl(tot['pago'])} já pagos."
        )
    else:
        quando = f" em {ano}" if ano else ""
        manchete = f"Nenhuma emenda federal registrada com {m['nome']} como destino{quando}."
    return ResumoMunicipio(
        **m,
        versao=lote,
        ano=ano,
        anos_disponiveis=anos,
        manchete=manchete,
        destinadas=Totais(
            quantidade=tot["n"],
            valor_final=reais(tot["final"]),
            valor_pago_total=reais(tot["pago"]),
        ),
        por_estado=[PorEstado(**e) for e in estados],
        areas=[
            Area(funcao=a["funcao"], quantidade=a["quantidade"], valor_final=reais(a["final"]))
            for a in areas
        ],
        funcoes_disponiveis=todas,
        principais_favorecidos=[
            PrincipalFavorecido(
                nome=rotulo.get(p["nome"], p["nome"]),
                categoria=p["categoria"],
                favorecido_codigo=p["favorecido_codigo"],
                valor_recebido=reais(p["valor"]),
                pagamentos=p["pagamentos"],
            )
            for p in principais
        ],
        sem_municipio_unico=sem_unico,
    )


@router.get(
    "/municipios/{codigo_ibge}/emendas",
    tags=["emendas"],
    response_model=PaginaEmendas,
    responses={**ERROS, 303: {"description": "Versão indisponível: volta à ativa"}},
)
def listar_emendas_municipio(
    c: Conexao,
    request: Request,
    codigo_ibge: CodigoIbge,
    funcao: Annotated[str | None, Query(max_length=100)] = None,
    ano: Annotated[int | None, Query(ge=2014, le=2100)] = None,
    estado: Estado | None = None,
    pagina: Annotated[int, Query(ge=1, le=10_000)] = 1,
    versao: Annotated[int | None, Query(ge=1)] = None,
) -> Any:
    _municipio(c, codigo_ibge)
    onde, args = _filtros(funcao, ano, estado)
    return _pagina(
        c, request, " AND municipio_codigo_ibge = %s" + onde, [codigo_ibge, *args], pagina, versao
    )


@router.get(
    "/emendas-sem-municipio",
    tags=["emendas"],
    response_model=PaginaEmendas,
    responses={503: ERROS[503], 303: {"description": "Versão indisponível: volta à ativa"}},
)
def listar_emendas_sem_municipio(
    c: Conexao,
    request: Request,
    abrangencia: Literal["estadual", "multiplo"] | None = None,
    funcao: Annotated[str | None, Query(max_length=100)] = None,
    ano: Annotated[int | None, Query(ge=2014, le=2100)] = None,
    estado: Estado | None = None,
    pagina: Annotated[int, Query(ge=1, le=10_000)] = 1,
    versao: Annotated[int | None, Query(ge=1)] = None,
) -> Any:
    onde, args = _filtros(funcao, ano, estado)
    if abrangencia:
        onde, args = onde + " AND abrangencia = %s", [*args, abrangencia]
    else:
        onde = onde + " AND abrangencia <> 'municipal'"
    return _pagina(c, request, onde, args, pagina, versao)


@router.get("/emendas", tags=["emendas"], response_model=ListaEmendas, responses={503: ERROS[503]})
def buscar_emendas_por_codigo(
    c: Conexao, codigo: Annotated[str, Query(pattern=ID_EMENDA)]
) -> ListaEmendas:
    lote = _vigente(c)
    linhas = c.execute(f"{EMENDA} WHERE lote_id = %s AND codigo = %s", (lote, codigo)).fetchall()
    return ListaEmendas(itens=[_resumo(e) for e in linhas])


def _emenda(c: psycopg.Connection, id_emenda: str) -> dict[str, Any]:
    lote = _vigente(c)
    e = c.execute(f"{EMENDA} WHERE lote_id = %s AND codigo = %s", (lote, id_emenda)).fetchone()
    if e is None:
        raise HTTPException(404, "Essa emenda não está na versão atual dos dados.")
    return e


def _url_fonte(e: dict[str, Any]) -> str:
    return URL_PORTAL + quote(e["codigo"]) if e["codigo_oficial"] else URL_DOWNLOAD


@router.get("/emendas/{id_emenda}", tags=["emendas"], response_model=EmendaDetalhe, responses=ERROS)
def obter_emenda(c: Conexao, id_emenda: IdEmenda) -> EmendaDetalhe:
    e = _emenda(c, id_emenda)
    termo = c.execute(
        "SELECT slug, traducao, explicacao FROM nucleo.termo_vigente WHERE estado = %s",
        (e["estado"],),
    ).fetchone()
    nome = None
    if e["municipio_codigo_ibge"]:
        m = c.execute(
            "SELECT nome FROM ingestao.municipio WHERE codigo_ibge = %s",
            (e["municipio_codigo_ibge"],),
        ).fetchone()
        nome = m["nome"] if m else None
    favorecidos = c.execute(
        "SELECT favorecido_codigo, max(favorecido_nome) AS nome, max(categoria) AS categoria,"
        " max(uf) AS uf, max(municipio_nome) AS municipio, sum(valor_centavos) AS valor,"
        " count(*) AS pagamentos, min(ano_mes) AS primeiro, max(ano_mes) AS ultimo"
        " FROM ingestao.favorecido_por_lote WHERE lote_id = %s AND codigo = %s"
        " GROUP BY favorecido_codigo ORDER BY valor DESC, favorecido_codigo",
        (e["lote_id"], e["codigo"]),
    ).fetchall()
    sem_nome = c.execute(
        "SELECT motivo, pagamentos, valor_centavos FROM"
        " ingestao.favorecido_nao_identificado_por_lote WHERE lote_id = %s AND codigo = %s"
        " AND motivo IN ('pessoa_fisica', 'empresario_individual') ORDER BY motivo",
        (e["lote_id"], e["codigo"]),
    ).fetchall()
    resumo = _resumo(e).model_dump()
    return EmendaDetalhe(
        **resumo,
        tipo_emenda=e["tipo_emenda"],
        autor_codigo=e["autor_codigo"],
        subfuncao=e["subfuncao_nome"],
        acao=e["acao_nome"],
        municipio_nome=nome,
        resposta=_resposta(e, favorecidos),
        fase=Fase(
            estado=e["estado"],
            traducao=termo["traducao"],
            explicacao=termo["explicacao"],
            termo_slug=termo["slug"],
        ),
        valores=Valores(
            empenhado=reais(e["empenhado_centavos"]),
            liquidado=reais(e["liquidado_centavos"]),
            pago=reais(e["pago_centavos"]),
            rap_inscrito=reais(e["rap_inscrito_centavos"]),
            rap_cancelado=reais(e["rap_cancelado_centavos"]),
            rap_pago=reais(e["rap_pago_centavos"]),
            valor_final=reais(e["final_centavos"]),
            valor_pago_total=reais(e["pago_total_centavos"]),
        ),
        favorecidos=[
            FavorecidoPago(
                favorecido_codigo=f["favorecido_codigo"],
                nome=f["nome"],
                categoria=f["categoria"],
                uf=f["uf"],
                municipio=f["municipio"],
                valor_recebido=reais(f["valor"]),
                pagamentos=f["pagamentos"],
                primeiro_mes=f["primeiro"].strftime("%Y-%m"),
                ultimo_mes=f["ultimo"].strftime("%Y-%m"),
            )
            for f in favorecidos
        ],
        nao_identificados=[
            NaoIdentificado(
                categoria=n["motivo"],
                pagamentos=n["pagamentos"],
                valor_recebido=reais(n["valor_centavos"]),
            )
            for n in sem_nome
        ],
        origem=Origem(
            fonte="Portal da Transparência (CGU)",
            arquivo=e["arquivo"],
            linha=e["linha"],
            lote=e["lote_id"],
            data_referencia=e["data_referencia"].isoformat(),
            extraido_em=e["extraido_em"],
            url_fonte=_url_fonte(e),
        ),
        aviso=AVISO_PAGO,
    )


@router.get(
    "/emendas/{id_emenda}/citacao", tags=["emendas"], response_model=Citacao, responses=ERROS
)
def obter_citacao_emenda(
    c: Conexao,
    request: Request,
    id_emenda: IdEmenda,
) -> Citacao:
    e = _emenda(c, id_emenda)
    base = os.environ.get("RASTRO_URL_PUBLICA", str(request.base_url)).rstrip("/")
    permanente = f"{base}/emendas/{e['codigo']}"
    destino = {"estadual": "a Paraíba (estado todo)", "multiplo": "várias localidades da PB"}
    para = destino.get(e["abrangencia"], e["localidade"])
    autor = e["autor_nome"] or "autor não informado na fonte"
    ident = (
        f"Emenda {e['codigo']}"
        if e["codigo_oficial"]
        else f"Emenda de {e['ano']} sem código na fonte (identificador {e['codigo']} do Rastro)"
    )
    dados_de = _data(e["data_referencia"])
    texto = (
        f"{ident} ({e['ano']}), de {autor}, para {para}: {_brl(e['final_centavos'])} reservados"
        f" (descontados cancelamentos) e {_brl(e['pago_total_centavos'])} pagos até agora,"
        f" segundo dados do Portal da Transparência de {dados_de}, consultados via Rastro."
        f" {permanente}"
    )
    return Citacao(
        id_emenda=e["codigo"],
        texto=texto,
        url_permanente=permanente,
        url_fonte=_url_fonte(e),
        dados_de=f"Dados publicados pela fonte em {dados_de}",
    )


@router.get(
    "/dados/versao-ativa", tags=["dados"], response_model=VersaoAtiva, responses={503: ERROS[503]}
)
def obter_versao_ativa(c: Conexao) -> VersaoAtiva:
    lote = _vigente(c)
    v = c.execute(
        "SELECT lote_id, data_referencia, publicado_em, emendas FROM nucleo.lote_publicado"
        " WHERE lote_id = %s",
        (lote,),
    ).fetchone()
    ultima = c.execute(
        "SELECT iniciada_em, resultado FROM ingestao.verificacao ORDER BY id DESC LIMIT 1"
    ).fetchone()
    return VersaoAtiva(
        lote=v["lote_id"],
        data_referencia=v["data_referencia"].isoformat(),
        publicado_em=v["publicado_em"],
        emendas=v["emendas"],
        ultima_verificacao=ultima["iniciada_em"] if ultima else None,
        ultimo_resultado=ultima["resultado"] if ultima else None,
    )


@router.get("/dados/verificacoes", tags=["dados"], response_model=ListaVerificacoes)
def listar_verificacoes(
    c: Conexao, limite: Annotated[int, Query(ge=1, le=50)] = 10
) -> ListaVerificacoes:
    linhas = c.execute(
        "SELECT iniciada_em, resultado, motivo, lote_id FROM ingestao.verificacao"
        " ORDER BY id DESC LIMIT %s",
        (limite,),
    ).fetchall()
    return ListaVerificacoes(itens=[Verificacao(**v) for v in linhas])
