"""AC-2 a AC-5: cada regra do lote publicado violada de propósito, conferida pelo SQLSTATE."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

import psycopg
import pytest

if TYPE_CHECKING:  # conftest não é importável em --import-mode=importlib
    from conftest import Conectar, Dados

SHA_A = "a" * 64
SHA_B = "b" * 64
SHA_C = "c" * 64
SHA_D = "d" * 64
SHA_E = "e" * 64


@dataclass
class Cenario:
    """F: fonte. P: publicado e vigente (2 emendas). V: validado. X: em_andamento (1 emenda).
    Z: falhou. Q: publicado, não vigente (3 emendas)."""

    F: int
    P: int
    V: int
    X: int
    Z: int
    Q: int

    def sql(self, modelo: str) -> str:
        return modelo.format(**vars(self))


@pytest.fixture
def cenario(dados: Dados) -> Cenario:
    f = dados.fonte()
    p = dados.lote_publicado(f, SHA_A, n_emendas=2)
    dados.tornar_vigente(p)
    v = dados.lote(f, SHA_B)
    dados.validar(v)
    x = dados.lote(f, SHA_C)
    dados.emenda(x, f, "X0001")
    z = dados.lote(f, SHA_D)
    dados.c.execute(
        "UPDATE ingestao.lote SET status = 'falhou', motivo_falha = 'interrompido' WHERE id = %s",
        (z,),
    )
    q = dados.lote_publicado(f, SHA_E, n_emendas=3)
    return Cenario(F=f, P=p, V=v, X=x, Z=z, Q=q)


EMENDA = (
    "INSERT INTO ingestao.emenda"
    " (lote_id, codigo, ano, municipio_codigo_ibge, fonte_id, arquivo, linha, extraido_em)"
)

VIOLACOES = [
    # --- AC-2: ciclo de vida do lote ---
    (
        "status fora do domínio",
        "UPDATE ingestao.lote SET status = 'rascunho' WHERE id = {X}",
        "23514",
    ),
    (
        "lote nasce com status fora do domínio",
        "INSERT INTO ingestao.lote (fonte_id, status) VALUES ({F}, 'rascunho')",
        "23514",
    ),
    (
        "lote nasce publicado",
        "INSERT INTO ingestao.lote (fonte_id, status, arquivo_nome, sha256, data_referencia,"
        " publicado_em) VALUES ({F}, 'publicado', 'a.zip', '" + "f" * 64 + "', now(), now())",
        "P0001",
    ),
    (
        "publicado sem publicado_em",
        "UPDATE ingestao.lote SET status = 'publicado' WHERE id = {V}",
        "23514",
    ),
    (
        "publicado_em com outro status",
        "UPDATE ingestao.lote SET publicado_em = now() WHERE id = {X}",
        "23514",
    ),
    (
        "falhou sem motivo_falha",
        "UPDATE ingestao.lote SET status = 'falhou' WHERE id = {X}",
        "23514",
    ),
    (
        "motivo_falha com outro status",
        "UPDATE ingestao.lote SET motivo_falha = 'erro_interno' WHERE id = {X}",
        "23514",
    ),
    (
        "motivo_falha fora do domínio",
        "UPDATE ingestao.lote SET status = 'falhou', motivo_falha = 'preguiça' WHERE id = {X}",
        "23514",
    ),
    (
        "validado sem sha256",
        "UPDATE ingestao.lote SET sha256 = NULL, status = 'validado' WHERE id = {X}",
        "23514",
    ),
    (
        "validado sem arquivo_nome",
        "UPDATE ingestao.lote SET arquivo_nome = NULL, status = 'validado' WHERE id = {X}",
        "23514",
    ),
    (
        "validado sem data_referencia",
        "UPDATE ingestao.lote SET data_referencia = NULL, status = 'validado' WHERE id = {X}",
        "23514",
    ),
    (
        "sha256 fora do formato",
        "UPDATE ingestao.lote SET sha256 = '" + "A" * 64 + "' WHERE id = {X}",
        "23514",
    ),
    (
        "mesmo sha256 em dois lotes não falhos da mesma fonte",
        "INSERT INTO ingestao.lote (fonte_id, status, sha256)"
        " VALUES ({F}, 'em_andamento', '" + SHA_A + "')",
        "23505",
    ),
    (
        "publicado volta para em_andamento",
        "UPDATE ingestao.lote SET status = 'em_andamento', publicado_em = NULL WHERE id = {P}",
        "P0001",
    ),
    (
        "publicado não muda nenhuma coluna",
        "UPDATE ingestao.lote SET arquivo_nome = 'outro.zip' WHERE id = {P}",
        "P0001",
    ),
    (
        "falhou é terminal",
        "UPDATE ingestao.lote SET status = 'em_andamento', motivo_falha = NULL WHERE id = {Z}",
        "P0001",
    ),
    (
        "em_andamento direto para publicado",
        "UPDATE ingestao.lote SET status = 'publicado', publicado_em = now() WHERE id = {X}",
        "P0001",
    ),
    (
        "validado volta para em_andamento",
        "UPDATE ingestao.lote SET status = 'em_andamento' WHERE id = {V}",
        "P0001",
    ),
    ("apagar lote publicado", "DELETE FROM ingestao.lote WHERE id = {Q}", "P0001"),
    ("apagar lote com emendas", "DELETE FROM ingestao.lote WHERE id = {X}", "23503"),
    ("TRUNCATE lote (CASCADE)", "TRUNCATE ingestao.lote CASCADE", "P0001"),
    ("TRUNCATE lote_vigente", "TRUNCATE ingestao.lote_vigente", "P0001"),
    ("TRUNCATE emenda", "TRUNCATE ingestao.emenda", "P0001"),
    # --- AC-3: um único vigente, publicado ---
    (
        "segunda linha em lote_vigente",
        "INSERT INTO ingestao.lote_vigente (id, lote_id) VALUES (2, {Q})",
        "23514",
    ),
    (
        "outra linha com id 1",
        "INSERT INTO ingestao.lote_vigente (lote_id) VALUES ({Q})",
        "23505",
    ),
    (
        "vigente apontando para lote validado",
        "UPDATE ingestao.lote_vigente SET lote_id = {V}",
        "P0001",
    ),
    (
        "vigente apontando para lote em_andamento",
        "UPDATE ingestao.lote_vigente SET lote_id = {X}",
        "P0001",
    ),
    (
        "vigente apontando para lote inexistente",
        "UPDATE ingestao.lote_vigente SET lote_id = 999999",
        "23503",
    ),
    ("apagar o vigente", "DELETE FROM ingestao.lote_vigente", "P0001"),
    # --- AC-4: proveniência e imutabilidade ---
    (
        "emenda sem fonte_id",
        EMENDA + " VALUES ({X}, 'N1', 2025, NULL, NULL, 'a.csv', 1, now())",
        "23502",
    ),
    (
        "emenda sem arquivo",
        EMENDA + " VALUES ({X}, 'N1', 2025, NULL, {F}, NULL, 1, now())",
        "23502",
    ),
    (
        "emenda com arquivo vazio",
        EMENDA + " VALUES ({X}, 'N1', 2025, NULL, {F}, '', 1, now())",
        "23514",
    ),
    (
        "emenda sem linha",
        EMENDA + " VALUES ({X}, 'N1', 2025, NULL, {F}, 'a.csv', NULL, now())",
        "23502",
    ),
    (
        "emenda com linha 0",
        EMENDA + " VALUES ({X}, 'N1', 2025, NULL, {F}, 'a.csv', 0, now())",
        "23514",
    ),
    (
        "emenda sem extraido_em",
        EMENDA + " VALUES ({X}, 'N1', 2025, NULL, {F}, 'a.csv', 1, NULL)",
        "23502",
    ),
    (
        "emenda com código longo",
        EMENDA + " VALUES ({X}, '" + "9" * 33 + "', 2025, NULL, {F}, 'a.csv', 1, now())",
        "23514",
    ),
    (
        "emenda com ano fora da faixa",
        EMENDA + " VALUES ({X}, 'N1', 2013, NULL, {F}, 'a.csv', 1, now())",
        "23514",
    ),
    (
        "emenda com código IBGE inválido",
        EMENDA + " VALUES ({X}, 'N1', 2025, '25075A7', {F}, 'a.csv', 1, now())",
        "23514",
    ),
    (
        "emenda repetida no lote",
        EMENDA + " VALUES ({X}, 'X0001', 2025, NULL, {F}, 'a.csv', 2, now())",
        "23505",
    ),
    (
        "INSERT em lote publicado",
        EMENDA + " VALUES ({P}, 'N1', 2025, NULL, {F}, 'a.csv', 1, now())",
        "P0001",
    ),
    (
        "INSERT em lote validado",
        EMENDA + " VALUES ({V}, 'N1', 2025, NULL, {F}, 'a.csv', 1, now())",
        "P0001",
    ),
    (
        "INSERT em lote falhou",
        EMENDA + " VALUES ({Z}, 'N1', 2025, NULL, {F}, 'a.csv', 1, now())",
        "P0001",
    ),
    (
        "UPDATE em emenda de lote publicado",
        "UPDATE ingestao.emenda SET ano = 2024 WHERE lote_id = {P}",
        "P0001",
    ),
    (
        "DELETE em emenda de lote publicado",
        "DELETE FROM ingestao.emenda WHERE lote_id = {P}",
        "P0001",
    ),
    (
        "mover emenda para lote publicado",
        "UPDATE ingestao.emenda SET lote_id = {P} WHERE lote_id = {X}",
        "P0001",
    ),
]


@pytest.mark.parametrize(
    ("sql", "sqlstate"),
    [pytest.param(sql, estado, id=caso) for caso, sql, estado in VIOLACOES],
)
def test_banco_recusa(cenario: Cenario, conectar: Conectar, sql: str, sqlstate: str) -> None:
    with pytest.raises(psycopg.Error) as erro:
        conectar().execute(cenario.sql(sql))
    assert erro.value.sqlstate == sqlstate, erro.value


# --- Casos que o banco precisa aceitar ---


def test_fluxo_feliz_ate_vigente(dados: Dados) -> None:
    f = dados.fonte()
    lote = dados.lote_publicado(f, SHA_A, n_emendas=2)
    dados.tornar_vigente(lote)
    vigente = dados.c.execute("SELECT lote_id FROM ingestao.lote_vigente").fetchone()
    assert vigente == (lote,)


def test_dois_lotes_falhos_com_mesmo_sha256(dados: Dados) -> None:
    f = dados.fonte()
    for _ in range(2):
        lote = dados.lote(f, SHA_A)
        dados.c.execute(
            "UPDATE ingestao.lote SET status = 'falhou', motivo_falha = 'tempo_esgotado'"
            " WHERE id = %s",
            (lote,),
        )
    # E depois das falhas, a retentativa com o mesmo arquivo ainda entra.
    dados.lote(f, SHA_A)
    total = dados.c.execute("SELECT count(*) FROM ingestao.lote WHERE sha256 = %s", (SHA_A,))
    assert total.fetchone() == (3,)


def test_mesmo_sha256_em_fontes_diferentes(dados: Dados) -> None:
    dados.lote(dados.fonte("a"), SHA_A)
    dados.lote(dados.fonte("b"), SHA_A)


def test_troca_de_vigente_em_transacao(cenario: Cenario, conectar: Conectar) -> None:
    c = conectar(autocommit=False)
    c.execute(cenario.sql("UPDATE ingestao.lote_vigente SET lote_id = {Q}, trocado_em = now()"))
    c.commit()
    assert c.execute("SELECT lote_id FROM ingestao.lote_vigente").fetchone() == (cenario.Q,)


def test_emenda_em_lote_em_andamento(cenario: Cenario, dados: Dados) -> None:
    dados.emenda(cenario.X, cenario.F, "X0002", linha=2)
    dados.c.execute(
        "UPDATE ingestao.emenda SET ano = 2024 WHERE lote_id = %s AND codigo = 'X0002'",
        (cenario.X,),
    )
    dados.c.execute(
        "DELETE FROM ingestao.emenda WHERE lote_id = %s AND codigo = 'X0002'", (cenario.X,)
    )


def test_apagar_lote_nao_publicado_sem_emendas(cenario: Cenario, dados: Dados) -> None:
    dados.c.execute("DELETE FROM ingestao.lote WHERE id = %s", (cenario.Z,))


# --- AC-5: contrato de leitura e privilégios ---


def test_leitura_ve_so_o_vigente(cenario: Cenario, conectar: Conectar) -> None:
    c = conectar("rastro_leitura")
    linhas = c.execute(
        "SELECT lote_id, data_referencia, publicado_em, codigo, fonte_id, arquivo, linha,"
        " extraido_em FROM ingestao.emenda_vigente ORDER BY codigo"
    ).fetchall()
    assert [(r[0], r[3]) for r in linhas] == [(cenario.P, "E0000"), (cenario.P, "E0001")]
    assert all(None not in (r[1], r[2], r[4], r[5], r[6], r[7]) for r in linhas)


LEITURA_PROIBIDA = [
    "SELECT * FROM ingestao.emenda",
    "SELECT * FROM ingestao.lote",
    "SELECT * FROM ingestao.lote_vigente",
    "SELECT * FROM ingestao.fonte",
    "INSERT INTO ingestao.fonte (nome, url_download) VALUES ('x', 'https://x')",
    "UPDATE ingestao.lote SET arquivo_nome = 'x'",
    "DELETE FROM ingestao.emenda",
    "UPDATE ingestao.lote_vigente SET trocado_em = now()",
    "CREATE TABLE ingestao.intrusa (id int)",
]


@pytest.mark.parametrize("sql", LEITURA_PROIBIDA)
def test_leitura_sem_acesso_as_tabelas(cenario: Cenario, conectar: Conectar, sql: str) -> None:
    with pytest.raises(psycopg.Error) as erro:
        conectar("rastro_leitura").execute(sql)
    assert erro.value.sqlstate == "42501", erro.value


def test_carga_insere_em_lote_em_andamento(cenario: Cenario, conectar: Conectar) -> None:
    c = conectar("rastro_carga")
    c.execute(cenario.sql(EMENDA + " VALUES ({X}, 'C1', 2025, NULL, {F}, 'a.csv', 9, now())"))
    novo = c.execute(
        "INSERT INTO ingestao.lote (fonte_id, status) VALUES (%s, 'em_andamento') RETURNING id",
        (cenario.F,),
    ).fetchone()
    assert novo is not None


CARGA_PROIBIDA = [
    ("TRUNCATE ingestao.emenda", {"42501"}),
    ("ALTER TABLE ingestao.emenda DISABLE TRIGGER ALL", {"42501"}),
    ("ALTER TABLE ingestao.lote DISABLE TRIGGER lote_transicao", {"42501"}),
    ("DROP TABLE ingestao.emenda", {"42501"}),
    ("DROP TRIGGER lote_transicao ON ingestao.lote", {"42501"}),
    ("CREATE TABLE ingestao.intrusa (id int)", {"42501"}),
    ("SET session_replication_role = replica", {"42501"}),
]


@pytest.mark.parametrize(("sql", "estados"), CARGA_PROIBIDA)
def test_carga_nao_contorna_regras(
    cenario: Cenario, conectar: Conectar, sql: str, estados: set[str]
) -> None:
    with pytest.raises(psycopg.Error) as erro:
        conectar("rastro_carga").execute(sql)
    assert erro.value.sqlstate in estados, erro.value
