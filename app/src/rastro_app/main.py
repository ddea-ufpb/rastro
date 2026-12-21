"""Rastro: compõe as rotas dos módulos num único FastAPI.

O banco vem de RASTRO_DATABASE_URL. As conexões ficam num pool sem conexão mínima:
o Neon (hospedagem) dorme quando ninguém consulta, e conexão parada o manteria
acordado.
"""

import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from psycopg_pool import ConnectionPool

from rastro_consulta.api import router as consulta
from rastro_nucleo.api import router as nucleo
from rastro_saida.api import router as saida

DESCRICAO = (
    "Emendas parlamentares federais destinadas aos municípios da Paraíba, com o estado de"
    " execução em linguagem simples. Fonte: Portal da Transparência (CGU). Acesso público,"
    " sem cadastro."
)


def criar_pool(url: str) -> ConnectionPool:
    dsn = url.replace("postgresql+psycopg://", "postgresql://", 1)
    return ConnectionPool(
        dsn,
        min_size=0,
        max_size=int(os.environ.get("RASTRO_POOL_MAXIMO", "5")),
        max_idle=60,
        timeout=15,
        kwargs={"connect_timeout": 15, "application_name": "rastro-api"},
        open=False,
    )


@asynccontextmanager
async def ciclo(app: FastAPI) -> AsyncIterator[None]:
    url = os.environ.get("RASTRO_DATABASE_URL")
    if url and not hasattr(app.state, "pool"):
        app.state.pool = criar_pool(url)
    pool = getattr(app.state, "pool", None)
    if pool is not None:
        pool.open()
    yield
    if pool is not None:
        pool.close()


app = FastAPI(title="Rastro", version="0.1.0", description=DESCRICAO, lifespan=ciclo)
app.include_router(consulta)
app.include_router(nucleo)
app.include_router(saida)


@app.get("/health", include_in_schema=False)
def health() -> dict[str, str]:
    return {"status": "ok"}
