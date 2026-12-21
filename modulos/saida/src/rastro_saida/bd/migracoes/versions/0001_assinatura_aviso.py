"""Assinaturas anônimas e avisos com entrega única.

- assinatura: só o sha256 da chave de 128 bits; nenhum dado pessoal (S-01, LGPD).
  Filtra por município; o limiar em reais vale só para mudança de valor (S-03);
- aviso: uma linha por (assinatura, lote, emenda, campo). A chave primária é a
  garantia de entrega única: dois leitores ao mesmo tempo geram um aviso só (S-04).

O papel rastro_assinatura (dado à API) cria assinatura e aviso, e só cancela.

Revision ID: 0001
Revises:
Create Date: 2026-12-20
"""

from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

TABELAS = """
DO $$ BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'rastro_assinatura') THEN
        CREATE ROLE rastro_assinatura NOLOGIN;
    END IF;
END $$;

CREATE TABLE saida.assinatura (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    chave_sha256 bytea NOT NULL UNIQUE,
    municipio_codigo_ibge char(7) NOT NULL,
    limiar_centavos bigint,
    lote_inicial_id bigint NOT NULL,
    criada_em timestamptz NOT NULL DEFAULT now(),
    cancelada_em timestamptz,
    CONSTRAINT assinatura_chave_sha256 CHECK (octet_length(chave_sha256) = 32),
    CONSTRAINT assinatura_municipio_pb CHECK (municipio_codigo_ibge ~ '^25[0-9]{5}$'),
    CONSTRAINT assinatura_limiar_positivo CHECK (limiar_centavos > 0),
    CONSTRAINT assinatura_cancelada_depois CHECK (cancelada_em >= criada_em)
);

CREATE TABLE saida.aviso (
    assinatura_id bigint NOT NULL REFERENCES saida.assinatura (id),
    lote_id bigint NOT NULL,
    codigo text NOT NULL,
    campo text NOT NULL,
    tipo text NOT NULL,
    antes text,
    depois text,
    gerado_em timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (assinatura_id, lote_id, codigo, campo),
    CONSTRAINT aviso_tipo_valido
        CHECK (tipo IN ('nova', 'removida', 'estado', 'local', 'valor'))
);

GRANT USAGE ON SCHEMA saida TO rastro_assinatura;
GRANT SELECT, INSERT ON saida.assinatura, saida.aviso TO rastro_assinatura;
GRANT UPDATE (cancelada_em) ON saida.assinatura TO rastro_assinatura;
"""


def upgrade() -> None:
    op.execute(TABELAS)


def downgrade() -> None:
    op.execute("REVOKE ALL ON SCHEMA saida FROM rastro_assinatura")
    op.execute("DROP TABLE saida.aviso, saida.assinatura")
