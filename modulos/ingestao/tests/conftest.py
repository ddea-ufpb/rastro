"""Banco de teste: PostgreSQL 16 real (testcontainers) ou RASTRO_TEST_DATABASE_URL."""

import os
from collections.abc import Callable, Iterator

import psycopg
import pytest

from rastro_ingestao.bd import migrar, rebaixar

# postgres:16.16-alpine, fixado por digest.
IMAGEM_POSTGRES = "postgres@sha256:f2f98726820d0342055351c6e9d36e705f5bfffb3dd53ff556325114b08afb6d"


@pytest.fixture(scope="session")
def url_bd() -> Iterator[str]:
    """URL SQLAlchemy (postgresql+psycopg://...) do banco de teste."""
    url = os.environ.get("RASTRO_TEST_DATABASE_URL")
    if url:
        yield url
        return
    from testcontainers.community.postgres import PostgresContainer

    with PostgresContainer(IMAGEM_POSTGRES, driver="psycopg") as pg:
        yield pg.get_connection_url()


@pytest.fixture(scope="session")
def dsn(url_bd: str) -> str:
    """Mesma URL, no formato que o psycopg aceita."""
    return url_bd.replace("postgresql+psycopg://", "postgresql://", 1)


@pytest.fixture
def bd(url_bd: str) -> Iterator[str]:
    """Schema ingestao migrado até head; desfeito ao final de cada teste."""
    migrar(url_bd)
    yield url_bd
    rebaixar(url_bd)


Conectar = Callable[..., psycopg.Connection]


@pytest.fixture
def conectar(bd: str, dsn: str) -> Iterator[Conectar]:
    """Abre conexões (autocommit por padrão), opcionalmente com SET ROLE."""
    abertas: list[psycopg.Connection] = []

    def _abrir(papel: str | None = None, autocommit: bool = True) -> psycopg.Connection:
        conexao = psycopg.connect(dsn, autocommit=autocommit)
        abertas.append(conexao)
        if papel:
            conexao.execute(f"SET ROLE {papel}")
            if not autocommit:
                conexao.commit()
        return conexao

    yield _abrir
    for conexao in abertas:
        conexao.close()


class Dados:
    """Atalhos SQL para montar cenários (os testes escrevem SQL direto, sem código de carga)."""

    def __init__(self, conexao: psycopg.Connection) -> None:
        self.c = conexao

    def fonte(self, nome: str = "portal") -> int:
        return self.c.execute(
            "INSERT INTO ingestao.fonte (nome, url_download) VALUES (%s, %s) RETURNING id",
            (nome, f"https://exemplo.gov.br/{nome}.zip"),
        ).fetchone()[0]

    def lote(self, fonte_id: int, sha256: str | None = None) -> int:
        return self.c.execute(
            "INSERT INTO ingestao.lote (fonte_id, status, arquivo_nome, sha256, data_referencia)"
            " VALUES (%s, 'em_andamento', 'emendas.zip', %s, DATE '2026-11-30') RETURNING id",
            (fonte_id, sha256),
        ).fetchone()[0]

    def emenda(self, lote_id: int, fonte_id: int, codigo: str, linha: int = 1) -> None:
        self.c.execute(
            "INSERT INTO ingestao.emenda"
            " (lote_id, codigo, ano, municipio_codigo_ibge, fonte_id, arquivo, linha, extraido_em)"
            " VALUES (%s, %s, 2025, '2507507', %s, 'emendas.csv', %s, now())",
            (lote_id, codigo, fonte_id, linha),
        )

    def validar(self, lote_id: int) -> None:
        self.c.execute("UPDATE ingestao.lote SET status = 'validado' WHERE id = %s", (lote_id,))

    def publicar(self, lote_id: int) -> None:
        self.c.execute(
            "UPDATE ingestao.lote SET status = 'publicado', publicado_em = now() WHERE id = %s",
            (lote_id,),
        )

    def tornar_vigente(self, lote_id: int) -> None:
        self.c.execute(
            "INSERT INTO ingestao.lote_vigente (id, lote_id) VALUES (1, %s)"
            " ON CONFLICT (id) DO UPDATE SET lote_id = EXCLUDED.lote_id, trocado_em = now()",
            (lote_id,),
        )

    def lote_publicado(self, fonte_id: int, sha256: str, n_emendas: int) -> int:
        lote_id = self.lote(fonte_id, sha256)
        for i in range(n_emendas):
            self.emenda(lote_id, fonte_id, f"E{i:04d}", linha=i + 1)
        self.validar(lote_id)
        self.publicar(lote_id)
        return lote_id


@pytest.fixture
def dados(conectar: Conectar) -> Dados:
    return Dados(conectar())
