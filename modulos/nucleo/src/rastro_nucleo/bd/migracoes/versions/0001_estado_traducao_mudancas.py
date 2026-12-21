"""Estado de execução, tradução versionada e mudanças entre lotes.

O núcleo lê só o contrato publicado pela ingestão (`ingestao.emenda_por_lote`) e
não grava nada sobre os lotes: estado e mudanças são calculados por SQL.

- estado_execucao(): a regra N-02, seis estados, primeira linha que casar;
- traducao / termo: tabela versionada com fonte obrigatória (N-03) e sem as
  expressões proibidas (REQ-15 + N-04). Vale a maior versão publicada;
- emenda_por_lote / emenda_vigente: a emenda com o estado e a tradução;
- mudancas_do_lote(): o que mudou entre um lote e o publicado antes dele (N-05).

Revision ID: 0001
Revises:
Create Date: 2026-12-20
"""

from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

ESTADO = """
-- N-02. P = pago + rap_pago; D = empenhado - rap_cancelado.
CREATE FUNCTION nucleo.estado_execucao(
    empenhado bigint, liquidado bigint, pago bigint, rap_cancelado bigint, rap_pago bigint
) RETURNS text
LANGUAGE sql IMMUTABLE STRICT PARALLEL SAFE
RETURN CASE
    WHEN pago + rap_pago > 0 AND pago + rap_pago >= empenhado - rap_cancelado THEN 'paga'
    WHEN pago + rap_pago > 0 THEN 'paga_em_parte'
    WHEN empenhado > 0 AND empenhado - rap_cancelado <= 0 THEN 'cancelada'
    WHEN liquidado > 0 THEN 'liquidada'
    WHEN empenhado > 0 THEN 'empenhada'
    ELSE 'sem_execucao'
END;
"""

# Minúsculas e sem acento, para o CHECK casar por prefixo de palavra.
NORMALIZA = "translate(lower({c}), 'áàâãäéèêëíìîïóòôõöúùûüç', 'aaaaaeeeeiiiiooooouuuuc')"
PROIBIDAS = r"\m(obra|entreg|conclui|pront|executad|inaugur|servico prestado|desvi|atrasad)"

TRADUCAO = f"""
CREATE TABLE nucleo.traducao (
    versao smallint PRIMARY KEY,
    publicada_em timestamptz NOT NULL DEFAULT now(),
    responsavel text NOT NULL,
    aprovada_por text NOT NULL,
    nota text NOT NULL,
    CONSTRAINT traducao_versao_positiva CHECK (versao > 0),
    CONSTRAINT traducao_aprovada_por_outro CHECK (aprovada_por <> responsavel)
);

CREATE TABLE nucleo.termo (
    versao smallint NOT NULL REFERENCES nucleo.traducao (versao),
    slug text NOT NULL,
    estado text,
    ordem smallint NOT NULL,
    termo_oficial text NOT NULL,
    traducao text NOT NULL,
    explicacao text NOT NULL,
    fonte_titulo text NOT NULL,
    fonte_url text NOT NULL,
    PRIMARY KEY (versao, slug),
    UNIQUE (versao, estado),
    CONSTRAINT termo_slug_formato CHECK (slug ~ '^[a-z0-9]+(-[a-z0-9]+)*$'),
    CONSTRAINT termo_estado_valido CHECK (estado IN (
        'paga', 'paga_em_parte', 'cancelada', 'liquidada', 'empenhada', 'sem_execucao'
    )),
    CONSTRAINT termo_textos_preenchidos CHECK (
        length(termo_oficial) > 0 AND length(traducao) > 0 AND length(explicacao) > 0
    ),
    CONSTRAINT termo_fonte_preenchida CHECK (
        length(fonte_titulo) > 0 AND fonte_url ~ '^https://[^ ]+$'
    ),
    CONSTRAINT termo_sem_expressao_proibida CHECK (
        {NORMALIZA.format(c="traducao")} !~ '{PROIBIDAS}'
        AND {NORMALIZA.format(c="explicacao")} !~ '{PROIBIDAS}'
    )
);

-- Uma versão é escrita numa transação só e depois não muda: correção é versão nova.
CREATE FUNCTION nucleo.traducao_fechada() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF TG_OP = 'INSERT' AND TG_TABLE_NAME = 'termo' AND (
        SELECT publicada_em FROM nucleo.traducao WHERE versao = NEW.versao
    ) = now() THEN
        RETURN NEW;
    END IF;
    RAISE EXCEPTION 'versão da tradução já publicada; publique outra versão'
        USING ERRCODE = 'check_violation', CONSTRAINT = 'traducao_versao_fechada';
END $$;

CREATE TRIGGER termo_fechado BEFORE INSERT OR UPDATE OR DELETE ON nucleo.termo
    FOR EACH ROW EXECUTE FUNCTION nucleo.traducao_fechada();
CREATE TRIGGER traducao_fechada BEFORE UPDATE OR DELETE ON nucleo.traducao
    FOR EACH ROW EXECUTE FUNCTION nucleo.traducao_fechada();

-- No commit, a versão nova precisa traduzir os seis estados.
CREATE FUNCTION nucleo.traducao_completa() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF (SELECT count(estado) FROM nucleo.termo WHERE versao = NEW.versao) <> 6 THEN
        RAISE EXCEPTION 'a versão % não traduz os seis estados', NEW.versao
            USING ERRCODE = 'check_violation', CONSTRAINT = 'traducao_seis_estados';
    END IF;
    RETURN NULL;
END $$;

CREATE CONSTRAINT TRIGGER traducao_completa AFTER INSERT ON nucleo.traducao
    DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION nucleo.traducao_completa();

CREATE VIEW nucleo.termo_vigente AS
SELECT t.versao, tr.publicada_em, t.slug, t.estado, t.ordem, t.termo_oficial, t.traducao,
    t.explicacao, t.fonte_titulo, t.fonte_url
FROM nucleo.termo t
JOIN nucleo.traducao tr ON tr.versao = t.versao
WHERE t.versao = (SELECT max(versao) FROM nucleo.traducao);
"""

