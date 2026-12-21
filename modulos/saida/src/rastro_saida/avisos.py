"""Assinatura anônima por município e os avisos de mudança.

A chave tem 128 bits e só existe com quem assinou: o banco guarda o sha256 dela.
Os avisos nascem na leitura do painel e não dependem de agendador. A chave primária de
saida.aviso garante que cada mudança vire no máximo um aviso por assinatura.

Lê só contratos publicados: nucleo.lote_publicado, nucleo.emenda_vigente,
nucleo.mudancas_do_lote() e ingestao.municipio.
"""

import hashlib
import secrets
from dataclasses import dataclass
from typing import Any

import psycopg
from psycopg.rows import dict_row

BYTES_DA_CHAVE = 16  # 128 bits


class SemDados(Exception):
    """Ainda não há lote publicado."""


class MunicipioInexistente(Exception):
    """O código não está na lista de municípios da PB (ingestao.municipio)."""


@dataclass(frozen=True, slots=True)
class Assinatura:
    chave: str
    municipio_codigo_ibge: str
    limiar_centavos: int | None


def _hash(chave: str) -> bytes:
    return hashlib.sha256(chave.encode()).digest()


def assinar(c: psycopg.Connection, municipio: str, limiar_centavos: int | None) -> Assinatura:
    """Cria a assinatura. Avisa só o que mudar a partir do lote vigente agora."""
    existe = c.execute(
        "SELECT 1 FROM ingestao.municipio WHERE codigo_ibge = %s", (municipio,)
    ).fetchone()
    if existe is None:
        raise MunicipioInexistente
    vigente = c.execute("SELECT lote_id FROM nucleo.emenda_vigente LIMIT 1").fetchone()
    if vigente is None:
        raise SemDados
    chave = secrets.token_urlsafe(BYTES_DA_CHAVE)
    c.execute(
        "INSERT INTO saida.assinatura (chave_sha256, municipio_codigo_ibge, limiar_centavos,"
        " lote_inicial_id) VALUES (%s, %s, %s, %s)",
        (_hash(chave), municipio, limiar_centavos, vigente[0]),
    )
    return Assinatura(chave, municipio, limiar_centavos)


def cancelar(c: psycopg.Connection, chave: str) -> bool:
    cancelada = c.execute(
        "UPDATE saida.assinatura SET cancelada_em = now()"
        " WHERE chave_sha256 = %s AND cancelada_em IS NULL RETURNING id",
        (_hash(chave),),
    ).fetchone()
    return cancelada is not None


# Lotes publicados depois do lote inicial até o vigente, cada um com suas mudanças
# no município. Valor só entra com limiar, e só se a diferença alcançar o limiar.
GERAR = """
WITH a AS (
    SELECT id, municipio_codigo_ibge AS m, limiar_centavos, lote_inicial_id
    FROM saida.assinatura WHERE id = %(id)s
),
lotes AS (
    SELECT p.lote_id FROM nucleo.lote_publicado p, a
    WHERE p.publicado_em > (
        SELECT publicado_em FROM nucleo.lote_publicado WHERE lote_id = a.lote_inicial_id
    )
    AND p.publicado_em <= (
        SELECT publicado_em FROM nucleo.lote_publicado
        WHERE lote_id = (SELECT lote_id FROM nucleo.emenda_vigente LIMIT 1)
    )
)
INSERT INTO saida.aviso (assinatura_id, lote_id, codigo, campo, tipo, antes, depois)
SELECT a.id, mu.lote_id, mu.codigo, mu.campo, mu.tipo, mu.antes, mu.depois
FROM a, lotes, LATERAL nucleo.mudancas_do_lote(lotes.lote_id) mu
WHERE a.m IN (mu.municipio_antes, mu.municipio_depois)
    AND (mu.tipo <> 'valor' OR (
        a.limiar_centavos IS NOT NULL
        AND abs(mu.depois::bigint - mu.antes::bigint) >= a.limiar_centavos
    ))
ON CONFLICT DO NOTHING
RETURNING lote_id, codigo, campo
"""


def avisos(c: psycopg.Connection, chave: str) -> dict[str, Any] | None:
    """Painel da assinatura: gera os avisos que faltam e devolve todos. None se não há."""
    assinatura = c.execute(
        "SELECT id, municipio_codigo_ibge, limiar_centavos, criada_em FROM saida.assinatura"
        " WHERE chave_sha256 = %s AND cancelada_em IS NULL",
        (_hash(chave),),
    ).fetchone()
    if assinatura is None:
        return None
    id_, municipio, limiar, criada_em = assinatura
    with c.transaction():
        novos = {tuple(r) for r in c.execute(GERAR, {"id": id_}).fetchall()}
    linhas = (
        c.cursor(row_factory=dict_row)
        .execute(
            "SELECT lote_id, codigo, campo, tipo, antes, depois, gerado_em FROM saida.aviso"
            " WHERE assinatura_id = %s ORDER BY lote_id DESC, codigo, campo",
            (id_,),
        )
        .fetchall()
    )
    for linha in linhas:
        linha["novo"] = (linha["lote_id"], linha["codigo"], linha["campo"]) in novos
    return {
        "municipio_codigo_ibge": municipio,
        "limiar_centavos": limiar,
        "criada_em": criada_em,
        "avisos": linhas,
    }
