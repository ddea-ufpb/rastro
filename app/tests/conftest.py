"""Integração: banco real, migrações dos três módulos e dois lotes importados.

A API conecta com um papel que só herda rastro_leitura e rastro_assinatura, como a
implantação dá ao login rastro_api (implantacao/postgres/01-papeis.sh).
"""

import csv
import io
import os
import zipfile
from collections.abc import Iterator
from datetime import date
from pathlib import Path

import psycopg
import pytest
from fastapi.testclient import TestClient
from psycopg_pool import ConnectionPool

from rastro_app.main import app
from rastro_ingestao import fonte_cgu
from rastro_ingestao.importacao import importar

IMAGEM_POSTGRES = "postgres@sha256:f2f98726820d0342055351c6e9d36e705f5bfffb3dd53ff556325114b08afb6d"

LINHA = {
    "Ano da Emenda": "2025",
    "Tipo de Emenda": "Emenda Individual - Transferências com Finalidade Definida",
    "Código do Autor da Emenda": "1234",
    "Nome do Autor da Emenda": "PARLAMENTAR FICTÍCIO",
    "Localidade de aplicação do recurso": "JOÃO PESSOA - PB",
    "Código Município IBGE": "2507507",
    "Código UF IBGE": fonte_cgu.UF_IBGE_PB,
    "Código Função": "10",
    "Nome Função": "Saúde",
    "Código Subfunção": "301",
    "Nome Subfunção": "Atenção básica",
    "Código Ação": "2E89",
    "Nome Ação": "Ação fictícia",
    "Código Plano Orçamentário": "0000",
    "Valor Empenhado": "1000,00",
    "Valor Liquidado": "0,00",
    "Valor Pago": "0,00",
    "Valor Restos A Pagar Inscritos": "0,00",
    "Valor Restos A Pagar Cancelados": "0,00",
    "Valor Restos A Pagar Pagos": "0,00",
}
SEM_MUNICIPIO = {"Código Município IBGE": "Sem informação"}
ESTADUAL = {"Localidade de aplicação do recurso": "PARAÍBA (UF)", **SEM_MUNICIPIO}
MULTIPLO = {"Localidade de aplicação do recurso": "MÚLTIPLO", **SEM_MUNICIPIO}
CG = {
    "Localidade de aplicação do recurso": "CAMPINA GRANDE - PB",
    "Código Município IBGE": "2504009",
    "Nome Função": "Educação",
    "Código Função": "12",
}

# Lote 1 e lote 2: a emenda 1 passa a ser paga, a 3 some e a 6 aparece.
LOTE_1 = {1: {}, 2: {"Valor Pago": "300,00"}, 3: {}, 4: ESTADUAL, 5: MULTIPLO, 7: CG}
LOTE_2 = {
    1: {"Valor Pago": "1000,00", "Valor Liquidado": "1000,00"},
    2: {"Valor Pago": "300,00"},
    4: ESTADUAL,
    5: MULTIPLO,
    6: {},
    7: CG,
}


# Pagamentos da emenda 2: um fundo municipal (CNPJ) e uma pessoa física (sem nome).
PAGAMENTOS = [
    {
        "Código da Emenda": "202512340002",
        "Ano/Mês": "202605",
        "Código do Favorecido": "08778326000156",
        "Favorecido": "FUNDO MUNICIPAL DE SAUDE DE JOAO PESSOA",
        "Natureza Jurídica": "Fundo Público da Administração Direta Municipal",
        "Tipo Favorecido": "Pessoa Jurídica",
        "UF Favorecido": "PB",
        "Município Favorecido": "JOÃO PESSOA",
        "Valor Recebido": "300,00",
    },
    {
        "Código da Emenda": "202512340002",
        "Ano/Mês": "202605",
        "Código do Favorecido": "***.132.844-**",
        "Favorecido": "FULANA",
        "Natureza Jurídica": "Sem informação",
        "Tipo Favorecido": "Pessoa Fisica",
        "UF Favorecido": "PB",
        "Município Favorecido": "JOÃO PESSOA",
        "Valor Recebido": "50,00",
    },
]


def _csv(nomes: tuple[str, ...], linhas: list[dict[str, str]]) -> bytes:
    texto = io.StringIO(newline="")
    escritor = csv.writer(texto, delimiter=";", quoting=csv.QUOTE_ALL, lineterminator="\r\n")
    escritor.writerow(nomes)
    for linha in linhas:
        escritor.writerow([linha.get(nome, "Não se aplica") for nome in nomes])
    return texto.getvalue().encode("cp1252")


def montar_zip(linhas: dict[int, dict[str, str]], dia: date) -> bytes:
    emendas = [
        {"Código da Emenda": f"20251234{n:04d}", **LINHA, **linha} for n, linha in linhas.items()
    ]
    saida = io.BytesIO()
    with zipfile.ZipFile(saida, "w", zipfile.ZIP_DEFLATED) as z:
        membro = zipfile.ZipInfo(fonte_cgu.CSV_EMENDAS, (dia.year, dia.month, dia.day, 6, 0, 0))
        z.writestr(membro, _csv(fonte_cgu.COLUNAS_EXIGIDAS, emendas))
        z.writestr(fonte_cgu.CSV_FAVORECIDOS, _csv(fonte_cgu.COLUNAS_FAVORECIDO, PAGAMENTOS))
    return saida.getvalue()


@pytest.fixture(scope="session")
def dsn() -> Iterator[str]:
    url = os.environ.get("RASTRO_TEST_DATABASE_URL")
    if url:
        yield url.replace("postgresql+psycopg://", "postgresql://", 1)
        return
    from testcontainers.community.postgres import PostgresContainer

    with PostgresContainer(IMAGEM_POSTGRES, driver="psycopg") as pg:
        yield pg.get_connection_url().replace("postgresql+psycopg://", "postgresql://", 1)


@pytest.fixture(scope="session")
def banco(dsn: str, tmp_path_factory: pytest.TempPathFactory) -> str:
    """Migrado e com os dois lotes publicados. Os testes só leem ou assinam."""
    from rastro_app.migrar import main as migrar

    os.environ["RASTRO_DATABASE_URL"] = dsn
    assert migrar() == 0
    with psycopg.connect(dsn, autocommit=True) as c:
        c.execute(
            "DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'api_teste')"
            " THEN CREATE ROLE api_teste NOLOGIN IN ROLE rastro_leitura, rastro_assinatura;"
            " CREATE ROLE carga_teste NOLOGIN IN ROLE rastro_carga; END IF; END $$"
        )
    pasta: Path = tmp_path_factory.mktemp("zips")
    carga = psycopg.conninfo.make_conninfo(dsn, options="-c role=carga_teste")
    for n, (linhas, dia) in enumerate(
        [(LOTE_1, date(2026, 12, 10)), (LOTE_2, date(2026, 12, 11))], start=1
    ):
        arquivo = pasta / f"lote{n}.zip"
        arquivo.write_bytes(montar_zip(linhas, dia))
        r = importar(carga, arquivo, dia, hoje=date(2026, 12, 20))
        assert r.saida == 0, r.relatorio
    return dsn


@pytest.fixture(scope="session")
def cliente(banco: str) -> Iterator[TestClient]:
    app.state.pool = ConnectionPool(
        banco, min_size=0, max_size=4, kwargs={"options": "-c role=api_teste"}, open=False
    )
    with TestClient(app) as c:
        yield c
    del app.state.pool
