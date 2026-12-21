"""Importa um ZIP da CGU: publica o lote inteiro ou recusa e deixa o vigente intacto.

Um lote recusado fica gravado como `falhou`, com o motivo. Emendas, contagens,
publicação e troca do vigente entram num commit só: o leitor nunca vê o meio.

Para voltar o vigente a um lote publicado anterior não há comando. Reimportar o ZIP
antigo não serve: o sha256 já existe e a data seria anterior. Use SQL_VOLTAR_VIGENTE
com o papel rastro_carga.
"""

import hashlib
import sys
import traceback
from collections import Counter
from dataclasses import astuple, dataclass, fields
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any, BinaryIO
from zoneinfo import ZoneInfo

import psycopg
from psycopg.rows import dict_row

from rastro_ingestao.fonte_cgu import (
    CSV_EMENDAS,
    CSV_FAVORECIDOS,
    Descartada,
    Emenda,
    Favorecido,
    FavorecidoDescartado,
    FormatoInesperado,
    Leitura,
    LeituraFavorecidos,
    data_interna,
    ler_emendas,
    ler_favorecidos,
)

FONTE_NOME = "Portal da Transparência (CGU) — emendas parlamentares"
FONTE_URL = "https://portaldatransparencia.gov.br/download-de-dados/emendas-parlamentares/UNICO"

# Lock de sessão da importação. Diferente da chave das migrações (final _01).
CHAVE_LOCK_IMPORTACAO = 0x7261737472_02
CONNECT_TIMEOUT = 10  # segundos; sem isto, um banco inacessível prende o processo
LOCK_TIMEOUT = "10s"
STATEMENT_TIMEOUT = "5min"

# Limites de qualidade da fonte, decididos pelo grupo (I-04).
# - Emendas: queda de mais de 1% do recorte recusa o lote; descartes até 5% no primeiro
#   lote e, depois, até 2 pontos acima da taxa do primeiro.
# - Favorecidos: só descarte de qualidade conta, até 5% dos pagamentos do recorte.
#   Pessoa física e empresário individual saem por política e não entram na conta
#   (resposta de João Rafael no PR #22).
QUEDA_MAXIMA_PCT = 1
DESCARTE_MAXIMO_PRIMEIRO_LOTE_PCT = 5
DESCARTE_FOLGA_PCT = 2
DESCARTE_MAXIMO_FAVORECIDOS_PCT = 5

FUSO = ZoneInfo("America/Recife")

SQL_VOLTAR_VIGENTE = (
    "UPDATE ingestao.lote_vigente SET lote_id = %(lote_id)s, trocado_em = now() WHERE id = 1"
)

VALORES = tuple(f.name for f in fields(Emenda) if f.name.endswith("_centavos"))

SAIDA_OK = 0
SAIDA_FALHA = 1
SAIDA_OCUPADO = 3


class LoteRecusado(Exception):
    """O arquivo é legível, mas o lote não pode ser publicado."""

    def __init__(self, motivo: str, mensagem: str) -> None:
        super().__init__(mensagem)
        self.motivo = motivo


@dataclass(frozen=True)
class Resultado:
    saida: int
    relatorio: dict[str, Any]


