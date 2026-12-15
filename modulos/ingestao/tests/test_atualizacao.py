"""atualizar e agendar: registro das verificações, ETag e agenda das 04:00."""

from __future__ import annotations

import json
import logging
import os
import signal
import subprocess
import sys
import tempfile
import threading
import time
from collections.abc import Callable
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import TYPE_CHECKING

import psycopg
import pytest
from psycopg.conninfo import make_conninfo

from rastro_ingestao import atualizacao, importacao
from rastro_ingestao.__main__ import main
from rastro_ingestao.atualizacao import agendar, atualizar, ultimo_horario, verificada_desde

if TYPE_CHECKING:  # conftest não é importável em --import-mode=importlib
    from conftest import Conectar, FonteFalsa

ZIP_DIA = date(2026, 1, 10)
MODIFICADO = "Sun, 11 Jan 2026 01:30:00 GMT"  # 22:30 do dia 10 em Recife


@pytest.fixture
def dsn_carga(bd: str, dsn: str) -> str:
    return make_conninfo(dsn, options="-c role=rastro_carga")


@pytest.fixture
def banco(conectar: Conectar) -> psycopg.Connection:
    return conectar()


@pytest.fixture
def zip_de(montar_zip: Callable[..., bytes]) -> Callable[[int], bytes]:
    return lambda n: montar_zip([{"codigo": i} for i in range(1, n + 1)], dia_zip=ZIP_DIA)


@pytest.fixture
def fonte(fonte_falsa: FonteFalsa, zip_de: Callable[[int], bytes]) -> FonteFalsa:
    fonte_falsa.last_modified = MODIFICADO
    fonte_falsa.publicar(zip_de(10), '"v1"')
    return fonte_falsa


def _verificacoes(banco: psycopg.Connection) -> list[tuple]:
    return banco.execute(
        "SELECT resultado, motivo, etag, lote_id FROM ingestao.verificacao_fonte ORDER BY id"
    ).fetchall()


def _baixou(fonte: FonteFalsa) -> int:
    return sum(p["caminho"] == "/arquivo.zip" for p in fonte.pedidos)


def test_nova_versao_e_depois_304(
    dsn_carga: str, banco: psycopg.Connection, fonte: FonteFalsa
) -> None:
    r = atualizar(dsn_carga, fonte.url)
    assert (r.saida, r.relatorio["resultado"]) == (0, "nova_versao")
    lote = r.relatorio["lote_id"]
    # 01:30 GMT do dia 11 ainda é dia 10 em Recife.
    assert r.relatorio["data_referencia"] == "2026-01-10"

    r = atualizar(dsn_carga, fonte.url)
    assert (r.saida, r.relatorio) == (0, {"resultado": "sem_mudanca", "lote_id": lote})
    assert fonte.pedidos[-1]["If-None-Match"] == '"v1"'
    assert _verificacoes(banco) == [
        ("nova_versao", None, '"v1"', lote),
        ("sem_mudanca", None, '"v1"', lote),
    ]
    modificado = banco.execute(
        "SELECT last_modified FROM ingestao.verificacao_fonte ORDER BY id LIMIT 1"
    ).fetchone()[0]
    assert modificado == datetime(2026, 1, 11, 1, 30, tzinfo=UTC)


def test_etag_novo_com_o_mesmo_conteudo(
    dsn_carga: str, banco: psycopg.Connection, fonte: FonteFalsa
) -> None:
    lote = atualizar(dsn_carga, fonte.url).relatorio["lote_id"]
    fonte.etag = '"v2"'
    assert atualizar(dsn_carga, fonte.url).relatorio["resultado"] == "sem_mudanca"
    atualizar(dsn_carga, fonte.url)
    assert fonte.pedidos[-1]["If-None-Match"] == '"v2"'
    assert [v[2] for v in _verificacoes(banco)] == ['"v1"', '"v2"', '"v2"']
    assert banco.execute("SELECT count(*) FROM ingestao.lote").fetchone() == (1,)
    assert _verificacoes(banco)[-1][3] == lote


