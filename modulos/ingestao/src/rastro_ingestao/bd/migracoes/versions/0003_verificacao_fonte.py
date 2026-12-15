"""Registro de cada verificação da fonte, inclusive as que falham ou não acham novidade.

Só cresce: rastro_carga insere e lê, mas não altera nem apaga.

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-15
"""

from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None

TABELA = """
CREATE TABLE ingestao.verificacao_fonte (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    fonte_id smallint NOT NULL REFERENCES ingestao.fonte (id),
    iniciada_em timestamptz NOT NULL,
    terminada_em timestamptz NOT NULL DEFAULT clock_timestamp(),
    resultado text NOT NULL,
    etag text,
    last_modified timestamptz,
    lote_id bigint REFERENCES ingestao.lote (id),
    motivo text,
    CONSTRAINT verificacao_resultado_valido
        CHECK (resultado IN ('nova_versao', 'sem_mudanca', 'falhou', 'ocupado')),
    CONSTRAINT verificacao_motivo_valido CHECK (motivo IN (
        'formato_inesperado', 'queda_de_volume', 'descartes_acima_do_limite',
        'interrompido', 'tempo_esgotado', 'fonte_indisponivel', 'resposta_inesperada',
        'data_recusada', 'erro_interno'
    )),
    CONSTRAINT verificacao_falhou_tem_motivo
        CHECK ((resultado = 'falhou') = (motivo IS NOT NULL)),
    CONSTRAINT verificacao_sucesso_tem_lote
        CHECK (resultado NOT IN ('nova_versao', 'sem_mudanca') OR lote_id IS NOT NULL),
    CONSTRAINT verificacao_etag_tamanho CHECK (length(etag) BETWEEN 1 AND 200),
    CONSTRAINT verificacao_termina_depois CHECK (terminada_em >= iniciada_em)
);

CREATE TRIGGER verificacao_fonte_impede_truncate BEFORE TRUNCATE ON ingestao.verificacao_fonte
    FOR EACH STATEMENT EXECUTE FUNCTION ingestao.impede_truncate();

CREATE VIEW ingestao.verificacao WITH (security_barrier) AS
SELECT v.id, v.fonte_id, f.nome AS fonte, v.iniciada_em, v.terminada_em, v.resultado,
    v.last_modified, v.lote_id, v.motivo
FROM ingestao.verificacao_fonte v
JOIN ingestao.fonte f ON f.id = v.fonte_id;

GRANT SELECT, INSERT ON ingestao.verificacao_fonte TO rastro_carga;
GRANT SELECT ON ingestao.verificacao TO rastro_leitura;
"""


def upgrade() -> None:
    op.execute(TABELA)


def downgrade() -> None:
    op.execute("DROP VIEW ingestao.verificacao")
    op.execute("DROP TABLE ingestao.verificacao_fonte")