def importar(dsn: str, arquivo: Path, data_referencia: date, hoje: date | None = None) -> Resultado:
    """Importa `arquivo` como o lote de `data_referencia`. `hoje` existe para os testes."""
    hoje = hoje or datetime.now(FUSO).date()
    # O lock é da sessão: vale enquanto esta conexão, a mesma do trabalho, existir.
    with conectar(dsn) as c, arquivo.open("rb") as zip_cgu:
        obtido = c.execute("SELECT pg_try_advisory_lock(%s)", (CHAVE_LOCK_IMPORTACAO,))
        if not obtido.fetchone()[0]:
            return _fim(SAIDA_OCUPADO, "ocupado", mensagem="há outra importação em andamento")
        _encerrar_orfaos(c)

        # Hash e leitura pelo mesmo descritor: o sha256 é do conteúdo importado, mesmo
        # que o arquivo seja substituído no meio.
        sha256 = hashlib.file_digest(zip_cgu, "sha256").hexdigest()
        fonte_id = id_da_fonte(c)
        publicado = c.execute(
            "SELECT id FROM ingestao.lote"
            " WHERE fonte_id = %s AND sha256 = %s AND status = 'publicado'",
            (fonte_id, sha256),
        ).fetchone()
        if publicado:
            return _fim(SAIDA_OK, "sem_mudanca", lote_id=publicado[0], sha256=sha256)

        vigente = _vigente(c)
        problema = _problema_na_data(data_referencia, hoje, data_interna(zip_cgu), vigente)
        if problema:
            return _fim(SAIDA_FALHA, "recusado", mensagem=problema)

        lote_id = c.execute(
            "INSERT INTO ingestao.lote (fonte_id, status, arquivo_nome, sha256, data_referencia)"
            " VALUES (%s, 'em_andamento', %s, %s, %s) RETURNING id",
            (fonte_id, arquivo.name, sha256, data_referencia),
        ).fetchone()[0]

        relatorio: dict[str, Any] = {
            "lote_id": lote_id,
            "sha256": sha256,
            "data_referencia": data_referencia.isoformat(),
        }
        try:
            _carregar(c, lote_id, fonte_id, zip_cgu, vigente, relatorio)
        except (Exception, KeyboardInterrupt) as erro:
            motivo = _motivo(erro)
            if motivo == "erro_interno":
                traceback.print_exc()
            # A conexão pode ter caído durante o commit: quem sabe o resultado é o banco.
            if _marcar_falha(dsn, c, lote_id, motivo) != "publicado":
                return _fim(SAIDA_FALHA, "falhou", motivo=motivo, mensagem=str(erro), **relatorio)
        return _fim(SAIDA_OK, "nova_versao", **relatorio)


def conectar(dsn: str) -> psycopg.Connection:
    return psycopg.connect(dsn, autocommit=True, connect_timeout=CONNECT_TIMEOUT)


def _fim(saida: int, resultado: str, **dados: Any) -> Resultado:
    return Resultado(saida, {"resultado": resultado, **dados})


def _encerrar_orfaos(c: psycopg.Connection) -> None:
    """Com o lock na mão, lote aberto só pode ser de um processo que morreu."""
    c.execute(
        "UPDATE ingestao.lote SET status = 'falhou', motivo_falha = 'interrompido'"
        " WHERE status IN ('em_andamento', 'validado')"
    )


def id_da_fonte(c: psycopg.Connection) -> int:
    c.execute(
        "INSERT INTO ingestao.fonte (nome, url_download) SELECT %(nome)s, %(url)s"
        " WHERE NOT EXISTS (SELECT 1 FROM ingestao.fonte WHERE nome = %(nome)s)",
        {"nome": FONTE_NOME, "url": FONTE_URL},
    )
    return c.execute("SELECT id FROM ingestao.fonte WHERE nome = %s", (FONTE_NOME,)).fetchone()[0]


def _vigente(c: psycopg.Connection) -> dict[str, Any] | None:
    somas = ", ".join(f"coalesce(sum(e.{v}), 0)::bigint AS {v}" for v in VALORES)
    with c.cursor(row_factory=dict_row) as cursor:
        return cursor.execute(
            f"SELECT l.id, l.data_referencia, l.linhas_recorte, {somas}"
            " FROM ingestao.lote_vigente v JOIN ingestao.lote l ON l.id = v.lote_id"
            " LEFT JOIN ingestao.emenda e ON e.lote_id = l.id GROUP BY l.id"
        ).fetchone()


def _problema_na_data(
    data_referencia: date, hoje: date, no_zip: date | None, vigente: dict[str, Any] | None
) -> str | None:
    """Lote publicado é imutável: uma data errada ficaria e travaria os lotes seguintes."""
    if data_referencia > hoje:
        return f"data de referência {data_referencia} está no futuro"
    # Um dia de folga: o fuso da data gravada no ZIP não é conhecido. ZIP ilegível segue
    # adiante e vira lote recusado por formato.
    if no_zip and data_referencia < no_zip - timedelta(days=1):
        return f"data de referência {data_referencia} é anterior ao CSV do ZIP ({no_zip})"
    if vigente and data_referencia < vigente["data_referencia"]:
        return (
            f"data de referência {data_referencia} é anterior à do lote vigente"
            f" ({vigente['data_referencia']})"
        )
    return None