def test_lote_recusado_e_avaliado_de_novo(
    dsn_carga: str,
    banco: psycopg.Connection,
    fonte: FonteFalsa,
    zip_de: Callable[[int], bytes],
    caplog: pytest.LogCaptureFixture,
) -> None:
    lote = atualizar(dsn_carga, fonte.url).relatorio["lote_id"]
    fonte.publicar(zip_de(5), '"ruim"')
    for _ in range(2):
        with caplog.at_level(logging.ERROR, "rastro_ingestao"):
            caplog.clear()
            r = atualizar(dsn_carga, fonte.url)
        assert (r.saida, r.relatorio["motivo"]) == (1, "queda_de_volume")
        # O ETag recusado não vira referência: o pedido leva o do vigente.
        assert fonte.pedidos[-1]["If-None-Match"] == '"v1"'
    assert "duas verificações seguidas" in caplog.text
    assert [v[:2] for v in _verificacoes(banco)[1:]] == [("falhou", "queda_de_volume")] * 2
    assert banco.execute("SELECT lote_id FROM ingestao.lote_vigente").fetchone() == (lote,)


def test_falha_de_rede_fica_registrada(
    dsn_carga: str, banco: psycopg.Connection, fonte: FonteFalsa, caplog: pytest.LogCaptureFixture
) -> None:
    fonte.tamanho_declarado = 10**6
    r = atualizar(dsn_carga, fonte.url)
    assert (r.saida, r.relatorio["motivo"]) == (1, "fonte_indisponivel")
    assert _verificacoes(banco) == [("falhou", "fonte_indisponivel", None, None)]
    assert "seguidas" not in caplog.text
    assert banco.execute("SELECT count(*) FROM ingestao.lote").fetchone() == (0,)


def test_data_recusada(dsn_carga: str, banco: psycopg.Connection, fonte: FonteFalsa) -> None:
    fonte.last_modified = "Fri, 01 Dec 2062 12:00:00 GMT"
    assert atualizar(dsn_carga, fonte.url).saida == 1
    assert _verificacoes(banco) == [("falhou", "data_recusada", '"v1"', None)]


def test_ocupado(
    dsn_carga: str, banco: psycopg.Connection, fonte: FonteFalsa, conectar: Conectar
) -> None:
    conectar().execute("SELECT pg_advisory_lock(%s)", (importacao.CHAVE_LOCK_IMPORTACAO,))
    assert atualizar(dsn_carga, fonte.url).saida == 3
    assert _verificacoes(banco) == [("ocupado", None, '"v1"', None)]


@pytest.mark.parametrize(
    ("erro", "motivo"), [(KeyboardInterrupt, "interrompido"), (OSError, "erro_interno")]
)
def test_nao_sobra_arquivo_temporario(
    dsn_carga: str,
    banco: psycopg.Connection,
    fonte: FonteFalsa,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    erro: type[BaseException],
    motivo: str,
) -> None:
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    vistos = []

    def _quebra(_dsn: str, arquivo: Path, _dia: date) -> None:
        vistos.append(arquivo.stat().st_size)
        raise erro

    monkeypatch.setattr(atualizacao, "importar", _quebra)
    assert atualizar(dsn_carga, fonte.url).saida == 1
    assert vistos == [len(fonte.corpo)]
    assert list(tmp_path.iterdir()) == []
    assert _verificacoes(banco)[0][:2] == ("falhou", motivo)


def test_verificada_desde(dsn_carga: str, fonte: FonteFalsa) -> None:
    antes = datetime.now(UTC) - timedelta(minutes=1)
    assert not verificada_desde(dsn_carga, antes)
    atualizar(dsn_carga, fonte.url)
    assert verificada_desde(dsn_carga, antes)
    assert not verificada_desde(dsn_carga, datetime.now(UTC) + timedelta(minutes=1))


# --- Agenda ---


@pytest.mark.parametrize(
    ("agora", "esperado"),
    [  # Recife = UTC-3: 04:00 locais são 07:00 UTC
        (datetime(2026, 12, 15, 6, 59, tzinfo=UTC), datetime(2026, 12, 14, 7, tzinfo=UTC)),
        (datetime(2026, 12, 15, 7, 0, tzinfo=UTC), datetime(2026, 12, 15, 7, tzinfo=UTC)),
        (datetime(2026, 12, 16, 1, 0, tzinfo=UTC), datetime(2026, 12, 15, 7, tzinfo=UTC)),
    ],
)
def test_ultimo_horario(agora: datetime, esperado: datetime) -> None:
    assert ultimo_horario(agora) == esperado


