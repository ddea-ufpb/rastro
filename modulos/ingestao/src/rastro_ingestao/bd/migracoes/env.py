"""Ambiente Alembic do schema `ingestao` (só modo online, SQL explícito)."""

from alembic import context
from sqlalchemy import create_engine, text
from sqlalchemy.pool import NullPool

from rastro_ingestao.bd import SCHEMA

# Chave do lock consultivo das migrações do módulo ingestao ("rastro-ingestao").
CHAVE_LOCK_MIGRACAO = 0x7261737472_01

config = context.config
url = config.attributes["url"]

engine = create_engine(url, poolclass=NullPool)
with engine.connect() as conexao:
    with conexao.begin():
        # Serializa migrações concorrentes (ex.: dois contêineres subindo juntos).
        conexao.execute(text("SELECT pg_advisory_xact_lock(:k)"), {"k": CHAVE_LOCK_MIGRACAO})
        # Depois do lock consultivo (esperar a outra migração é normal): não ficar
        # preso atrás de leitores nem rodar DDL sem limite.
        conexao.execute(text("SET LOCAL lock_timeout = '10s'"))
        conexao.execute(text("SET LOCAL statement_timeout = '5min'"))
        conexao.execute(text(f"CREATE SCHEMA IF NOT EXISTS {SCHEMA}"))
        context.configure(
            connection=conexao,
            version_table_schema=SCHEMA,
            include_schemas=True,
            transaction_per_migration=False,
        )
        context.run_migrations()
engine.dispose()
