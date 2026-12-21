"""Banco de teste do núcleo, com um duplo do contrato publicado pela ingestão.

O núcleo só conhece as views `ingestao.emenda_por_lote` e `ingestao.emenda_vigente`.
Aqui elas são tabelas e views simples com as mesmas colunas: o teste não importa o
módulo ingestao, e uma mudança no contrato quebra este duplo de propósito.
"""

import os
from collections.abc import Callable, Iterator
from datetime import UTC, date, datetime, timedelta
from typing import Any

import psycopg
import pytest

from rastro_nucleo.bd import migrar, rebaixar

IMAGEM_POSTGRES = "postgres@sha256:f2f98726820d0342055351c6e9d36e705f5bfffb3dd53ff556325114b08afb6d"

DUPLO = """
DO $$ BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'rastro_leitura') THEN
        CREATE ROLE rastro_leitura NOLOGIN;
    END IF;
END $$;
CREATE SCHEMA ingestao;
CREATE TABLE ingestao.duplo_emenda (
    lote_id bigint NOT NULL, data_referencia date NOT NULL, publicado_em timestamptz NOT NULL,
    codigo text NOT NULL, ano smallint NOT NULL, municipio_codigo_ibge char(7),
    fonte_id smallint NOT NULL DEFAULT 1, arquivo text NOT NULL DEFAULT 'EmendasParlamentares.csv',
    linha integer NOT NULL DEFAULT 1, extraido_em timestamptz NOT NULL DEFAULT now(),
    codigo_oficial boolean NOT NULL DEFAULT true, tipo_emenda text NOT NULL
        DEFAULT 'individual_finalidade_definida',
    autor_tipo text NOT NULL DEFAULT 'individual', autor_codigo text DEFAULT '1234',
    autor_nome text DEFAULT 'FULANO', abrangencia text NOT NULL DEFAULT 'municipal',
    localidade text NOT NULL DEFAULT 'JOÃO PESSOA - PB', funcao_codigo text NOT NULL DEFAULT '10',
    funcao_nome text NOT NULL DEFAULT 'Saúde', subfuncao_codigo text NOT NULL DEFAULT '301',
    subfuncao_nome text NOT NULL DEFAULT 'Atenção básica', acao_codigo text NOT NULL DEFAULT '2E89',
    acao_nome text NOT NULL DEFAULT 'Incremento', empenhado_centavos bigint NOT NULL DEFAULT 0,
    liquidado_centavos bigint NOT NULL DEFAULT 0, pago_centavos bigint NOT NULL DEFAULT 0,
    rap_inscrito_centavos bigint NOT NULL DEFAULT 0,
    rap_cancelado_centavos bigint NOT NULL DEFAULT 0,
    rap_pago_centavos bigint NOT NULL DEFAULT 0
);
CREATE TABLE ingestao.duplo_vigente (lote_id bigint NOT NULL);
CREATE VIEW ingestao.emenda_por_lote AS SELECT * FROM ingestao.duplo_emenda;
CREATE VIEW ingestao.emenda_vigente AS
    SELECT e.* FROM ingestao.duplo_emenda e JOIN ingestao.duplo_vigente v USING (lote_id);
GRANT USAGE ON SCHEMA ingestao TO rastro_leitura;
GRANT SELECT ON ingestao.emenda_por_lote, ingestao.emenda_vigente TO rastro_leitura;
"""


@pytest.fixture(scope="session")
def url_bd() -> Iterator[str]:
    url = os.environ.get("RASTRO_TEST_DATABASE_URL")
    if url:
        yield url
        return
    from testcontainers.community.postgres import PostgresContainer

    with PostgresContainer(IMAGEM_POSTGRES, driver="psycopg") as pg:
        yield pg.get_connection_url()


@pytest.fixture(scope="session")
def dsn(url_bd: str) -> str:
    return url_bd.replace("postgresql+psycopg://", "postgresql://", 1)


@pytest.fixture
def bd(url_bd: str, dsn: str) -> Iterator[str]:
    with psycopg.connect(dsn, autocommit=True) as c:
        c.execute("DROP SCHEMA IF EXISTS ingestao CASCADE")
        c.execute(DUPLO)
    migrar(url_bd)
    yield url_bd
    rebaixar(url_bd)
    with psycopg.connect(dsn, autocommit=True) as c:
        c.execute("DROP SCHEMA ingestao CASCADE")


@pytest.fixture
def banco(bd: str, dsn: str) -> Iterator[psycopg.Connection]:
    with psycopg.connect(dsn, autocommit=True) as c:
        yield c


@pytest.fixture
def leitor(bd: str, dsn: str) -> Iterator[psycopg.Connection]:
    with psycopg.connect(dsn, autocommit=True) as c:
        c.execute("SET ROLE rastro_leitura")
        yield c


Publicar = Callable[[int, list[dict[str, Any]]], None]


@pytest.fixture
def publicar(banco: psycopg.Connection) -> Publicar:
    """Publica um lote no duplo e o torna vigente. Lotes com id maior saem depois."""

    def _publicar(lote_id: int, emendas: list[dict[str, Any]]) -> None:
        quando = datetime(2026, 1, 1, tzinfo=UTC) + timedelta(days=lote_id)
        for e in emendas:
            linha = {"ano": 2025, "municipio_codigo_ibge": "2507507", **e}
            colunas = ", ".join(["lote_id", "data_referencia", "publicado_em", *linha])
            marcas = ", ".join(["%s"] * (3 + len(linha)))
            banco.execute(
                f"INSERT INTO ingestao.duplo_emenda ({colunas}) VALUES ({marcas})",
                [lote_id, date(2026, 1, 1) + timedelta(days=lote_id), quando, *linha.values()],
            )
        banco.execute("DELETE FROM ingestao.duplo_vigente")
        banco.execute("INSERT INTO ingestao.duplo_vigente VALUES (%s)", (lote_id,))

    return _publicar
