"""Pagamentos por favorecido das emendas da PB (plano 02-02).

- favorecido: um pagamento a pessoa jurídica (CNPJ) ou unidade gestora, por linha do
  arquivo EmendasParlamentares_PorFavorecido.csv. Valor negativo é estorno e fica.
- favorecido_descartado: pagamento que não virou `favorecido`. Pessoa física e
  empresário individual saem por política (I-11, I-12, I-14): o nome nunca é gravado,
  só a emenda, o motivo e o valor.
- leitura: favorecido_por_lote e favorecido_nao_identificado_por_lote (somas por
  emenda e motivo), só com lotes publicados.
- emenda_descartada aceita o motivo `sem_codigo_repetida`: duas linhas sem código com
  a mesma chave SI- saem do lote, em vez de recusar o lote inteiro. O downgrade
  falha se algum lote publicado tiver esse motivo: não apaga dado publicado.

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-20
"""

from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None

MOTIVOS_EMENDA = """'valor_negativo', 'valor_fora_do_formato', 'codigo_invalido',
        'ano_invalido', 'tipo_desconhecido', 'localidade_desconhecida'"""

TABELAS = f"""
ALTER TABLE ingestao.emenda_descartada
    DROP CONSTRAINT emenda_descartada_motivo_valido,
    ADD CONSTRAINT emenda_descartada_motivo_valido CHECK (motivo IN (
        {MOTIVOS_EMENDA}, 'sem_codigo_repetida'
    ));

CREATE TABLE ingestao.favorecido (
    lote_id bigint NOT NULL REFERENCES ingestao.lote (id),
    linha integer NOT NULL,
    arquivo text NOT NULL,
    codigo text NOT NULL,
    ano_mes date NOT NULL,
    favorecido_codigo text NOT NULL,
    favorecido_nome text NOT NULL,
    natureza_juridica text NOT NULL,
    categoria text NOT NULL,
    uf char(2),
    municipio_nome text,
    valor_centavos bigint NOT NULL,
    PRIMARY KEY (lote_id, linha),
    CONSTRAINT favorecido_linha_positiva CHECK (linha > 0),
    CONSTRAINT favorecido_codigo_emenda CHECK (codigo ~ '^[0-9]{{12}}$'),
    CONSTRAINT favorecido_mes CHECK (ano_mes = date_trunc('month', ano_mes)),
    CONSTRAINT favorecido_sem_pessoa_fisica
        CHECK (favorecido_codigo ~ '^([0-9]{{14}}|[0-9]{{6}})$'),
    CONSTRAINT favorecido_nome_preenchido CHECK (length(favorecido_nome) > 0),
    CONSTRAINT favorecido_categoria_valida CHECK (categoria IN (
        'prefeitura_ou_fundo_municipal', 'governo_estadual', 'orgao_federal',
        'intermediario_financeiro', 'entidade_sem_fins_lucrativos', 'empresa', 'outro'
    ))
);
CREATE INDEX favorecido_lote_codigo ON ingestao.favorecido (lote_id, codigo);

CREATE TABLE ingestao.favorecido_descartado (
    lote_id bigint NOT NULL REFERENCES ingestao.lote (id),
    linha integer NOT NULL,
    arquivo text NOT NULL,
    motivo text NOT NULL,
    codigo text NOT NULL,
    valor_centavos bigint,
    PRIMARY KEY (lote_id, linha),
    CONSTRAINT favorecido_descartado_motivo_valido CHECK (motivo IN (
        'pessoa_fisica', 'empresario_individual', 'valor_fora_do_formato', 'mes_invalido',
        'sem_identificacao'
    ))
);
CREATE INDEX favorecido_descartado_lote_codigo ON ingestao.favorecido_descartado (lote_id, codigo);
"""

TRIGGERS = "\n".join(
    f"""
CREATE TRIGGER {t}_exige_lote_aberto BEFORE INSERT OR UPDATE OR DELETE ON ingestao.{t}
    FOR EACH ROW EXECUTE FUNCTION ingestao.emenda_exige_lote_aberto();
CREATE TRIGGER {t}_impede_truncate BEFORE TRUNCATE ON ingestao.{t}
    FOR EACH STATEMENT EXECUTE FUNCTION ingestao.impede_truncate();"""
    for t in ("favorecido", "favorecido_descartado")
)

VIEWS = """
CREATE VIEW ingestao.favorecido_por_lote WITH (security_barrier) AS
SELECT f.lote_id, l.data_referencia, l.publicado_em, f.codigo, f.ano_mes,
    f.favorecido_codigo, f.favorecido_nome, f.natureza_juridica, f.categoria, f.uf,
    f.municipio_nome, f.valor_centavos, f.arquivo, f.linha
FROM ingestao.lote l
JOIN ingestao.favorecido f ON f.lote_id = l.id
WHERE l.status = 'publicado';

CREATE VIEW ingestao.favorecido_nao_identificado_por_lote WITH (security_barrier) AS
SELECT d.lote_id, d.codigo, d.motivo, count(*) AS pagamentos,
    coalesce(sum(d.valor_centavos), 0)::bigint AS valor_centavos
FROM ingestao.lote l
JOIN ingestao.favorecido_descartado d ON d.lote_id = l.id
WHERE l.status = 'publicado'
GROUP BY d.lote_id, d.codigo, d.motivo;

GRANT SELECT, INSERT, UPDATE, DELETE ON ingestao.favorecido, ingestao.favorecido_descartado
    TO rastro_carga;
GRANT SELECT ON ingestao.favorecido_por_lote, ingestao.favorecido_nao_identificado_por_lote
    TO rastro_leitura, rastro_carga;
"""


def upgrade() -> None:
    op.execute(TABELAS)
    op.execute(TRIGGERS)
    op.execute(VIEWS)


def downgrade() -> None:
    op.execute(
        "DROP VIEW ingestao.favorecido_nao_identificado_por_lote, ingestao.favorecido_por_lote;"
        " DROP TABLE ingestao.favorecido_descartado, ingestao.favorecido;"
        " ALTER TABLE ingestao.emenda_descartada"
        " DROP CONSTRAINT emenda_descartada_motivo_valido,"
        f" ADD CONSTRAINT emenda_descartada_motivo_valido CHECK (motivo IN ({MOTIVOS_EMENDA}))"
    )