CG = "https://www.congressonacional.leg.br/legislacao-e-publicacoes/glossario-orcamentario/-/orcamentario/termo/"
FONTE = "Glossário de Termos Orçamentários do Congresso Nacional: "

# (slug, estado, termo oficial, tradução, explicação, verbete)
TERMOS_V1 = [
    (
        "paga",
        "paga",
        "Paga",
        "Todo o dinheiro reservado foi pago",
        "O governo federal pagou todo o valor que tinha reservado para esta emenda. O pagamento"
        " mostra para onde o dinheiro foi; não diz como ele foi usado na cidade.",
        "pagamento",
        "Pagamento",
    ),
    (
        "paga-em-parte",
        "paga_em_parte",
        "Paga em parte",
        "Uma parte do dinheiro já foi paga",
        "O governo federal pagou parte do valor reservado. O resto continua reservado ou foi"
        " cancelado.",
        "pagamento",
        "Pagamento",
    ),
    (
        "cancelada",
        "cancelada",
        "Reserva cancelada",
        "A reserva foi cancelada e nada foi pago",
        "O dinheiro chegou a ser reservado, mas a reserva foi cancelada antes de qualquer"
        " pagamento.",
        "restos_a_pagar",
        "Restos a Pagar",
    ),
    (
        "liquidada",
        "liquidada",
        "Liquidada",
        "Conferida, falta pagar",
        "O governo federal conferiu os documentos e reconheceu que deve pagar. O dinheiro ainda"
        " não saiu.",
        "liquidacao",
        "Liquidação",
    ),
    (
        "empenhada",
        "empenhada",
        "Empenhada",
        "Dinheiro reservado, ainda sem pagamento",
        "O governo federal separou o dinheiro no orçamento para esta emenda. Ainda não houve"
        " pagamento.",
        "empenho",
        "Empenho",
    ),
    (
        "sem-execucao",
        "sem_execucao",
        "Sem movimentação",
        "Nenhum dinheiro reservado ou pago",
        "A emenda aparece no arquivo da CGU, mas sem valor reservado nem pago até a data dos"
        " dados.",
        "emenda",
        "Emenda",
    ),
    (
        "empenhado",
        None,
        "Valor empenhado",
        "Quanto foi reservado",
        "Soma do dinheiro que o governo federal separou no orçamento para a emenda.",
        "empenho",
        "Empenho",
    ),
    (
        "liquidado",
        None,
        "Valor liquidado",
        "Quanto foi conferido para pagar",
        "Soma do que o governo conferiu e reconheceu que deve pagar.",
        "liquidacao",
        "Liquidação",
    ),
    (
        "pago",
        None,
        "Valor pago",
        "Quanto já saiu do governo federal",
        "Soma do que foi pago no próprio ano da reserva.",
        "pagamento",
        "Pagamento",
    ),
    (
        "restos-a-pagar",
        None,
        "Restos a pagar",
        "Reservado num ano, pago depois",
        "Dinheiro reservado num ano que fica para ser pago nos anos seguintes. Uma parte pode ser"
        " paga e outra cancelada.",
        "restos_a_pagar",
        "Restos a Pagar",
    ),
]


