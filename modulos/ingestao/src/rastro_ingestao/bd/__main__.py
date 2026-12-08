"""CLI: python -m rastro_ingestao.bd upgrade|downgrade|current.

A URL vem de RASTRO_DATABASE_URL (ex.: postgresql+psycopg://usuario@host/banco).
"""

import argparse
import os
import sys

from rastro_ingestao.bd import migrar, rebaixar, versao_atual


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m rastro_ingestao.bd")
    sub = parser.add_subparsers(dest="comando", required=True)
    up = sub.add_parser("upgrade", help="aplica migrações")
    up.add_argument("alvo", nargs="?", default="head")
    down = sub.add_parser("downgrade", help="desfaz migrações (apaga dados)")
    down.add_argument("alvo", nargs="?", default="base")
    down.add_argument("--sim-apagar-dados", action="store_true", dest="confirmado")
    sub.add_parser("current", help="mostra a revisão aplicada")
    args = parser.parse_args(argv)

    if args.comando == "downgrade" and not args.confirmado:
        print(
            "Recusado: downgrade apaga dados do schema ingestao. "
            "Repita com --sim-apagar-dados se for isso mesmo.",
            file=sys.stderr,
        )
        return 2

    url = os.environ.get("RASTRO_DATABASE_URL")
    if not url:
        print("Defina RASTRO_DATABASE_URL com a URL do banco.", file=sys.stderr)
        return 2

    if args.comando == "upgrade":
        migrar(url, args.alvo)
    elif args.comando == "downgrade":
        rebaixar(url, args.alvo)
    else:
        versao_atual(url)
    return 0


if __name__ == "__main__":
    sys.exit(main())
