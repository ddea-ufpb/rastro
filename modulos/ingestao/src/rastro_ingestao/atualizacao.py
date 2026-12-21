"""Atualização a partir da fonte: uma vez (`atualizar`) ou todo dia (`agendar`).

O ETag decide se baixa; o sha256, dentro da importação, decide se cria lote. Toda
verificação que alcança o banco fica em ingestao.verificacao_fonte.
"""

import logging
import tempfile
import threading
from collections.abc import Callable
from datetime import UTC, datetime, time, timedelta
from pathlib import Path
from typing import Any

import psycopg

from rastro_ingestao.download import FalhaNoDownload, baixar
from rastro_ingestao.importacao import (
    FONTE_URL,
    FUSO,
    SAIDA_FALHA,
    SAIDA_OCUPADO,
    SAIDA_OK,
    Resultado,
    conectar,
    id_da_fonte,
    importar,
)

HORARIO = time(4, 0)
PASSO_DA_ESPERA = 60.0  # segundos; curto para acertar o relógio após suspensão do host

log = logging.getLogger("rastro_ingestao")


def atualizar(dsn: str, url: str = FONTE_URL) -> Resultado:
    """Verifica a fonte e importa se mudou. Erro de banco antes do registro sobe."""
    inicio = datetime.now(UTC)
    with conectar(dsn) as c:
        fonte_id = id_da_fonte(c)
        conhecida = _ultima_do_vigente(c, fonte_id)
    lote_id, etag_conhecido = conhecida or (None, None)

    registro: dict[str, Any] = {"etag": None, "last_modified": None, "lote_id": None}
    motivo = None
    # O lock da importação não cobre o download: conexão parada por minutos seria pior que
    # baixar em dobro no caso raro de duas execuções juntas.
    try:
        with tempfile.TemporaryDirectory(prefix="rastro-") as pasta:
            arquivo = Path(pasta) / "EmendasParlamentares.zip"
            baixado = baixar(url, arquivo, etag_conhecido)
            if baixado is None:
                resultado = Resultado(SAIDA_OK, {"resultado": "sem_mudanca", "lote_id": lote_id})
                registro["etag"] = etag_conhecido
            else:
                registro.update(etag=baixado.etag, last_modified=baixado.last_modified)
                dia = baixado.last_modified.astimezone(FUSO).date()
                resultado = importar(dsn, arquivo, dia)
                if resultado.relatorio["resultado"] == "recusado":
                    motivo = "data_recusada"
                else:
                    motivo = resultado.relatorio.get("motivo")
    except FalhaNoDownload as falha:
        motivo = falha.motivo
        resultado = _falha(motivo, str(falha))
    except KeyboardInterrupt:
        motivo = "interrompido"
        resultado = _falha(motivo, "interrompido pelo operador")
    except Exception as erro:
        log.exception("erro inesperado na atualização")
        motivo = "erro_interno"
        resultado = _falha(motivo, type(erro).__name__)

    registro["lote_id"] = resultado.relatorio.get("lote_id")
    with conectar(dsn) as c:
        _registrar(c, fonte_id, inicio, _resultado_da_verificacao(resultado), motivo, registro)
        if motivo and _falhou_duas_vezes(c, fonte_id):
            log.error("duas verificações seguidas da fonte falharam; última: %s", motivo)
    return resultado


def _falha(motivo: str, mensagem: str) -> Resultado:
    relatorio = {"resultado": "falhou", "motivo": motivo, "mensagem": mensagem}
    return Resultado(SAIDA_FALHA, relatorio)


def _resultado_da_verificacao(resultado: Resultado) -> str:
    if resultado.saida == SAIDA_OCUPADO:
        return "ocupado"
    return "falhou" if resultado.saida == SAIDA_FALHA else resultado.relatorio["resultado"]


