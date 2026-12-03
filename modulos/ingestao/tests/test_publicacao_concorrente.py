"""AC-4b e AC-6: corrida entre carga e validação; troca de vigente sob leitura concorrente."""

from __future__ import annotations

import threading
import time
from typing import TYPE_CHECKING

import psycopg
import pytest

if TYPE_CHECKING:  # conftest não é importável em --import-mode=importlib
    from conftest import Conectar, Dados

EMENDA = (
    "INSERT INTO ingestao.emenda"
    " (lote_id, codigo, ano, municipio_codigo_ibge, fonte_id, arquivo, linha, extraido_em)"
    " VALUES (%s, %s, 2025, NULL, %s, 'a.csv', 1, now())"
)

# --- AC-4b: nenhuma emenda entra num lote que está deixando de ser em_andamento ---
#
# Lote validado já não aceita emenda, então a janela perigosa é a transição
# em_andamento -> validado: sem lock, um INSERT concorrente lê o status antigo
# e grava uma emenda num lote que acabou de ser validado (e depois publicado).


def _contar(c: psycopg.Connection, lote_id: int) -> int:
    return c.execute(
        "SELECT count(*) FROM ingestao.emenda WHERE lote_id = %s", (lote_id,)
    ).fetchone()[0]


def test_insert_espera_validacao_e_e_recusado(dados: Dados, conectar: Conectar) -> None:
    f = dados.fonte()
    lote = dados.lote(f, "a" * 64)
    dados.emenda(lote, f, "E0001")

    validador = conectar(autocommit=False)
    validador.execute("UPDATE ingestao.lote SET status = 'validado' WHERE id = %s", (lote,))

    erros: list[psycopg.Error] = []

    def _inserir() -> None:
        carga = conectar()
        carga.execute("SET lock_timeout = '10s'")
        try:
            carga.execute(EMENDA, (lote, "E0002", f))
        except psycopg.Error as e:
            erros.append(e)

    t = threading.Thread(target=_inserir)
    t.start()
    t.join(timeout=1.0)
    # O INSERT precisa estar bloqueado esperando o lock da linha do lote.
    assert t.is_alive(), "INSERT não esperou a validação em andamento"
    validador.commit()
    t.join(timeout=15)
    assert not t.is_alive()
    assert [e.sqlstate for e in erros] == ["P0001"]
    assert _contar(dados.c, lote) == 1


def test_validacao_espera_insert_em_curso(dados: Dados, conectar: Conectar) -> None:
    f = dados.fonte()
    lote = dados.lote(f, "a" * 64)

    carga = conectar(autocommit=False)
    carga.execute(EMENDA, (lote, "E0001", f))

    validador = conectar()
    validador.execute("SET lock_timeout = '300ms'")
    with pytest.raises(psycopg.errors.LockNotAvailable):
        validador.execute("UPDATE ingestao.lote SET status = 'validado' WHERE id = %s", (lote,))

    carga.commit()
    validador.execute("UPDATE ingestao.lote SET status = 'validado' WHERE id = %s", (lote,))
    assert _contar(dados.c, lote) == 1


# --- AC-6: troca de vigente atômica sob leitura ---

TROCAS = 50
LEITORAS = 8


def test_troca_de_vigente_sob_leitura(dados: Dados, conectar: Conectar) -> None:
    f = dados.fonte()
    n_a, n_b = 3, 7
    lote_a = dados.lote_publicado(f, "a" * 64, n_emendas=n_a)
    lote_b = dados.lote_publicado(f, "b" * 64, n_emendas=n_b)
    dados.tornar_vigente(lote_a)
    esperado = {(n_a, lote_a, lote_a), (n_b, lote_b, lote_b)}

    fim = threading.Event()
    erros: list[BaseException] = []
    ruins: list[object] = []
    leituras = [0]
    trava = threading.Lock()

    def _leitora() -> None:
        try:
            c = conectar("rastro_leitura")
            while not fim.is_set():
                linha = c.execute(
                    "SELECT count(*), min(lote_id), max(lote_id) FROM ingestao.emenda_vigente"
                ).fetchone()
                with trava:
                    leituras[0] += 1
                    if linha not in esperado:
                        ruins.append(linha)
        except BaseException as e:  # qualquer erro reprova o teste
            erros.append(e)

    def _leitora_repeatable_read() -> None:
        # Duas consultas na mesma transação precisam ver o mesmo lote.
        try:
            c = conectar("rastro_leitura", autocommit=False)
            c.isolation_level = psycopg.IsolationLevel.REPEATABLE_READ
            while not fim.is_set():
                primeira = c.execute(
                    "SELECT count(*), min(lote_id) FROM ingestao.emenda_vigente"
                ).fetchone()
                time.sleep(0.001)
                segunda = c.execute(
                    "SELECT sum(linha), min(lote_id), max(lote_id) FROM ingestao.emenda_vigente"
                ).fetchone()
                c.commit()
                soma = {lote_a: n_a * (n_a + 1) // 2, lote_b: n_b * (n_b + 1) // 2}
                ok = (
                    primeira[1] == segunda[1] == segunda[2]
                    and segunda[0] == soma[primeira[1]]
                    and primeira[0] in (n_a, n_b)
                )
                if not ok:
                    with trava:
                        ruins.append((primeira, segunda))
        except BaseException as e:
            erros.append(e)

    threads = [threading.Thread(target=_leitora) for _ in range(LEITORAS)]
    threads.append(threading.Thread(target=_leitora_repeatable_read))
    for t in threads:
        t.start()

    trocador = conectar(autocommit=False)
    inicio = time.monotonic()
    try:
        for i in range(TROCAS):
            alvo = lote_b if i % 2 == 0 else lote_a
            trocador.execute(
                "UPDATE ingestao.lote_vigente SET lote_id = %s, trocado_em = now()", (alvo,)
            )
            trocador.commit()
            time.sleep(0.005)
    finally:
        fim.set()
        for t in threads:
            t.join(timeout=30)

    assert time.monotonic() - inicio < 60
    assert not any(t.is_alive() for t in threads)
    assert erros == []
    assert ruins == []
    assert leituras[0] > TROCAS