class Relogio:
    """Relógio que só anda quando a agenda espera. Para depois de `dias`."""

    def __init__(self, inicio: datetime, dias: float) -> None:
        self.t, self.fim = inicio, inicio + timedelta(days=dias)
        self.parar = threading.Event()
        self.execucoes: list[datetime] = []
        self.sinais = 0

    def agora(self) -> datetime:
        return self.t

    def esperar(self, segundos: float) -> None:
        assert 0 < segundos <= atualizacao.PASSO_DA_ESPERA
        self.t += timedelta(seconds=segundos)
        if self.t >= self.fim:
            self.parar.set()

    def executar(self) -> None:
        self.execucoes.append(self.t)
        self.t += timedelta(minutes=3)

    def sinal(self) -> None:
        self.sinais += 1

    def rodar(self, em_dia: Callable[[datetime], bool], executar=None) -> None:
        agendar(executar or self.executar, em_dia, self.parar, self.sinal, self.agora, self.esperar)


MEIO_DIA = datetime(2026, 12, 15, 15, 0, tzinfo=UTC)
QUATRO_HORAS = [datetime(2026, 12, d, 7, tzinfo=UTC) for d in (16, 17)]


def test_agenda_roda_uma_vez_por_dia() -> None:
    r = Relogio(MEIO_DIA, dias=2)
    r.rodar(em_dia=lambda _m: True)
    assert r.execucoes == QUATRO_HORAS
    assert r.sinais > 2000  # um por minuto


def test_agenda_recupera_a_execucao_perdida() -> None:
    r = Relogio(MEIO_DIA, dias=1)
    perguntas = []
    r.rodar(em_dia=lambda m: bool(perguntas.append(m)))
    assert perguntas == [datetime(2026, 12, 15, 7, tzinfo=UTC)]
    assert r.execucoes == [MEIO_DIA, QUATRO_HORAS[0]]


def test_erro_nao_derruba_a_agenda(caplog: pytest.LogCaptureFixture) -> None:
    r = Relogio(MEIO_DIA, dias=2)

    def _falha() -> None:
        r.executar()
        raise psycopg.OperationalError("senha=segredo")

    r.rodar(em_dia=lambda _m: False, executar=_falha)
    assert len(r.execucoes) == 3
    assert "OperationalError" in caplog.text and "segredo" not in caplog.text


# --- CLI ---


def test_cli_atualizar(
    bd: str, fonte: FonteFalsa, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("RASTRO_DATABASE_URL", bd)
    monkeypatch.setattr(atualizacao.atualizar, "__defaults__", (fonte.url,))
    assert main(["atualizar"]) == 0
    assert json.loads(capsys.readouterr().out)["resultado"] == "nova_versao"


def test_cli_atualizar_sem_banco(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("RASTRO_DATABASE_URL", "postgresql://u:segredo@/x?host=/nao/existe")
    assert main(["atualizar"]) == 1
    assert "segredo" not in "".join(capsys.readouterr())


def test_sigterm_encerra_o_agendador(bd: str, tmp_path: Path) -> None:
    sinal = tmp_path / "viva"
    ambiente = {
        **os.environ,
        "RASTRO_DATABASE_URL": bd,
        "RASTRO_CARGA_AO_SUBIR": "nao",
        "RASTRO_CARGA_SINAL": str(sinal),
    }
    processo = subprocess.Popen([sys.executable, "-m", "rastro_ingestao", "agendar"], env=ambiente)
    try:
        limite = time.monotonic() + 30
        while not sinal.exists() and time.monotonic() < limite:
            time.sleep(0.05)
        assert sinal.exists()
        processo.send_signal(signal.SIGTERM)
        assert processo.wait(timeout=10) == 0
    finally:
        processo.kill()


def test_sigterm_durante_o_download(bd: str, fonte: FonteFalsa, banco: psycopg.Connection) -> None:
    """O sinal interrompe o trabalho em curso, e a verificação fica registrada."""
    chegou, soltar = threading.Event(), threading.Event()

    def _trava(_h: object) -> None:
        chegou.set()
        soltar.wait(30)

    fonte.roteiro = [_trava]
    codigo = (
        "import sys\n"
        "from rastro_ingestao import atualizacao, download\n"
        "from rastro_ingestao.__main__ import main\n"
        "download.ORIGENS = {('http', '127.0.0.1')}\n"
        "atualizacao.atualizar.__defaults__ = (sys.argv[1],)\n"
        "sys.exit(main(['agendar']))\n"
    )
    processo = subprocess.Popen(
        [sys.executable, "-c", codigo, fonte.url], env={**os.environ, "RASTRO_DATABASE_URL": bd}
    )
    try:
        assert chegou.wait(30)
        processo.send_signal(signal.SIGTERM)
        assert processo.wait(timeout=10) == 0
    finally:
        soltar.set()
        processo.kill()
    assert _verificacoes(banco) == [("falhou", "interrompido", None, None)]
