"""QA-02: o OpenAPI publicado é o arquivo versionado, e toda resposta o respeita."""

import json
from pathlib import Path

import pytest
import schemathesis
from fastapi.testclient import TestClient
from hypothesis import settings

from rastro_app.main import app

CONTRATO = Path(__file__).parents[2] / "contratos" / "openapi.json"


def test_openapi_publicado_e_o_versionado() -> None:
    gerado = json.dumps(app.openapi(), ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    assert CONTRATO.read_text() == gerado, (
        "O contrato mudou. Regenere com: uv run python -m rastro_app.contrato"
    )


@pytest.fixture(scope="session")
def esquema(cliente: TestClient) -> object:
    return schemathesis.openapi.from_asgi("/openapi.json", app)


schema = schemathesis.pytest.from_fixture("esquema")


@schema.parametrize()
@settings(max_examples=25, deadline=None)
def test_respostas_conforme_o_contrato(case: schemathesis.Case) -> None:
    case.call_and_validate()


def test_regrava_o_contrato(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from rastro_app import contrato

    monkeypatch.setattr(contrato, "DESTINO", tmp_path / "openapi.json")
    contrato.main()
    assert (tmp_path / "openapi.json").read_text() == CONTRATO.read_text()
