"""Emenda com os dados da CGU, descartes por linha e views por lote.

- emenda: autor, função, local e os seis valores em centavos inteiros;
- lote: contagens obrigatórias a partir de `validado`;
- emenda_descartada: cada linha do recorte que a importação recusou, com a chave da
  emenda. Sem ela, quem compara dois lotes leria "descartamos" como "sumiu da fonte";
- leitura: emenda_por_lote, emenda_descartada_por_lote e descarte_por_lote, só com
  lotes publicados.

As colunas novas de emenda são NOT NULL e sem DEFAULT: com emendas já gravadas a
migração falha, em vez de inventar valor.

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-15
"""

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

EMENDA = """
ALTER TABLE ingestao.emenda
    ADD COLUMN codigo_oficial boolean NOT NULL,
    ADD COLUMN tipo_emenda text NOT NULL,
    ADD COLUMN autor_tipo text NOT NULL,
    ADD COLUMN autor_codigo text,
    ADD COLUMN autor_nome text,
    ADD COLUMN abrangencia text NOT NULL,
    ADD COLUMN localidade text NOT NULL,
    ADD COLUMN funcao_codigo text NOT NULL,
    ADD COLUMN funcao_nome text NOT NULL,
    ADD COLUMN subfuncao_codigo text NOT NULL,
    ADD COLUMN subfuncao_nome text NOT NULL,
    ADD COLUMN acao_codigo text NOT NULL,
    ADD COLUMN acao_nome text NOT NULL,
    ADD COLUMN empenhado_centavos bigint NOT NULL,
    ADD COLUMN liquidado_centavos bigint NOT NULL,
    ADD COLUMN pago_centavos bigint NOT NULL,
    ADD COLUMN rap_inscrito_centavos bigint NOT NULL,
    ADD COLUMN rap_cancelado_centavos bigint NOT NULL,
    ADD COLUMN rap_pago_centavos bigint NOT NULL,
    ADD CONSTRAINT emenda_codigo_oficial_formato
        CHECK (NOT codigo_oficial OR codigo ~ '^[0-9]{12}$'),
    ADD CONSTRAINT emenda_tipo_valido CHECK (tipo_emenda IN (
        'individual_finalidade_definida', 'individual_transferencia_especial',
        'relator', 'bancada', 'comissao'
    )),
    ADD CONSTRAINT emenda_autor_tipo_valido CHECK (autor_tipo IN (
        'individual', 'bancada', 'comissao', 'relator', 'nao_informado'
    )),
    ADD CONSTRAINT emenda_autor_nao_informado
        CHECK ((autor_tipo = 'nao_informado') = (autor_codigo IS NULL)),
    ADD CONSTRAINT emenda_abrangencia_valida
        CHECK (abrangencia IN ('municipal', 'estadual', 'multiplo')),
    ADD CONSTRAINT emenda_municipal_tem_municipio
        CHECK ((abrangencia = 'municipal') = (municipio_codigo_ibge IS NOT NULL)),
    ADD CONSTRAINT emenda_empenhado_nao_negativo CHECK (empenhado_centavos >= 0),
    ADD CONSTRAINT emenda_liquidado_nao_negativo CHECK (liquidado_centavos >= 0),
    ADD CONSTRAINT emenda_pago_nao_negativo CHECK (pago_centavos >= 0),
    ADD CONSTRAINT emenda_rap_inscrito_nao_negativo CHECK (rap_inscrito_centavos >= 0),
    ADD CONSTRAINT emenda_rap_cancelado_nao_negativo CHECK (rap_cancelado_centavos >= 0),
    ADD CONSTRAINT emenda_rap_pago_nao_negativo CHECK (rap_pago_centavos >= 0);
"""

LOTE = """
ALTER TABLE ingestao.lote
    ADD COLUMN linhas_lidas integer,
    ADD COLUMN linhas_recorte integer,
    ADD COLUMN linhas_descartadas integer,
    ADD CONSTRAINT lote_validado_tem_contagens CHECK (
        status NOT IN ('validado', 'publicado')
        OR (linhas_lidas IS NOT NULL AND linhas_recorte IS NOT NULL
            AND linhas_descartadas IS NOT NULL)
    ),
    ADD CONSTRAINT lote_contagens_coerentes CHECK (
        linhas_descartadas >= 0
        AND linhas_descartadas <= linhas_recorte
        AND linhas_recorte <= linhas_lidas
    );
"""

# Os triggers reusam as funções da 0001, que só dependem de lote_id.
DESCARTADA = """
CREATE TABLE ingestao.emenda_descartada (
    lote_id bigint NOT NULL REFERENCES ingestao.lote (id),
    linha integer NOT NULL,
    arquivo text NOT NULL,
    motivo text NOT NULL,
    codigo text,
    municipio_codigo_ibge char(7),
    empenhado_centavos bigint,
    PRIMARY KEY (lote_id, linha),
    CONSTRAINT emenda_descartada_linha_positiva CHECK (linha > 0),
    CONSTRAINT emenda_descartada_arquivo_preenchido CHECK (length(arquivo) > 0),
    CONSTRAINT emenda_descartada_motivo_valido CHECK (motivo IN (
        'valor_negativo', 'valor_fora_do_formato', 'codigo_invalido',
        'ano_invalido', 'tipo_desconhecido', 'localidade_desconhecida'
    )),
    CONSTRAINT emenda_descartada_codigo_tamanho CHECK (length(codigo) BETWEEN 1 AND 32),
    CONSTRAINT emenda_descartada_municipio_ibge CHECK (municipio_codigo_ibge ~ '^[0-9]{7}$')
);

CREATE TRIGGER emenda_descartada_exige_lote_aberto
    BEFORE INSERT OR UPDATE OR DELETE ON ingestao.emenda_descartada
    FOR EACH ROW EXECUTE FUNCTION ingestao.emenda_exige_lote_aberto();
CREATE TRIGGER emenda_descartada_impede_truncate BEFORE TRUNCATE ON ingestao.emenda_descartada
    FOR EACH STATEMENT EXECUTE FUNCTION ingestao.impede_truncate();
"""

