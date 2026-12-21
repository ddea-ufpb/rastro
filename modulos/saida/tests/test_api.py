"""Rotas de assinatura sobre o banco migrado e o duplo do núcleo."""

from collections.abc import Iterator
from typing import TYPE_CHECKING

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from psycopg_pool import ConnectionPool

from rastro_saida.api import router

if TYPE_CHECKING:
    from conftest import Publicar


JP = "2507507"


@pytest.fixture
def cliente(bd: str, dsn: str) -> Iterator[TestClient]:
    app = FastAPI()
    app.include_router(router)
    app.state.pool = ConnectionPool(
        dsn, min_size=0, max_size=2, kwargs={"options": "-c role=rastro_api_teste"}
    )
    with TestClient(app) as c:
        yield c
    app.state.pool.close()


def test_sem_lote(cliente: TestClient) -> None:
    r = cliente.post("/api/v1/assinaturas", json={"municipio_codigo_ibge": JP})
    assert r.status_code == 503


def test_ciclo_completo(cliente: TestClient, publicar: "Publicar") -> None:
    publicar(1)
    criada = cliente.post(
        "/api/v1/assinaturas", json={"municipio_codigo_ibge": JP, "limiar_reais": 100}
    ).json()
    assert criada["limiar_reais"] == 100 and len(criada["chave"]) >= 16
    chave = {"Chave-Assinatura": criada["chave"]}
    publicar(2, ("202512340001", JP, JP, "valor", "pago", "0", "50000"))
    painel = cliente.get("/api/v1/assinaturas/avisos", headers=chave).json()
    assert painel["limiar_reais"] == 100
    assert [(a["id_emenda"], a["novo"]) for a in painel["avisos"]] == [("202512340001", True)]
    de_novo = cliente.get("/api/v1/assinaturas/avisos", headers=chave).json()
    assert [a["novo"] for a in de_novo["avisos"]] == [False]
    assert cliente.delete("/api/v1/assinaturas", headers=chave).status_code == 204
    assert cliente.get("/api/v1/assinaturas/avisos", headers=chave).status_code == 404
    assert cliente.delete("/api/v1/assinaturas", headers=chave).status_code == 404


def test_entrada_invalida(cliente: TestClient, publicar: "Publicar") -> None:
    publicar(1)
    fora = cliente.post("/api/v1/assinaturas", json={"municipio_codigo_ibge": "2599999"})
    assert fora.status_code == 404
    sem_limiar = cliente.post("/api/v1/assinaturas", json={"municipio_codigo_ibge": JP}).json()
    assert sem_limiar["limiar_reais"] is None
    sem_chave = cliente.get("/api/v1/assinaturas/avisos")
    assert sem_chave.status_code == 422
    curta = cliente.get("/api/v1/assinaturas/avisos", headers={"Chave-Assinatura": "x"})
    assert curta.status_code == 422
