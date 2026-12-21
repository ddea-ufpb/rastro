"""API da saída (/api/v1/assinaturas): assinar, ver avisos e cancelar.

A chave vai no cabeçalho `Chave-Assinatura`, nunca na URL: assim não fica em log de
acesso nem no histórico do navegador. O app entrega a conexão em `app.state.pool`.
"""

from collections.abc import Iterator
from datetime import datetime
from typing import Annotated

import psycopg
from fastapi import APIRouter, Depends, Header, HTTPException, Request, Response
from psycopg.rows import tuple_row
from pydantic import BaseModel, Field

from rastro_saida.avisos import MunicipioInexistente, SemDados, assinar, avisos, cancelar

router = APIRouter(prefix="/api/v1/assinaturas", tags=["assinaturas"])

Chave = Annotated[str, Header(alias="Chave-Assinatura", min_length=16, max_length=64)]


def conexao(request: Request) -> Iterator[psycopg.Connection]:
    with request.app.state.pool.connection() as c:
        c.row_factory = tuple_row  # o pool é compartilhado com módulos que usam dict_row
        yield c


Conexao = Annotated[psycopg.Connection, Depends(conexao)]


class Erro(BaseModel):
    detail: str


class NovaAssinatura(BaseModel):
    municipio_codigo_ibge: str = Field(pattern=r"^25[0-9]{5}$")
    limiar_reais: int | None = Field(default=None, ge=1, le=1_000_000_000)


class AssinaturaCriada(BaseModel):
    chave: str
    municipio_codigo_ibge: str
    limiar_reais: int | None


class Aviso(BaseModel):
    lote_id: int
    id_emenda: str
    campo: str
    tipo: str
    antes: str | None
    depois: str | None
    gerado_em: datetime
    novo: bool


class Painel(BaseModel):
    municipio_codigo_ibge: str
    limiar_reais: int | None
    criada_em: datetime
    avisos: list[Aviso]


NAO_ENCONTRADA = {404: {"model": Erro, "description": "Chave inexistente ou cancelada"}}


@router.post(
    "",
    status_code=201,
    response_model=AssinaturaCriada,
    responses={
        400: {"model": Erro, "description": "Corpo que não é JSON"},
        404: {"model": Erro, "description": "Município inexistente na PB"},
        503: {"model": Erro, "description": "Ainda não há dados publicados"},
    },
)
def criar(c: Conexao, pedido: NovaAssinatura) -> AssinaturaCriada:
    """Cria a assinatura. A chave aparece só nesta resposta: guarde-a."""
    limiar = pedido.limiar_reais * 100 if pedido.limiar_reais else None
    try:
        a = assinar(c, pedido.municipio_codigo_ibge, limiar)
    except MunicipioInexistente as erro:
        raise HTTPException(404, "Município não encontrado na Paraíba.") from erro
    except SemDados as erro:
        raise HTTPException(503, "Ainda não há dados publicados.") from erro
    return AssinaturaCriada(
        chave=a.chave,
        municipio_codigo_ibge=a.municipio_codigo_ibge,
        limiar_reais=pedido.limiar_reais,
    )


@router.get("/avisos", response_model=Painel, responses=NAO_ENCONTRADA)
def ver_avisos(c: Conexao, chave: Chave) -> Painel:
    """Os avisos da assinatura. Os que surgiram nesta leitura vêm com `novo`."""
    painel = avisos(c, chave)
    if painel is None:
        raise HTTPException(404, "Assinatura não encontrada.")
    limiar = painel["limiar_centavos"]
    return Painel(
        municipio_codigo_ibge=painel["municipio_codigo_ibge"],
        limiar_reais=limiar // 100 if limiar else None,
        criada_em=painel["criada_em"],
        avisos=[Aviso(id_emenda=a.pop("codigo"), **a) for a in painel["avisos"]],
    )


@router.delete("", status_code=204, responses=NAO_ENCONTRADA)
def cancelar_assinatura(c: Conexao, chave: Chave) -> Response:
    """Cancela a assinatura. A chave deixa de valer."""
    if not cancelar(c, chave):
        raise HTTPException(404, "Assinatura não encontrada.")
    return Response(status_code=204)