def _sql(texto: str) -> str:
    return "'" + texto.replace("'", "''") + "'"


SEMENTE = (
    "INSERT INTO nucleo.traducao (versao, responsavel, aprovada_por, nota) VALUES"
    " (1, 'professor com agente (suprido; N-03 previa João Vitor)', 'professor',"
    " 'Primeira versão: seis estados da N-02 e quatro valores.');\n"
    "INSERT INTO nucleo.termo (versao, slug, estado, ordem, termo_oficial, traducao,"
    " explicacao, fonte_titulo, fonte_url) VALUES\n"
    + ",\n".join(
        f"(1, {_sql(s)}, {_sql(e) if e else 'NULL'}, {i}, {_sql(o)}, {_sql(t)}, {_sql(x)},"
        f" {_sql(FONTE + titulo)}, {_sql(CG + verbete)})"
        for i, (s, e, o, t, x, verbete, titulo) in enumerate(TERMOS_V1, start=1)
    )
    + ";\n"
)

VALORES = (
    "empenhado_centavos, liquidado_centavos, pago_centavos, rap_inscrito_centavos,"
    " rap_cancelado_centavos, rap_pago_centavos"
)

EMENDAS = f"""
CREATE VIEW nucleo.emenda_por_lote AS
SELECT e.lote_id, e.data_referencia, e.publicado_em, e.codigo, e.codigo_oficial, e.ano,
    e.tipo_emenda, e.autor_tipo, e.autor_codigo, e.autor_nome, e.abrangencia,
    e.municipio_codigo_ibge, e.localidade, e.funcao_codigo, e.funcao_nome,
    e.subfuncao_codigo, e.subfuncao_nome, e.acao_codigo, e.acao_nome, {VALORES},
    e.fonte_id, e.arquivo, e.linha, e.extraido_em,
    nucleo.estado_execucao(e.empenhado_centavos, e.liquidado_centavos, e.pago_centavos,
        e.rap_cancelado_centavos, e.rap_pago_centavos) AS estado
FROM ingestao.emenda_por_lote e;

CREATE VIEW nucleo.emenda_vigente AS
SELECT e.*
FROM nucleo.emenda_por_lote e
WHERE e.lote_id = (SELECT lote_id FROM ingestao.emenda_vigente LIMIT 1);

-- Lotes publicados em ordem, cada um com o publicado antes dele.
CREATE VIEW nucleo.lote_publicado AS
SELECT lote_id, data_referencia, publicado_em,
    lag(lote_id) OVER (ORDER BY publicado_em, lote_id) AS lote_anterior_id,
    emendas
FROM (
    SELECT lote_id, data_referencia, publicado_em, count(*) AS emendas
    FROM ingestao.emenda_por_lote
    GROUP BY lote_id, data_referencia, publicado_em
) l;
"""

CAMPOS = [
    ("empenhado_centavos", "empenhado"),
    ("liquidado_centavos", "liquidado"),
    ("pago_centavos", "pago"),
    ("rap_inscrito_centavos", "rap_inscrito"),
    ("rap_cancelado_centavos", "rap_cancelado"),
    ("rap_pago_centavos", "rap_pago"),
]

_COMPARA_VALORES = "\n".join(
    f"        UNION ALL SELECT 'valor', '{nome}', a.{col}::text, d.{col}::text"
    f" WHERE a.{col} <> d.{col}"
    for col, nome in CAMPOS
)

