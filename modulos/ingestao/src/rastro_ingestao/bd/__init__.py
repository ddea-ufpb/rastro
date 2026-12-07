"""Banco do módulo ingestao: migrações Alembic do schema `ingestao`.

As regras de dados (lote publicado imutável, um único vigente, proveniência
obrigatória) moram no PostgreSQL. Este pacote só aplica e desfaz as migrações.
"""

from importlib.resources import files

from alembic import command
from alembic.config import Config

SCHEMA = "ingestao"


def _config(url: str) -> Config:
    cfg = Config()
    cfg.set_main_option("script_location", str(files("rastro_ingestao.bd") / "migracoes"))
    cfg.attributes["url"] = url
    return cfg


def migrar(url: str, alvo: str = "head") -> None:
    """Aplica as migrações do schema `ingestao` até `alvo`."""
    command.upgrade(_config(url), alvo)


def rebaixar(url: str, alvo: str = "base") -> None:
    """Desfaz as migrações até `alvo`. Apaga dados: use só em teste ou com cuidado."""
    command.downgrade(_config(url), alvo)


def versao_atual(url: str) -> None:
    """Mostra a revisão aplicada."""
    command.current(_config(url))
