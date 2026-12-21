"""Rotas de termos e mudanças sobre o banco migrado e o duplo da ingestão."""

from collections.abc import Iterator
from typing import TYPE_CHECKING

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from psycopg_pool import ConnectionPool

from rastro_nucleo.api import router

if TYPE_CHECKING:
    from conftest import Publicar


@pytest.fixture
def cliente(bd: str, dsn: str) -> Iterator[TestClient]:
    app = FastAPI()
    app.include_router(router)
    app.state.pool = ConnectionPool(
        dsn, min_size=0, max_size=2, kwargs={"options": "-c role=rastro_leitura"}
    )
    with TestClient(app) as c:
        yield c
    app.state.pool.close()


def test_termos(cliente: TestClient) -> None:
    t = cliente.get("/api/v1/termos").json()
    assert (t["versao"], len(t["itens"])) == (1, 10)
    assert t["itens"][0]["estado"] == "paga"
    assert t["responsavel"] != t["aprovada_por"]
    liquidada = cliente.get("/api/v1/termos/liquidada").json()
    assert liquidada["fonte_url"].startswith("https://www.congressonacional.leg.br/")
    assert cliente.get("/api/v1/termos/nada").status_code == 404
    assert cliente.get("/api/v1/termos/Com Espaço").status_code == 422


def test_mudancas(cliente: TestClient, publicar: "Publicar") -> None:
    assert cliente.get("/api/v1/mudancas").status_code == 503
    publicar(1, [{"codigo": "202512340001", "empenhado_centavos": 100}])
    publicar(
        2,
        [
            {"codigo": "202512340001", "empenhado_centavos": 100, "pago_centavos": 100},
            {"codigo": "202512340002", "municipio_codigo_ibge": "2504009"},
        ],
    )
    m = cliente.get("/api/v1/mudancas").json()
    assert (m["lote_id"], m["lote_anterior_id"]) == (2, 1)
    assert {(i["id_emenda"], i["campo"]) for i in m["itens"]} == {
        ("202512340001", "estado"),
        ("202512340001", "pago"),
        ("202512340002", "emenda"),
    }
    cg = cliente.get("/api/v1/mudancas", params={"municipio": "2504009"}).json()["itens"]
    assert [i["tipo"] for i in cg] == ["nova"]
    primeiro = cliente.get("/api/v1/mudancas", params={"lote": 1}).json()
    assert primeiro["lote_anterior_id"] is None
    assert cliente.get("/api/v1/mudancas", params={"lote": 9}).status_code == 404
