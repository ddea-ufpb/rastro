"""QA-01: processo morto com SIGKILL em 20 pontos; o leitor nunca vê lote não publicado."""

from __future__ import annotations

import os
import signal
import subprocess
import sys
import threading
import time
from collections.abc import Callable
from datetime import date
from typing import TYPE_CHECKING

from psycopg.conninfo import make_conninfo

from rastro_ingestao.atualizacao import atualizar

if TYPE_CHECKING:  # conftest não é importável em --import-mode=importlib
    from conftest import Conectar, FonteFalsa

# (módulo, função, antes|depois, na chamada número). `astuple` roda uma vez por linha do COPY.
PONTOS = [
    ("atualizacao", "baixar", "antes", 1),
    ("atualizacao", "baixar", "depois", 1),
    ("importacao", "_encerrar_orfaos", "depois", 1),
    ("importacao", "ler_emendas", "antes", 1),
    ("importacao", "ler_emendas", "depois", 1),
    ("importacao", "_conferir_limites", "depois", 1),
    ("importacao", "_gravar", "antes", 1),
    ("importacao", "astuple", "antes", 1),
    ("importacao", "astuple", "antes", 2),
    ("importacao", "astuple", "antes", 50),
    ("importacao", "astuple", "depois", 100),
    ("importacao", "_gravar", "depois", 1),
    ("importacao", "_validar", "antes", 1),
    ("importacao", "_validar", "depois", 1),
    ("importacao", "_publicar", "antes", 1),
    ("importacao", "_publicar", "depois", 1),
    ("importacao", "_tornar_vigente", "antes", 1),
    ("importacao", "_tornar_vigente", "depois", 1),
    ("atualizacao", "_registrar", "antes", 1),  # depois do commit da publicação
    ("atualizacao", "_registrar", "depois", 1),
]

FILHO = """
import importlib, os, signal, sys
from rastro_ingestao import atualizacao, download
download.ORIGENS = {("http", "127.0.0.1")}
dsn, url, modulo, nome, quando, vez = sys.argv[1:]
alvo = importlib.import_module("rastro_ingestao." + modulo)
original, chamadas = getattr(alvo, nome), 0

def morre(*args, **kwargs):
    global chamadas
    chamadas += 1
    if chamadas == int(vez) and quando == "antes":
        os.kill(os.getpid(), signal.SIGKILL)
    saida = original(*args, **kwargs)
    if chamadas == int(vez):
        os.kill(os.getpid(), signal.SIGKILL)
    return saida

setattr(alvo, nome, morre)
atualizacao.atualizar(dsn, url)
"""


def test_vinte_falhas_sem_vazamento(
    bd: str,
    dsn: str,
    conectar: Conectar,
    fonte_falsa: FonteFalsa,
    montar_zip: Callable[..., bytes],
) -> None:
    assert len(PONTOS) == 20
    dsn_carga = make_conninfo(dsn, options="-c role=rastro_carga")
    banco = conectar()
    fonte_falsa.last_modified = "Sat, 10 Jan 2026 12:00:00 GMT"
    tamanho = 100

    def _nova_fonte() -> int:
        nonlocal tamanho
        tamanho += 1
        linhas = [{"codigo": i} for i in range(1, tamanho + 1)]
        fonte_falsa.publicar(montar_zip(linhas, dia_zip=date(2026, 1, 10)), f'"{tamanho}"')
        return tamanho

    _nova_fonte()
    assert atualizar(dsn_carga, fonte_falsa.url).saida == 0

    fim = threading.Event()
    vistos: set[tuple] = set()
    erros: list[BaseException] = []

    def _leitor() -> None:
        try:
            c = conectar("rastro_leitura")
            while not fim.is_set():
                vistos.add(
                    c.execute(
                        "SELECT min(lote_id), max(lote_id), count(*) FROM ingestao.emenda_vigente"
                    ).fetchone()
                )
        except BaseException as erro:  # qualquer erro reprova o teste
            erros.append(erro)

    def _vigente() -> tuple:
        return banco.execute(
            "SELECT l.id, l.status, l.linhas_recorte FROM ingestao.lote_vigente v"
            " JOIN ingestao.lote l ON l.id = v.lote_id"
        ).fetchone()

    leitor = threading.Thread(target=_leitor)
    leitor.start()
    try:
        for ponto in PONTOS:
            antes = _vigente()
            novo = _nova_fonte()
            argumentos = [dsn_carga, fonte_falsa.url, *map(str, ponto)]
            filho = subprocess.run(
                [sys.executable, "-c", FILHO, *argumentos], env=os.environ, timeout=60
            )
            assert filho.returncode == -signal.SIGKILL, ponto

            # Só depois do commit o novo lote pode estar no ar.
            depois = _vigente()
            publicou = ponto[1] == "_registrar"
            assert (depois != antes) == publicou, ponto
            assert depois[1] == "publicado"

            # O banco leva um instante para notar que o processo morreu e soltar o lock.
            limite = time.monotonic() + 15
            while (r := atualizar(dsn_carga, fonte_falsa.url)).saida == 3:
                assert time.monotonic() < limite, ponto
                time.sleep(0.1)
            assert r.saida == 0, (ponto, r.relatorio)
            assert _vigente()[1:] == ("publicado", novo), ponto
    finally:
        fim.set()
        leitor.join(timeout=30)

    assert erros == []
    publicados = {
        (lote, lote, n)
        for lote, n in banco.execute(
            "SELECT id, linhas_recorte FROM ingestao.lote WHERE status = 'publicado'"
        )
    }
    assert vistos <= publicados
    assert len(vistos) > 15  # o leitor acompanhou as trocas
    abertos = banco.execute(
        "SELECT count(*) FROM ingestao.lote WHERE status IN ('em_andamento', 'validado')"
    )
    assert abertos.fetchone() == (0,)
