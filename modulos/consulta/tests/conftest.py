"""Banco de teste da consulta, com duplos dos contratos que ela lê.

A consulta só conhece nucleo.emenda_por_lote, nucleo.emenda_vigente,
nucleo.lote_publicado, nucleo.termo_vigente, ingestao.municipio e
ingestao.verificacao. Aqui são tabelas simples com as mesmas colunas: o teste não
importa os outros módulos, e uma mudança de contrato quebra este duplo de propósito.
"""

import os
from collections.abc import Callable, Iterator
from datetime import UTC, date, datetime
from typing import Any

import psycopg
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from psycopg_pool import ConnectionPool

from rastro_consulta.api import router

IMAGEM_POSTGRES = "postgres@sha256:f2f98726820d0342055351c6e9d36e705f5bfffb3dd53ff556325114b08afb6d"

DUPLO = """
DO $$ BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'rastro_leitura') THEN
        CREATE ROLE rastro_leitura NOLOGIN;
    END IF;
END $$;
DROP SCHEMA IF EXISTS nucleo CASCADE;
DROP SCHEMA IF EXISTS ingestao CASCADE;
CREATE SCHEMA nucleo;
CREATE SCHEMA ingestao;
CREATE TABLE ingestao.municipio (codigo_ibge char(7) PRIMARY KEY, nome text NOT NULL);
INSERT INTO ingestao.municipio VALUES ('2507507', 'João Pessoa'), ('2504009', 'Campina Grande'),
    ('2513703', 'Santa Rita');
CREATE TABLE ingestao.verificacao (
    id bigint GENERATED ALWAYS AS IDENTITY, iniciada_em timestamptz NOT NULL DEFAULT now(),
    resultado text NOT NULL, motivo text, lote_id bigint
);
CREATE TABLE nucleo.duplo_emenda (
    lote_id bigint NOT NULL, data_referencia date NOT NULL DEFAULT '2026-12-11',
    codigo text NOT NULL, codigo_oficial boolean NOT NULL DEFAULT true,
    ano smallint NOT NULL DEFAULT 2025, autor_nome text DEFAULT 'FULANO',
    autor_tipo text NOT NULL DEFAULT 'individual', autor_codigo text DEFAULT '1234',
    tipo_emenda text NOT NULL DEFAULT 'individual_finalidade_definida',
    funcao_nome text NOT NULL DEFAULT 'Saúde',
    subfuncao_nome text NOT NULL DEFAULT 'Atenção básica',
    acao_nome text NOT NULL DEFAULT 'Incremento', abrangencia text NOT NULL DEFAULT 'municipal',
    municipio_codigo_ibge char(7) DEFAULT '2507507',
    localidade text NOT NULL DEFAULT 'JOÃO PESSOA - PB', estado text NOT NULL DEFAULT 'empenhada',
    empenhado_centavos bigint NOT NULL DEFAULT 0, liquidado_centavos bigint NOT NULL DEFAULT 0,
    pago_centavos bigint NOT NULL DEFAULT 0, rap_inscrito_centavos bigint NOT NULL DEFAULT 0,
    rap_cancelado_centavos bigint NOT NULL DEFAULT 0, rap_pago_centavos bigint NOT NULL DEFAULT 0,
    arquivo text NOT NULL DEFAULT 'EmendasParlamentares.csv', linha integer NOT NULL DEFAULT 2,
    extraido_em timestamptz NOT NULL DEFAULT '2026-12-11 06:00+00'
);
CREATE TABLE nucleo.duplo_vigente (lote_id bigint NOT NULL);
CREATE TABLE nucleo.lote_publicado (
    lote_id bigint PRIMARY KEY, data_referencia date NOT NULL, publicado_em timestamptz NOT NULL,
    lote_anterior_id bigint, emendas bigint NOT NULL
);
CREATE TABLE nucleo.termo_vigente (
    slug text, estado text, ordem int, termo_oficial text, traducao text, explicacao text,
    fonte_titulo text, fonte_url text
);
INSERT INTO nucleo.termo_vigente
SELECT replace(e, '_', '-'), e, n, 'Oficial ' || e, 'Tradução ' || e, 'Explica ' || e,
    'Glossário', 'https://exemplo.gov.br/' || e
FROM unnest(ARRAY['paga', 'paga_em_parte', 'cancelada', 'liquidada', 'empenhada',
    'sem_execucao']) WITH ORDINALITY AS t(e, n);
CREATE TABLE ingestao.favorecido_por_lote (
    lote_id bigint NOT NULL, codigo text NOT NULL, ano_mes date NOT NULL,
    favorecido_codigo text NOT NULL DEFAULT '08778326000156',
    favorecido_nome text NOT NULL DEFAULT 'FUNDO MUNICIPAL DE SAUDE',
    categoria text NOT NULL DEFAULT 'prefeitura_ou_fundo_municipal',
    uf char(2) DEFAULT 'PB', municipio_nome text DEFAULT 'JOAO PESSOA',
    valor_centavos bigint NOT NULL
);
CREATE TABLE ingestao.favorecido_nao_identificado_por_lote (
    lote_id bigint NOT NULL, codigo text NOT NULL, motivo text NOT NULL,
    pagamentos bigint NOT NULL, valor_centavos bigint NOT NULL
);
CREATE VIEW nucleo.emenda_por_lote AS SELECT * FROM nucleo.duplo_emenda;
CREATE VIEW nucleo.emenda_vigente AS
    SELECT e.* FROM nucleo.duplo_emenda e JOIN nucleo.duplo_vigente v USING (lote_id);
GRANT USAGE ON SCHEMA nucleo, ingestao TO rastro_leitura;
GRANT SELECT ON ALL TABLES IN SCHEMA nucleo, ingestao TO rastro_leitura;
"""


