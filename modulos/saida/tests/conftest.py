"""Banco de teste da saída, com um duplo do contrato do núcleo.

A saída só conhece nucleo.lote_publicado, nucleo.emenda_vigente e
nucleo.mudancas_do_lote(). Aqui eles leem tabelas simples preenchidas pelo teste.
"""

import os
from collections.abc import Callable, Iterator
from datetime import UTC, datetime, timedelta

import psycopg
import pytest

from rastro_saida.bd import migrar, rebaixar

IMAGEM_POSTGRES = "postgres@sha256:f2f98726820d0342055351c6e9d36e705f5bfffb3dd53ff556325114b08afb6d"

DUPLO = """
DO $$ BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'rastro_leitura') THEN
        CREATE ROLE rastro_leitura NOLOGIN;
    END IF;
END $$;
CREATE SCHEMA nucleo;
CREATE SCHEMA IF NOT EXISTS ingestao;
CREATE TABLE IF NOT EXISTS ingestao.municipio (codigo_ibge char(7) PRIMARY KEY, nome text);
INSERT INTO ingestao.municipio VALUES ('2507507', 'João Pessoa'), ('2504009', 'Campina Grande')
    ON CONFLICT DO NOTHING;
GRANT USAGE ON SCHEMA ingestao TO rastro_leitura;
GRANT SELECT ON ingestao.municipio TO rastro_leitura;
CREATE TABLE nucleo.duplo_lote (lote_id bigint PRIMARY KEY, publicado_em timestamptz NOT NULL);
CREATE TABLE nucleo.duplo_vigente (lote_id bigint NOT NULL);
CREATE TABLE nucleo.duplo_mudanca (
    lote_id bigint, codigo text, municipio_antes char(7), municipio_depois char(7),
    tipo text, campo text, antes text, depois text
);
CREATE VIEW nucleo.lote_publicado AS SELECT lote_id, publicado_em FROM nucleo.duplo_lote;
CREATE VIEW nucleo.emenda_vigente AS SELECT lote_id FROM nucleo.duplo_vigente;
CREATE FUNCTION nucleo.mudancas_do_lote(p bigint) RETURNS TABLE (
    lote_id bigint, codigo text, municipio_antes char(7), municipio_depois char(7),
    tipo text, campo text, antes text, depois text
) LANGUAGE sql STABLE AS $$ SELECT * FROM nucleo.duplo_mudanca WHERE lote_id = p $$;
GRANT USAGE ON SCHEMA nucleo TO rastro_leitura;
GRANT SELECT ON nucleo.lote_publicado, nucleo.emenda_vigente, nucleo.duplo_mudanca
    TO rastro_leitura;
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
        c.execute("DROP SCHEMA IF EXISTS nucleo CASCADE")
        c.execute(DUPLO)
    migrar(url_bd)
    with psycopg.connect(dsn, autocommit=True) as c:
        # Na implantação, a API herda os dois papéis (implantacao/postgres/01-papeis.sh).
        c.execute(
            "DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'rastro_api_teste')"
            " THEN CREATE ROLE rastro_api_teste NOLOGIN IN ROLE rastro_leitura,"
            " rastro_assinatura; END IF; END $$"
        )
    yield url_bd
    rebaixar(url_bd)
    with psycopg.connect(dsn, autocommit=True) as c:
        c.execute("DROP SCHEMA nucleo CASCADE")


@pytest.fixture
def api(bd: str, dsn: str) -> Iterator[Callable[[], psycopg.Connection]]:
    """Conexões com o papel da API."""
    abertas: list[psycopg.Connection] = []

    def _abrir() -> psycopg.Connection:
        c = psycopg.connect(dsn, autocommit=True)
        c.execute("SET ROLE rastro_api_teste")
        abertas.append(c)
        return c

    yield _abrir
    for c in abertas:
        c.close()


@pytest.fixture
def banco(bd: str, dsn: str) -> Iterator[psycopg.Connection]:
    with psycopg.connect(dsn, autocommit=True) as c:
        yield c


Publicar = Callable[..., None]


@pytest.fixture
def publicar(banco: psycopg.Connection) -> Publicar:
    """Publica o lote no duplo, o torna vigente e registra as mudanças dele."""

    def _publicar(lote_id: int, *mudancas: tuple) -> None:
        quando = datetime(2026, 1, 1, tzinfo=UTC) + timedelta(days=lote_id)
        banco.execute("INSERT INTO nucleo.duplo_lote VALUES (%s, %s)", (lote_id, quando))
        banco.execute("DELETE FROM nucleo.duplo_vigente")
        banco.execute("INSERT INTO nucleo.duplo_vigente VALUES (%s)", (lote_id,))
        for m in mudancas:
            banco.execute(
                "INSERT INTO nucleo.duplo_mudanca VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
                (lote_id, *m),
            )

    return _publicar
