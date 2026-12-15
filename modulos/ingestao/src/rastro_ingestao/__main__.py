"""CLI do módulo: importar, atualizar e agendar. O banco vem de RASTRO_DATABASE_URL.

    python -m rastro_ingestao importar --arquivo X.zip --data-referencia AAAA-MM-DD
    python -m rastro_ingestao atualizar
    python -m rastro_ingestao agendar

`importar` e `atualizar` terminam e mostram o relatório em JSON no stdout.
Saída: 0 publicado ou sem mudança; 1 recusado ou falhou; 2 uso errado; 3 ocupado.

`agendar` fica no ar e atualiza às 04:00 de Recife. Variáveis opcionais:
RASTRO_CARGA_AO_SUBIR=nao não recupera ao subir a execução perdida;
RASTRO_CARGA_SINAL=<arquivo> é tocado a cada minuto, para o healthcheck.
"""

import argparse
import json
import logging
import os
import signal
import sys
import threading
from datetime import date
from pathlib import Path
from types import FrameType

import psycopg

from rastro_ingestao.atualizacao import agendar, atualizar, verificada_desde
from rastro_ingestao.importacao import SAIDA_FALHA, Resultado, importar


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m rastro_ingestao")
    sub = parser.add_subparsers(dest="comando", required=True)
    imp = sub.add_parser("importar", help="importa um ZIP da CGU já baixado e publica o lote")
    imp.add_argument("--arquivo", type=Path, required=True, help="ZIP de emendas da CGU")
    imp.add_argument(
        "--data-referencia",
        type=date.fromisoformat,
        required=True,
        help="dia do Last-Modified do ZIP, no horário de Recife (AAAA-MM-DD)",
    )
    sub.add_parser("atualizar", help="verifica a fonte agora e importa se ela mudou")
    sub.add_parser("agendar", help="fica no ar e atualiza todo dia às 04:00 de Recife")
    args = parser.parse_args(argv)

    url = os.environ.get("RASTRO_DATABASE_URL")
    if not url:
        print("Defina RASTRO_DATABASE_URL com a URL do banco.", file=sys.stderr)
        return 2
    dsn = url.replace("postgresql+psycopg://", "postgresql://", 1)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

    if args.comando == "agendar":
        return _agendar(dsn)
    try:
        if args.comando == "atualizar":
            resultado = atualizar(dsn)
        else:
            resultado = importar(dsn, args.arquivo, args.data_referencia)
    except OSError as erro:
        print(f"Não foi possível ler {args.arquivo}: {erro.strerror}", file=sys.stderr)
        return SAIDA_FALHA
    except psycopg.Error as erro:
        # Só o tipo: a mensagem pode repetir partes da URL, que tem a senha.
        print(f"Erro no banco: {type(erro).__name__}", file=sys.stderr)
        return SAIDA_FALHA
    _mostrar(resultado)
    return resultado.saida


def _mostrar(resultado: Resultado) -> None:
    print(json.dumps(resultado.relatorio, ensure_ascii=False, indent=2), flush=True)


def _agendar(dsn: str) -> int:
    parar = threading.Event()

    def _terminar(_sinal: int, _quadro: FrameType | None) -> None:
        # A exceção interrompe também um download ou importação em curso.
        parar.set()
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, _terminar)
    signal.signal(signal.SIGINT, _terminar)

    recuperar = os.environ.get("RASTRO_CARGA_AO_SUBIR", "sim") != "nao"
    sinal = os.environ.get("RASTRO_CARGA_SINAL")
    try:
        agendar(
            executar=lambda: _mostrar(atualizar(dsn)),
            em_dia=lambda momento: not recuperar or verificada_desde(dsn, momento),
            parar=parar,
            sinal_de_vida=(lambda: Path(sinal).touch()) if sinal else (lambda: None),
        )
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