def _carregar(
    c: psycopg.Connection,
    lote_id: int,
    fonte_id: int,
    zip_cgu: BinaryIO,
    vigente: dict[str, Any] | None,
    relatorio: dict[str, Any],
) -> None:
    extraido_em = datetime.now(UTC)
    leitura = ler_emendas(zip_cgu)
    pagamentos = ler_favorecidos(zip_cgu, {e.codigo for e in leitura.emendas if e.codigo_oficial})
    somas = {v: sum(getattr(e, v) for e in leitura.emendas) for v in VALORES}
    abrangencias = Counter(e.abrangencia for e in leitura.emendas)
    relatorio.update(
        linhas_lidas=leitura.linhas_lidas,
        linhas_recorte=leitura.linhas_recorte,
        emendas=len(leitura.emendas),
        emendas_por_abrangencia=dict(sorted(abrangencias.items())),
        emendas_sem_codigo=sum(not e.codigo_oficial for e in leitura.emendas),
        descartes=dict(sorted(Counter(d.motivo for d in leitura.descartadas).items())),
        somas=somas,
        somas_vigente_anterior={v: vigente[v] for v in VALORES} if vigente else None,
        favorecidos={
            "linhas_recorte": pagamentos.linhas_recorte,
            "gravados": len(pagamentos.favorecidos),
            "descartes": dict(sorted(Counter(d.motivo for d in pagamentos.descartados).items())),
        },
    )
    _conferir_limites(leitura, somas, vigente, _primeiro_publicado(c))
    _conferir_favorecidos(pagamentos)

    with c.transaction():
        c.execute("SELECT set_config('lock_timeout', %s, true)", (LOCK_TIMEOUT,))
        c.execute("SELECT set_config('statement_timeout', %s, true)", (STATEMENT_TIMEOUT,))
        _gravar(c, lote_id, fonte_id, extraido_em, leitura)
        _gravar_favorecidos(c, lote_id, pagamentos)
        _validar(c, lote_id, leitura)
        _publicar(c, lote_id)
        _tornar_vigente(c, lote_id)


def _primeiro_publicado(c: psycopg.Connection) -> tuple[int, int] | None:
    """(descartadas, recorte) do primeiro lote publicado, a referência de qualidade."""
    return c.execute(
        "SELECT linhas_descartadas, linhas_recorte FROM ingestao.lote"
        " WHERE status = 'publicado' ORDER BY publicado_em, id LIMIT 1"
    ).fetchone()


def _conferir_limites(
    leitura: Leitura,
    somas: dict[str, int],
    vigente: dict[str, Any] | None,
    primeiro: tuple[int, int] | None,
) -> None:
    recorte, descartadas = leitura.linhas_recorte, len(leitura.descartadas)
    if vigente and recorte * 100 < vigente["linhas_recorte"] * (100 - QUEDA_MAXIMA_PCT):
        raise LoteRecusado(
            "queda_de_volume",
            f"recorte caiu de {vigente['linhas_recorte']} para {recorte} linhas",
        )

    if primeiro is None:
        acima = descartadas * 100 > recorte * DESCARTE_MAXIMO_PRIMEIRO_LOTE_PCT
    else:
        # descartadas/recorte > base_d/base_r + folga, sem divisão
        base_d, base_r = primeiro
        acima = descartadas * 100 * base_r > recorte * (base_d * 100 + DESCARTE_FOLGA_PCT * base_r)
    if acima:
        raise LoteRecusado(
            "descartes_acima_do_limite", f"{descartadas} de {recorte} linhas descartadas"
        )

    # A contagem de linhas não percebe uma coluna zerada, que faria tudo parecer não pago.
    zeradas = [v for v in VALORES if vigente and vigente[v] > 0 and somas[v] == 0]
    if zeradas:
        raise LoteRecusado("formato_inesperado", f"soma caiu a zero em {', '.join(zeradas)}")


def _conferir_favorecidos(pagamentos: LeituraFavorecidos) -> None:
    ruins, recorte = pagamentos.descartes_de_qualidade, pagamentos.linhas_recorte
    if ruins * 100 > recorte * DESCARTE_MAXIMO_FAVORECIDOS_PCT:
        raise LoteRecusado(
            "descartes_acima_do_limite",
            f"favorecidos: {ruins} de {recorte} pagamentos sem dado utilizável",
        )


