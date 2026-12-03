"""Contrato do lote publicado: fonte, lote, lote_vigente, emenda e a view de leitura.

As regras ficam no banco:
- lote: nasce em_andamento; ciclo de vida por CHECK + trigger de transição;
  publicado não muda nem some;
- lote_vigente: uma linha só (id = 1), sempre apontando para lote publicado;
- emenda: proveniência NOT NULL; só muda enquanto o lote está em_andamento;
- leitura: papel rastro_leitura só enxerga a view emenda_vigente.

Revision ID: 0001
Revises:
Create Date: 2026-12-03
"""

from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

PAPEIS = """
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'rastro_carga') THEN
        CREATE ROLE rastro_carga NOLOGIN;
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'rastro_leitura') THEN
        CREATE ROLE rastro_leitura NOLOGIN;
    END IF;
END
$$;
REVOKE ALL ON SCHEMA ingestao FROM PUBLIC;
"""

TABELAS = """
CREATE TABLE ingestao.fonte (
    id smallint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nome text NOT NULL UNIQUE,
    url_download text NOT NULL,
    CONSTRAINT fonte_url_https CHECK (url_download LIKE 'https://%')
);

CREATE TABLE ingestao.lote (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    fonte_id smallint NOT NULL REFERENCES ingestao.fonte (id),
    status text NOT NULL,
    iniciado_em timestamptz NOT NULL DEFAULT now(),
    arquivo_nome text,
    sha256 char(64),
    data_referencia date,
    publicado_em timestamptz,
    motivo_falha text,
    CONSTRAINT lote_status_valido
        CHECK (status IN ('em_andamento', 'validado', 'publicado', 'falhou')),
    CONSTRAINT lote_sha256_formato CHECK (sha256 ~ '^[0-9a-f]{64}$'),
    CONSTRAINT lote_motivo_falha_valido CHECK (motivo_falha IN (
        'formato_inesperado', 'queda_de_volume', 'descartes_acima_do_limite',
        'interrompido', 'tempo_esgotado', 'fonte_indisponivel', 'erro_interno'
    )),
    CONSTRAINT lote_publicado_tem_data
        CHECK ((status = 'publicado') = (publicado_em IS NOT NULL)),
    CONSTRAINT lote_falhou_tem_motivo
        CHECK ((status = 'falhou') = (motivo_falha IS NOT NULL)),
    CONSTRAINT lote_validado_tem_arquivo CHECK (
        status NOT IN ('validado', 'publicado')
        OR (arquivo_nome IS NOT NULL AND sha256 IS NOT NULL AND data_referencia IS NOT NULL)
    )
);

-- Idempotência: o mesmo arquivo da mesma fonte não vira dois lotes válidos.
-- Lotes que falharam ficam fora, para permitir retentativa.
CREATE UNIQUE INDEX lote_fonte_sha256_unico
    ON ingestao.lote (fonte_id, sha256)
    WHERE status <> 'falhou';

CREATE TABLE ingestao.lote_vigente (
    id smallint PRIMARY KEY DEFAULT 1,
    lote_id bigint NOT NULL REFERENCES ingestao.lote (id),
    trocado_em timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT lote_vigente_linha_unica CHECK (id = 1)
);

CREATE TABLE ingestao.emenda (
    lote_id bigint NOT NULL REFERENCES ingestao.lote (id),
    codigo text NOT NULL,
    ano smallint NOT NULL,
    municipio_codigo_ibge char(7),
    fonte_id smallint NOT NULL REFERENCES ingestao.fonte (id),
    arquivo text NOT NULL,
    linha integer NOT NULL,
    extraido_em timestamptz NOT NULL,
    PRIMARY KEY (lote_id, codigo),
    CONSTRAINT emenda_codigo_tamanho CHECK (length(codigo) BETWEEN 1 AND 32),
    CONSTRAINT emenda_ano_valido CHECK (ano BETWEEN 2014 AND 2100),
    CONSTRAINT emenda_municipio_ibge CHECK (municipio_codigo_ibge ~ '^[0-9]{7}$'),
    CONSTRAINT emenda_arquivo_preenchido CHECK (length(arquivo) > 0),
    CONSTRAINT emenda_linha_positiva CHECK (linha > 0)
);
"""

