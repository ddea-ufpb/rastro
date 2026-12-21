"""O comando de migração e o pool criado a partir do ambiente."""

import pytest
from fastapi.testclient import TestClient

from rastro_app import main as principal
from rastro_app.migrar import main as migrar


def test_migrar_sem_url(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture) -> None:
    monkeypatch.delenv("RASTRO_DATABASE_URL", raising=False)
    assert migrar() == 2
    assert "RASTRO_DATABASE_URL" in capsys.readouterr().err


def test_pool_vem_do_ambiente(banco: str, monkeypatch: pytest.MonkeyPatch) -> None:
    """Com RASTRO_DATABASE_URL o app abre o próprio pool, sem conexão mínima."""
    monkeypatch.setenv("RASTRO_DATABASE_URL", banco.replace("://", "+psycopg://", 1))
    guardado = getattr(principal.app.state, "pool", None)
    if guardado is not None:
        del principal.app.state.pool
    try:
        with TestClient(principal.app) as c:
            assert principal.app.state.pool.min_size == 0
            assert c.get("/api/v1/termos").status_code == 200
    finally:
        del principal.app.state.pool
        if guardado is not None:
            principal.app.state.pool = guardado