def _ultima_do_vigente(c: psycopg.Connection, fonte_id: int) -> tuple[int, str] | None:
    """(lote, ETag) da última verificação boa do lote vigente.

    O JOIN deixa lote recusado de fora: o arquivo é baixado e avaliado de novo.
    """
    return c.execute(
        "SELECT v.lote_id, v.etag FROM ingestao.verificacao_fonte v"
        " JOIN ingestao.lote_vigente g ON g.lote_id = v.lote_id"
        " WHERE v.fonte_id = %s AND v.etag IS NOT NULL ORDER BY v.id DESC LIMIT 1",
        (fonte_id,),
    ).fetchone()


def _registrar(
    c: psycopg.Connection,
    fonte_id: int,
    inicio: datetime,
    resultado: str,
    motivo: str | None,
    registro: dict[str, Any],
) -> None:
    # greatest: o relógio do banco pode estar um pouco atrás do nosso.
    c.execute(
        "INSERT INTO ingestao.verificacao_fonte (fonte_id, iniciada_em, terminada_em, resultado,"
        " motivo, etag, last_modified, lote_id) VALUES (%(fonte_id)s, %(inicio)s,"
        " greatest(clock_timestamp(), %(inicio)s), %(resultado)s, %(motivo)s, %(etag)s,"
        " %(last_modified)s, %(lote_id)s)",
        {
            "fonte_id": fonte_id,
            "inicio": inicio,
            "resultado": resultado,
            "motivo": motivo,
            **registro,
        },
    )


def _falhou_duas_vezes(c: psycopg.Connection, fonte_id: int) -> bool:
    ultimas = c.execute(
        "SELECT resultado FROM ingestao.verificacao_fonte"
        " WHERE fonte_id = %s AND resultado <> 'ocupado' ORDER BY id DESC LIMIT 2",
        (fonte_id,),
    ).fetchall()
    return ultimas == [("falhou",), ("falhou",)]


# --- Agenda diária ---


def ultimo_horario(agora: datetime) -> datetime:
    """As 04:00 de Recife mais recentes, até `agora`."""
    local = agora.astimezone(FUSO)
    hoje = datetime.combine(local.date(), HORARIO, FUSO)
    return hoje if hoje <= local else hoje - timedelta(days=1)


def verificada_desde(dsn: str, momento: datetime) -> bool:
    with conectar(dsn) as c:
        achou = c.execute(
            "SELECT EXISTS (SELECT 1 FROM ingestao.verificacao_fonte"
            " WHERE resultado IN ('nova_versao', 'sem_mudanca') AND iniciada_em >= %s)",
            (momento,),
        ).fetchone()
    return achou[0]


def agendar(
    executar: Callable[[], object],
    em_dia: Callable[[datetime], bool],
    parar: threading.Event,
    sinal_de_vida: Callable[[], None] = lambda: None,
    agora: Callable[[], datetime] = lambda: datetime.now(UTC),
    esperar: Callable[[float], object] | None = None,
) -> None:
    """Executa às 04:00 de Recife até `parar`. Ao subir, recupera a execução perdida.

    `em_dia(momento)` diz se já houve verificação boa desde `momento`. Nenhum erro de
    uma execução derruba a agenda.
    """
    esperar = esperar or parar.wait
    sinal_de_vida()
    if not _seguro(lambda: em_dia(ultimo_horario(agora())), padrao=True) and not parar.is_set():
        _seguro(executar)
    proxima = ultimo_horario(agora()) + timedelta(days=1)
    while not parar.is_set():
        sinal_de_vida()
        falta = (proxima - agora()).total_seconds()
        if falta > 0:
            esperar(min(falta, PASSO_DA_ESPERA))
            continue
        _seguro(executar)
        proxima = ultimo_horario(agora()) + timedelta(days=1)


def _seguro(acao: Callable[[], object], padrao: object = None) -> object:
    try:
        return acao()
    except Exception as erro:
        # Só o tipo: mensagem de erro de conexão pode repetir partes da URL do banco.
        log.error("execução agendada falhou: %s", type(erro).__name__)
        return padrao