# Toda função com search_path fixo e sem SECURITY DEFINER.
FUNCOES = """
CREATE FUNCTION ingestao.lote_transicao() RETURNS trigger
LANGUAGE plpgsql SET search_path = pg_catalog, ingestao AS $$
BEGIN
    IF OLD.status IN ('publicado', 'falhou') THEN
        RAISE EXCEPTION 'lote % está %: não pode mais mudar', OLD.id, OLD.status
            USING ERRCODE = 'P0001';
    END IF;
    IF NEW.status <> OLD.status
        AND NEW.status IN ('em_andamento', 'validado', 'publicado', 'falhou')
        AND NOT (
            (OLD.status = 'em_andamento' AND NEW.status IN ('validado', 'falhou'))
            OR (OLD.status = 'validado' AND NEW.status IN ('publicado', 'falhou'))
        )
    THEN
        RAISE EXCEPTION 'transição de lote proibida: % -> %', OLD.status, NEW.status
            USING ERRCODE = 'P0001';
    END IF;
    RETURN NEW;
END
$$;

-- Lote nasce em_andamento: sem isso, um INSERT direto como 'publicado' pularia o ciclo.
CREATE FUNCTION ingestao.lote_nasce_em_andamento() RETURNS trigger
LANGUAGE plpgsql SET search_path = pg_catalog, ingestao AS $$
BEGIN
    -- Status fora do domínio fica para o CHECK lote_status_valido (23514).
    IF NEW.status IN ('validado', 'publicado', 'falhou') THEN
        RAISE EXCEPTION 'lote novo precisa começar em_andamento (veio %)', NEW.status
            USING ERRCODE = 'P0001';
    END IF;
    RETURN NEW;
END
$$;

CREATE FUNCTION ingestao.lote_impede_apagar_publicado() RETURNS trigger
LANGUAGE plpgsql SET search_path = pg_catalog, ingestao AS $$
BEGIN
    IF OLD.status = 'publicado' THEN
        RAISE EXCEPTION 'lote % está publicado: é trilha de auditoria e não pode ser apagado',
            OLD.id USING ERRCODE = 'P0001';
    END IF;
    RETURN OLD;
END
$$;

CREATE FUNCTION ingestao.impede_truncate() RETURNS trigger
LANGUAGE plpgsql SET search_path = pg_catalog, ingestao AS $$
BEGIN
    RAISE EXCEPTION 'TRUNCATE em %.% é proibido', TG_TABLE_SCHEMA, TG_TABLE_NAME
        USING ERRCODE = 'P0001';
END
$$;

CREATE FUNCTION ingestao.lote_vigente_exige_publicado() RETURNS trigger
LANGUAGE plpgsql SET search_path = pg_catalog, ingestao AS $$
DECLARE
    v_status text;
BEGIN
    SELECT status INTO v_status FROM ingestao.lote WHERE id = NEW.lote_id FOR SHARE;
    -- Lote inexistente: deixa a FK recusar (23503).
    IF FOUND AND v_status <> 'publicado' THEN
        RAISE EXCEPTION 'lote vigente precisa estar publicado (lote % está %)',
            NEW.lote_id, v_status USING ERRCODE = 'P0001';
    END IF;
    RETURN NEW;
END
$$;

CREATE FUNCTION ingestao.lote_vigente_impede_apagar() RETURNS trigger
LANGUAGE plpgsql SET search_path = pg_catalog, ingestao AS $$
BEGIN
    RAISE EXCEPTION 'o lote vigente não pode ser apagado, só trocado' USING ERRCODE = 'P0001';
END
$$;

-- FOR SHARE: conflita com o UPDATE de status do lote. Sem ele, em READ COMMITTED,
-- uma emenda entraria num lote que outra transação acabou de validar.
CREATE FUNCTION ingestao.emenda_exige_lote_aberto() RETURNS trigger
LANGUAGE plpgsql SET search_path = pg_catalog, ingestao AS $$
DECLARE
    v_status text;
BEGIN
    IF TG_OP IN ('UPDATE', 'DELETE') THEN
        SELECT status INTO v_status FROM ingestao.lote WHERE id = OLD.lote_id FOR SHARE;
        IF FOUND AND v_status <> 'em_andamento' THEN
            RAISE EXCEPTION 'lote % está %: emendas não podem mudar', OLD.lote_id, v_status
                USING ERRCODE = 'P0001';
        END IF;
    END IF;
    IF TG_OP IN ('INSERT', 'UPDATE') THEN
        SELECT status INTO v_status FROM ingestao.lote WHERE id = NEW.lote_id FOR SHARE;
        IF FOUND AND v_status <> 'em_andamento' THEN
            RAISE EXCEPTION 'lote % está %: não recebe emendas', NEW.lote_id, v_status
                USING ERRCODE = 'P0001';
        END IF;
        RETURN NEW;
    END IF;
    RETURN OLD;
END
$$;
"""

