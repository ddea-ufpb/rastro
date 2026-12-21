"""API do núcleo (/api/v1): tradução dos termos e o que mudou entre lotes.

O app entrega a conexão em `request.app.state.pool`.
"""

from collections.abc import Iterator
from datetime import datetime
from typing import Annotated

import psycopg
from fastapi import APIRouter, Depends, HTTPException, Path, Query, Request
from psycopg.rows import dict_row
from pydantic import BaseModel

router = APIRouter(prefix="/api/v1")


def conexao(request: Request) -> Iterator[psycopg.Connection]:
    with request.app.state.pool.connection() as c:
        c.row_factory = dict_row
        yield c


Conexao = Annotated[psycopg.Connection, Depends(conexao)]


class Erro(BaseModel):
    detail: str


class Termo(BaseModel):
    slug: str
    estado: str | None
    termo_oficial: str
    traducao: str
    explicacao: str
    fonte_titulo: str
    fonte_url: str


class Traducao(BaseModel):
    versao: int
    publicada_em: datetime
    responsavel: str
    aprovada_por: str
    nota: str
    itens: list[Termo]


class Mudanca(BaseModel):
    id_emenda: str
    ano: int
    municipio_antes: str | None
    municipio_depois: str | None
    tipo: str
    campo: str
    antes: str | None
    depois: str | None


class Mudancas(BaseModel):
    lote_id: int
    lote_anterior_id: int | None
    data_referencia: str
    itens: list[Mudanca]


CAMPOS_TERMO = "slug, estado, termo_oficial, traducao, explicacao, fonte_titulo, fonte_url"


@router.get("/termos", tags=["termos"], response_model=Traducao)
def listar_termos(c: Conexao) -> Traducao:
    """A tabela de tradução vigente, com a fonte de cada termo (N-03)."""
    versao = c.execute(
        "SELECT versao, publicada_em, responsavel, aprovada_por, nota FROM nucleo.traducao"
        " ORDER BY versao DESC LIMIT 1"
    ).fetchone()
    termos = c.execute(f"SELECT {CAMPOS_TERMO} FROM nucleo.termo_vigente ORDER BY ordem").fetchall()
    return Traducao(**versao, itens=[Termo(**t) for t in termos])


@router.get(
    "/termos/{slug}",
    tags=["termos"],
    response_model=Termo,
    responses={404: {"model": Erro, "description": "Termo inexistente"}},
)
def obter_termo(
    c: Conexao, slug: Annotated[str, Path(pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$", max_length=60)]
) -> Termo:
    t = c.execute(
        f"SELECT {CAMPOS_TERMO} FROM nucleo.termo_vigente WHERE slug = %s", (slug,)
    ).fetchone()
    if t is None:
        raise HTTPException(404, "Termo não encontrado.")
    return Termo(**t)


@router.get(
    "/mudancas",
    tags=["mudancas"],
    response_model=Mudancas,
    responses={
        404: {"model": Erro, "description": "Lote não publicado"},
        503: {"model": Erro, "description": "Ainda não há dados publicados"},
    },
)
def listar_mudancas(
    c: Conexao,
    lote: Annotated[int | None, Query(ge=1)] = None,
    municipio: Annotated[str | None, Query(pattern=r"^25[0-9]{5}$")] = None,
) -> Mudancas:
    """O que mudou no lote (padrão: o vigente) em relação ao publicado antes dele."""
    if lote is None:
        vigente = c.execute("SELECT lote_id FROM nucleo.emenda_vigente LIMIT 1").fetchone()
        if vigente is None:
            raise HTTPException(503, "Ainda não há dados publicados.")
        lote = vigente["lote_id"]
    par = c.execute(
        "SELECT lote_id, lote_anterior_id, data_referencia FROM nucleo.lote_publicado"
        " WHERE lote_id = %s",
        (lote,),
    ).fetchone()
    if par is None:
        raise HTTPException(404, "Lote não publicado.")
    filtro = " WHERE %(m)s IN (municipio_antes, municipio_depois)" if municipio else ""
    itens = c.execute(
        "SELECT codigo AS id_emenda, ano, municipio_antes, municipio_depois, tipo, campo,"
        f" antes, depois FROM nucleo.mudancas_do_lote(%(l)s){filtro}"
        " ORDER BY tipo, codigo, campo",
        {"l": lote, "m": municipio},
    ).fetchall()
    return Mudancas(
        lote_id=par["lote_id"],
        lote_anterior_id=par["lote_anterior_id"],
        data_referencia=par["data_referencia"].isoformat(),
        itens=[Mudanca(**i) for i in itens],
    )