def _gravar_favorecidos(
    c: psycopg.Connection, lote_id: int, pagamentos: LeituraFavorecidos
) -> None:
    for tabela, tipo, itens in (
        ("favorecido", Favorecido, pagamentos.favorecidos),
        ("favorecido_descartado", FavorecidoDescartado, pagamentos.descartados),
    ):
        colunas = ", ".join(f.name for f in fields(tipo))
        with (
            c.cursor() as cursor,
            cursor.copy(
                f"COPY ingestao.{tabela} (lote_id, arquivo, {colunas}) FROM STDIN"
            ) as copia,
        ):
            for item in itens:
                copia.write_row((lote_id, CSV_FAVORECIDOS, *astuple(item)))


def _gravar(
    c: psycopg.Connection, lote_id: int, fonte_id: int, extraido_em: datetime, leitura: Leitura
) -> None:
    colunas = ", ".join(f.name for f in fields(Emenda))
    with (
        c.cursor() as cursor,
        cursor.copy(
            f"COPY ingestao.emenda (lote_id, fonte_id, arquivo, extraido_em, {colunas}) FROM STDIN"
        ) as copia,
    ):
        for emenda in leitura.emendas:
            copia.write_row((lote_id, fonte_id, CSV_EMENDAS, extraido_em, *astuple(emenda)))

    colunas = ", ".join(f.name for f in fields(Descartada))
    with (
        c.cursor() as cursor,
        cursor.copy(
            f"COPY ingestao.emenda_descartada (lote_id, arquivo, {colunas}) FROM STDIN"
        ) as copia,
    ):
        for descartada in leitura.descartadas:
            copia.write_row((lote_id, CSV_EMENDAS, *astuple(descartada)))


def _validar(c: psycopg.Connection, lote_id: int, leitura: Leitura) -> None:
    c.execute(
        "UPDATE ingestao.lote SET status = 'validado', linhas_lidas = %s, linhas_recorte = %s,"
        " linhas_descartadas = %s WHERE id = %s",
        (leitura.linhas_lidas, leitura.linhas_recorte, len(leitura.descartadas), lote_id),
    )


def _publicar(c: psycopg.Connection, lote_id: int) -> None:
    c.execute(
        "UPDATE ingestao.lote SET status = 'publicado', publicado_em = now() WHERE id = %s",
        (lote_id,),
    )


def _tornar_vigente(c: psycopg.Connection, lote_id: int) -> None:
    c.execute(
        "INSERT INTO ingestao.lote_vigente (id, lote_id) VALUES (1, %s)"
        " ON CONFLICT (id) DO UPDATE SET lote_id = EXCLUDED.lote_id, trocado_em = now()",
        (lote_id,),
    )


def _motivo(erro: BaseException) -> str:
    match erro:
        case LoteRecusado():
            return erro.motivo
        case FormatoInesperado():
            return "formato_inesperado"
        case psycopg.errors.LockNotAvailable() | psycopg.errors.QueryCanceled():
            return "tempo_esgotado"
        case KeyboardInterrupt():
            return "interrompido"
        case _:
            return "erro_interno"


def _marcar_falha(dsn: str, c: psycopg.Connection, lote_id: int, motivo: str) -> str | None:
    """Grava a falha se o lote ainda está aberto e devolve o status que ficou no banco.

    None se o banco não responder: o lote fica aberto e a próxima importação o encerra.
    """
    try:
        if c.closed:
            with conectar(dsn) as nova:
                return _marcar(nova, lote_id, motivo)
        return _marcar(c, lote_id, motivo)
    except psycopg.Error as erro:
        print(f"falha não registrada no lote {lote_id}: {type(erro).__name__}", file=sys.stderr)
        return None


def _marcar(c: psycopg.Connection, lote_id: int, motivo: str) -> str:
    c.execute(
        "UPDATE ingestao.lote SET status = 'falhou', motivo_falha = %s"
        " WHERE id = %s AND status IN ('em_andamento', 'validado')",
        (motivo, lote_id),
    )
    return c.execute("SELECT status FROM ingestao.lote WHERE id = %s", (lote_id,)).fetchone()[0]