TRIGGERS = """
CREATE TRIGGER lote_nasce_em_andamento BEFORE INSERT ON ingestao.lote
    FOR EACH ROW EXECUTE FUNCTION ingestao.lote_nasce_em_andamento();
CREATE TRIGGER lote_transicao BEFORE UPDATE ON ingestao.lote
    FOR EACH ROW EXECUTE FUNCTION ingestao.lote_transicao();
CREATE TRIGGER lote_impede_apagar_publicado BEFORE DELETE ON ingestao.lote
    FOR EACH ROW EXECUTE FUNCTION ingestao.lote_impede_apagar_publicado();
CREATE TRIGGER lote_vigente_exige_publicado BEFORE INSERT OR UPDATE ON ingestao.lote_vigente
    FOR EACH ROW EXECUTE FUNCTION ingestao.lote_vigente_exige_publicado();
CREATE TRIGGER lote_vigente_impede_apagar BEFORE DELETE ON ingestao.lote_vigente
    FOR EACH ROW EXECUTE FUNCTION ingestao.lote_vigente_impede_apagar();
CREATE TRIGGER emenda_exige_lote_aberto BEFORE INSERT OR UPDATE OR DELETE ON ingestao.emenda
    FOR EACH ROW EXECUTE FUNCTION ingestao.emenda_exige_lote_aberto();
CREATE TRIGGER lote_impede_truncate BEFORE TRUNCATE ON ingestao.lote
    FOR EACH STATEMENT EXECUTE FUNCTION ingestao.impede_truncate();
CREATE TRIGGER lote_vigente_impede_truncate BEFORE TRUNCATE ON ingestao.lote_vigente
    FOR EACH STATEMENT EXECUTE FUNCTION ingestao.impede_truncate();
CREATE TRIGGER emenda_impede_truncate BEFORE TRUNCATE ON ingestao.emenda
    FOR EACH STATEMENT EXECUTE FUNCTION ingestao.impede_truncate();
"""

VIEW = """
CREATE VIEW ingestao.emenda_vigente WITH (security_barrier) AS
SELECT
    e.lote_id,
    l.data_referencia,
    l.publicado_em,
    e.codigo,
    e.ano,
    e.municipio_codigo_ibge,
    e.fonte_id,
    e.arquivo,
    e.linha,
    e.extraido_em
FROM ingestao.lote_vigente v
JOIN ingestao.lote l ON l.id = v.lote_id
JOIN ingestao.emenda e ON e.lote_id = v.lote_id;
"""

# rastro_carga: só DML (nunca TRUNCATE, REFERENCES ou TRIGGER) e não é dona de nada.
# rastro_leitura: só a view.
GRANTS = """
GRANT USAGE ON SCHEMA ingestao TO rastro_carga, rastro_leitura;
GRANT SELECT, INSERT, UPDATE, DELETE
    ON ingestao.fonte, ingestao.lote, ingestao.lote_vigente, ingestao.emenda
    TO rastro_carga;
GRANT USAGE ON ALL SEQUENCES IN SCHEMA ingestao TO rastro_carga;
GRANT SELECT ON ingestao.emenda_vigente TO rastro_leitura;
"""


def upgrade() -> None:
    op.execute(PAPEIS)
    op.execute(TABELAS)
    op.execute(FUNCOES)
    op.execute(TRIGGERS)
    op.execute(VIEW)
    op.execute(GRANTS)


def downgrade() -> None:
    # Os papéis ficam: são do cluster e compartilhados pelos schemas dos outros módulos.
    # O schema também fica, porque guarda ingestao.alembic_version.
    op.execute("DROP VIEW ingestao.emenda_vigente")
    op.execute("DROP TABLE ingestao.emenda, ingestao.lote_vigente, ingestao.lote, ingestao.fonte")
    op.execute(
        """
        DROP FUNCTION ingestao.lote_transicao(), ingestao.lote_nasce_em_andamento(),
            ingestao.lote_impede_apagar_publicado(),
            ingestao.impede_truncate(), ingestao.lote_vigente_exige_publicado(),
            ingestao.lote_vigente_impede_apagar(), ingestao.emenda_exige_lote_aberto()
        """
    )
    op.execute("REVOKE ALL ON SCHEMA ingestao FROM rastro_carga, rastro_leitura")