# As dez primeiras colunas são as da 0001, na mesma ordem.
COLUNAS_0001 = """
    e.lote_id,
    l.data_referencia,
    l.publicado_em,
    e.codigo,
    e.ano,
    e.municipio_codigo_ibge,
    e.fonte_id,
    e.arquivo,
    e.linha,
    e.extraido_em"""

COLUNAS = (
    COLUNAS_0001
    + """,
    e.codigo_oficial,
    e.tipo_emenda,
    e.autor_tipo,
    e.autor_codigo,
    e.autor_nome,
    e.abrangencia,
    e.localidade,
    e.funcao_codigo,
    e.funcao_nome,
    e.subfuncao_codigo,
    e.subfuncao_nome,
    e.acao_codigo,
    e.acao_nome,
    e.empenhado_centavos,
    e.liquidado_centavos,
    e.pago_centavos,
    e.rap_inscrito_centavos,
    e.rap_cancelado_centavos,
    e.rap_pago_centavos"""
)

DO_VIGENTE = """
FROM ingestao.lote_vigente v
JOIN ingestao.lote l ON l.id = v.lote_id
JOIN ingestao.emenda e ON e.lote_id = v.lote_id;
"""

VIEWS = f"""
CREATE OR REPLACE VIEW ingestao.emenda_vigente WITH (security_barrier) AS
SELECT {COLUNAS}
{DO_VIGENTE}

CREATE VIEW ingestao.emenda_por_lote WITH (security_barrier) AS
SELECT {COLUNAS}
FROM ingestao.lote l
JOIN ingestao.emenda e ON e.lote_id = l.id
WHERE l.status = 'publicado';

CREATE VIEW ingestao.emenda_descartada_por_lote WITH (security_barrier) AS
SELECT
    d.lote_id,
    l.data_referencia,
    l.publicado_em,
    d.arquivo,
    d.linha,
    d.motivo,
    d.codigo,
    d.municipio_codigo_ibge,
    d.empenhado_centavos
FROM ingestao.lote l
JOIN ingestao.emenda_descartada d ON d.lote_id = l.id
WHERE l.status = 'publicado';

CREATE VIEW ingestao.descarte_por_lote WITH (security_barrier) AS
SELECT
    d.lote_id,
    d.motivo,
    d.municipio_codigo_ibge,
    count(*) AS linhas,
    sum(d.empenhado_centavos) AS empenhado_centavos
FROM ingestao.lote l
JOIN ingestao.emenda_descartada d ON d.lote_id = l.id
WHERE l.status = 'publicado'
GROUP BY d.lote_id, d.motivo, d.municipio_codigo_ibge;
"""

GRANTS = """
GRANT SELECT, INSERT, UPDATE, DELETE ON ingestao.emenda_descartada TO rastro_carga;
GRANT SELECT ON ingestao.emenda_por_lote, ingestao.emenda_descartada_por_lote,
    ingestao.descarte_por_lote TO rastro_leitura;
"""


def upgrade() -> None:
    op.execute(EMENDA)
    op.execute(LOTE)
    op.execute(DESCARTADA)
    op.execute(VIEWS)
    op.execute(GRANTS)


def downgrade() -> None:
    op.execute(
        "DROP VIEW ingestao.descarte_por_lote, ingestao.emenda_descartada_por_lote,"
        " ingestao.emenda_por_lote, ingestao.emenda_vigente"
    )
    op.execute("DROP TABLE ingestao.emenda_descartada")
    # As constraints que citam uma coluna removida somem com ela.
    op.execute(
        """
        ALTER TABLE ingestao.lote
            DROP COLUMN linhas_lidas,
            DROP COLUMN linhas_recorte,
            DROP COLUMN linhas_descartadas
        """
    )
    op.execute(
        """
        ALTER TABLE ingestao.emenda
            DROP COLUMN codigo_oficial,
            DROP COLUMN tipo_emenda,
            DROP COLUMN autor_tipo,
            DROP COLUMN autor_codigo,
            DROP COLUMN autor_nome,
            DROP COLUMN abrangencia,
            DROP COLUMN localidade,
            DROP COLUMN funcao_codigo,
            DROP COLUMN funcao_nome,
            DROP COLUMN subfuncao_codigo,
            DROP COLUMN subfuncao_nome,
            DROP COLUMN acao_codigo,
            DROP COLUMN acao_nome,
            DROP COLUMN empenhado_centavos,
            DROP COLUMN liquidado_centavos,
            DROP COLUMN pago_centavos,
            DROP COLUMN rap_inscrito_centavos,
            DROP COLUMN rap_cancelado_centavos,
            DROP COLUMN rap_pago_centavos
        """
    )
    op.execute(
        f"CREATE VIEW ingestao.emenda_vigente WITH (security_barrier) AS"
        f" SELECT {COLUNAS_0001} {DO_VIGENTE}"
    )
    op.execute("GRANT SELECT ON ingestao.emenda_vigente TO rastro_leitura")
