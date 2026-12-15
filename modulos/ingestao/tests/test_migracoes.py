"""AC-1: migração reversível, isolada no schema ingestao, concorrente e com trava na CLI."""

import os
import subprocess
import sys

import psycopg
import pytest

from rastro_ingestao.bd import migrar, rebaixar, versao_atual
from rastro_ingestao.bd.__main__ import main


def _objetos_ingestao(dsn: str) -> list[str]:
    with psycopg.connect(dsn) as c:
        linhas = c.execute(
            """
            SELECT c.relname FROM pg_class c
            JOIN pg_namespace n ON n.oid = c.relnamespace
            WHERE n.nspname = 'ingestao'
            UNION ALL
            SELECT p.proname FROM pg_proc p
            JOIN pg_namespace n ON n.oid = p.pronamespace
            WHERE n.nspname = 'ingestao'
            ORDER BY 1
            """
        ).fetchall()
    return [linha[0] for linha in linhas]


def _papeis(dsn: str) -> set[str]:
    with psycopg.connect(dsn) as c:
        linhas = c.execute(
            "SELECT rolname FROM pg_roles WHERE rolname IN ('rastro_carga', 'rastro_leitura')"
        ).fetchall()
    return {linha[0] for linha in linhas}


def _versoes(dsn: str) -> list[str]:
    with psycopg.connect(dsn) as c:
        return [r[0] for r in c.execute("SELECT version_num FROM ingestao.alembic_version")]


def test_head_base_head(url_bd: str, dsn: str) -> None:
    migrar(url_bd)
    assert _versoes(dsn) == ["0003"]
    with psycopg.connect(dsn) as c:
        em_public = c.execute("SELECT to_regclass('public.alembic_version')").fetchone()[0]
    assert em_public is None

    rebaixar(url_bd)
    # Só sobra a tabela de versão do próprio Alembic (vazia) e o índice da PK dela.
    assert _objetos_ingestao(dsn) == ["alembic_version", "alembic_version_pkc"]
    assert _versoes(dsn) == []
    assert _papeis(dsn) == {"rastro_carga", "rastro_leitura"}

    migrar(url_bd)
    assert _versoes(dsn) == ["0003"]
    rebaixar(url_bd)


def _retrato(dsn: str) -> list[tuple]:
    """Colunas, constraints, triggers, views e privilégios do schema ingestao."""
    with psycopg.connect(dsn) as c:
        return c.execute(
            """
            SELECT 'coluna', table_name || '.' || column_name, data_type || is_nullable
              FROM information_schema.columns WHERE table_schema = 'ingestao'
            UNION ALL
            SELECT 'constraint', conrelid::regclass || '.' || conname, pg_get_constraintdef(oid)
              FROM pg_constraint WHERE connamespace = 'ingestao'::regnamespace
            UNION ALL
            SELECT 'trigger', tgrelid::regclass || '.' || tgname, pg_get_triggerdef(t.oid)
              FROM pg_trigger t JOIN pg_class k ON k.oid = t.tgrelid
             WHERE k.relnamespace = 'ingestao'::regnamespace AND NOT tgisinternal
            UNION ALL
            SELECT 'relacao', relname, concat_ws('|', relkind, reloptions::text,
                   (SELECT string_agg(a::text, ',' ORDER BY a::text) FROM unnest(relacl) a),
                   CASE relkind WHEN 'v' THEN pg_get_viewdef(oid) END)
              FROM pg_class WHERE relnamespace = 'ingestao'::regnamespace
            ORDER BY 1, 2, 3
            """
        ).fetchall()


def test_0002_volta_exatamente_para_0001(url_bd: str, dsn: str) -> None:
    try:
        migrar(url_bd, "0001")
        antes = _retrato(dsn)
        migrar(url_bd, "0002")
        assert _retrato(dsn) != antes
        rebaixar(url_bd, "0001")
        assert _versoes(dsn) == ["0001"]
        assert _retrato(dsn) == antes
    finally:
        rebaixar(url_bd)


def test_migracoes_concorrentes(url_bd: str, dsn: str) -> None:
    # Dois processos (como dois contêineres subindo juntos): o lock consultivo serializa.
    ambiente = {**os.environ, "RASTRO_DATABASE_URL": url_bd}
    comando = [sys.executable, "-m", "rastro_ingestao.bd", "upgrade"]
    processos = [
        subprocess.Popen(comando, env=ambiente, stderr=subprocess.PIPE, text=True) for _ in range(2)
    ]
    try:
        saidas = [p.communicate(timeout=60) for p in processos]
        assert [p.returncode for p in processos] == [0, 0], saidas
        assert _versoes(dsn) == ["0003"]
    finally:
        rebaixar(url_bd)


def test_versao_atual(bd: str, capsys: pytest.CaptureFixture[str]) -> None:
    versao_atual(bd)


def test_cli_downgrade_exige_confirmacao(monkeypatch: pytest.MonkeyPatch) -> None:
    # URL inválida de propósito: se a CLI tentasse conectar, o erro seria outro.
    monkeypatch.setenv("RASTRO_DATABASE_URL", "postgresql+psycopg://ninguem@host-inexistente/x")
    assert main(["downgrade"]) == 2


def test_cli_sem_url(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("RASTRO_DATABASE_URL", raising=False)
    assert main(["upgrade"]) == 2


def test_cli_upgrade_current_downgrade(
    url_bd: str, dsn: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("RASTRO_DATABASE_URL", url_bd)
    assert main(["upgrade"]) == 0
    assert _versoes(dsn) == ["0003"]
    assert main(["current"]) == 0
    assert main(["downgrade", "--sim-apagar-dados"]) == 0
    assert _versoes(dsn) == []
