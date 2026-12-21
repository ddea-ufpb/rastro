import psycopg
import pytest

from rastro_nucleo.bd import migrar, rebaixar


def test_sobe_desce_sobe(bd: str, dsn: str) -> None:
    def catalogo() -> list[tuple]:
        with psycopg.connect(dsn) as c:
            return c.execute(
                "SELECT c.relname, c.relkind FROM pg_class c JOIN pg_namespace n"
                " ON n.oid = c.relnamespace WHERE n.nspname = 'nucleo' ORDER BY 1"
            ).fetchall()

    antes = catalogo()
    rebaixar(bd)
    assert [r for r in catalogo() if not r[0].startswith("alembic_version")] == []
    migrar(bd)
    assert catalogo() == antes


def test_cli(bd: str, monkeypatch: pytest.MonkeyPatch) -> None:
    from rastro_nucleo.bd.__main__ import main

    monkeypatch.delenv("RASTRO_DATABASE_URL", raising=False)
    assert main(["upgrade"]) == 2
    monkeypatch.setenv("RASTRO_DATABASE_URL", bd)
    assert main(["downgrade"]) == 2  # sem confirmação
    assert main(["current"]) == 0
    assert main(["downgrade", "--sim-apagar-dados"]) == 0
    assert main(["upgrade"]) == 0