MUDANCAS = f"""
-- N-05: pareia pelo código e devolve uma linha por campo alterado.
CREATE FUNCTION nucleo.mudancas_do_lote(p_lote_id bigint)
RETURNS TABLE (
    lote_id bigint, lote_anterior_id bigint, codigo text, ano smallint,
    municipio_antes char(7), municipio_depois char(7), tipo text, campo text,
    antes text, depois text
)
LANGUAGE sql STABLE AS $$
    WITH par AS (
        SELECT lote_id, lote_anterior_id FROM nucleo.lote_publicado
        WHERE lote_id = p_lote_id AND lote_anterior_id IS NOT NULL
    ),
    depois AS (SELECT e.* FROM nucleo.emenda_por_lote e JOIN par ON e.lote_id = par.lote_id),
    antes AS (
        SELECT e.* FROM nucleo.emenda_por_lote e JOIN par ON e.lote_id = par.lote_anterior_id
    )
    SELECT par.lote_id, par.lote_anterior_id, coalesce(d.codigo, a.codigo),
        coalesce(d.ano, a.ano), a.municipio_codigo_ibge, d.municipio_codigo_ibge,
        m.tipo, m.campo, m.antes, m.depois
    FROM par
    CROSS JOIN antes a
    FULL JOIN depois d ON d.codigo = a.codigo
    CROSS JOIN LATERAL (
        SELECT 'nova'::text AS tipo, 'emenda'::text AS campo, NULL::text AS antes,
            d.estado AS depois
        WHERE a.codigo IS NULL
        UNION ALL SELECT 'removida', 'emenda', a.estado, NULL WHERE d.codigo IS NULL
        UNION ALL SELECT 'estado', 'estado', a.estado, d.estado WHERE a.estado <> d.estado
        UNION ALL SELECT 'local', 'local',
            concat_ws(' ', a.municipio_codigo_ibge, a.localidade),
            concat_ws(' ', d.municipio_codigo_ibge, d.localidade)
            WHERE a.codigo IS NOT NULL AND d.codigo IS NOT NULL
                AND (a.municipio_codigo_ibge, a.localidade)
                IS DISTINCT FROM (d.municipio_codigo_ibge, d.localidade)
{_COMPARA_VALORES}
    ) m
$$;
"""

# CROSS JOIN par + FULL JOIN: o FULL JOIN entre antes e depois precisa do par só para
# saber os ids. Como par tem no máximo uma linha, o resultado não se multiplica.
MUDANCAS = MUDANCAS.replace(
    "    FROM par\n    CROSS JOIN antes a\n    FULL JOIN depois d ON d.codigo = a.codigo\n",
    "    FROM antes a\n    FULL JOIN depois d ON d.codigo = a.codigo\n    CROSS JOIN par\n",
)

GRANTS = """
GRANT USAGE ON SCHEMA nucleo TO rastro_leitura;
GRANT SELECT ON nucleo.termo_vigente, nucleo.traducao, nucleo.emenda_por_lote,
    nucleo.emenda_vigente, nucleo.lote_publicado TO rastro_leitura;
GRANT EXECUTE ON FUNCTION nucleo.estado_execucao(bigint, bigint, bigint, bigint, bigint),
    nucleo.mudancas_do_lote(bigint) TO rastro_leitura;
REVOKE EXECUTE ON FUNCTION nucleo.traducao_fechada(), nucleo.traducao_completa() FROM PUBLIC;
"""


def upgrade() -> None:
    op.execute(ESTADO)
    op.execute(TRADUCAO)
    op.execute(SEMENTE)
    op.execute(EMENDAS)
    op.execute(MUDANCAS)
    op.execute(GRANTS)


def downgrade() -> None:
    op.execute("DROP FUNCTION nucleo.mudancas_do_lote(bigint)")
    op.execute("DROP VIEW nucleo.lote_publicado, nucleo.emenda_vigente, nucleo.emenda_por_lote")
    op.execute("DROP VIEW nucleo.termo_vigente")
    op.execute("DROP TABLE nucleo.termo, nucleo.traducao")
    op.execute("DROP FUNCTION nucleo.traducao_fechada(), nucleo.traducao_completa()")
    op.execute("DROP FUNCTION nucleo.estado_execucao(bigint, bigint, bigint, bigint, bigint)")