@pytest.fixture(scope="session")
def dsn() -> Iterator[str]:
    url = os.environ.get("RASTRO_TEST_DATABASE_URL")
    if url:
        yield url.replace("postgresql+psycopg://", "postgresql://", 1)
        return
    from testcontainers.community.postgres import PostgresContainer

    with PostgresContainer(IMAGEM_POSTGRES, driver="psycopg") as pg:
        yield pg.get_connection_url().replace("postgresql+psycopg://", "postgresql://", 1)


@pytest.fixture
def banco(dsn: str) -> Iterator[psycopg.Connection]:
    with psycopg.connect(dsn, autocommit=True) as c:
        c.execute(DUPLO)
        yield c


Publicar = Callable[[int, list[dict[str, Any]]], None]


@pytest.fixture
def publicar(banco: psycopg.Connection) -> Publicar:
    """Publica o lote no duplo e o torna vigente."""

    def _publicar(lote_id: int, emendas: list[dict[str, Any]]) -> None:
        for e in emendas:
            linha = {"lote_id": lote_id, **e}
            banco.execute(
                f"INSERT INTO nucleo.duplo_emenda ({', '.join(linha)})"
                f" VALUES ({', '.join(['%s'] * len(linha))})",
                list(linha.values()),
            )
        banco.execute(
            "INSERT INTO nucleo.lote_publicado VALUES (%s, %s, %s, NULL, %s)",
            (
                lote_id,
                date(2026, 12, 10 + lote_id),
                datetime(2026, 12, 20, tzinfo=UTC),
                len(emendas),
            ),
        )
        banco.execute("DELETE FROM nucleo.duplo_vigente")
        banco.execute("INSERT INTO nucleo.duplo_vigente VALUES (%s)", (lote_id,))

    return _publicar


@pytest.fixture
def cliente(banco: psycopg.Connection, dsn: str) -> Iterator[TestClient]:
    """A API com o papel de leitura, como a implantação dá ao login rastro_api."""
    app = FastAPI()
    app.include_router(router)
    app.state.pool = ConnectionPool(
        dsn, min_size=0, max_size=2, kwargs={"options": "-c role=rastro_leitura"}
    )
    with TestClient(app) as c:
        yield c
    app.state.pool.close()
