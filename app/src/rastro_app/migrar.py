"""Aplica as migrações de todos os módulos, na ordem em que um depende do outro.

    python -m rastro_app.migrar

ingestao publica o lote; nucleo lê as views da ingestão; saida lê as do núcleo.
"""

import os
import sys

from rastro_ingestao.bd import migrar as migrar_ingestao
from rastro_nucleo.bd import migrar as migrar_nucleo
from rastro_saida.bd import migrar as migrar_saida

ORDEM = (("ingestao", migrar_ingestao), ("nucleo", migrar_nucleo), ("saida", migrar_saida))


def main() -> int:
    url = os.environ.get("RASTRO_DATABASE_URL")
    if not url:
        print("Defina RASTRO_DATABASE_URL com a URL do banco.", file=sys.stderr)
        return 2
    for nome, migrar in ORDEM:
        print(f"migrando {nome}", flush=True)
        migrar(url)
    return 0


if __name__ == "__main__":
    sys.exit(main())
