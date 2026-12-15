"""Baixa o ZIP da CGU com GET condicional. Só biblioteca padrão.

A URL oficial redireciona para outro host. Cada salto é conferido: só HTTPS e só os
dois hosts da CGU, para um redirecionamento trocado não virar dado publicado.
"""

import http.client
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import datetime
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import IO
from urllib.parse import urlsplit

ORIGENS = frozenset(
    {
        ("https", "portaldatransparencia.gov.br"),
        ("https", "dadosabertos-download.cgu.gov.br"),
    }
)
USER_AGENT = "rastro-ingestao"
TAMANHO_MAXIMO = 500 * 1024 * 1024
TIMEOUT_SOCKET = 60.0
TIMEOUT_TOTAL = 600.0
ESPERAS = (5.0, 30.0)  # segundos entre as tentativas: são 3 ao todo
BLOCO = 256 * 1024


class FalhaNoDownload(Exception):
    def __init__(self, motivo: str, mensagem: str, passageira: bool = False) -> None:
        super().__init__(mensagem)
        self.motivo = motivo
        self.passageira = passageira


@dataclass(frozen=True, slots=True)
class Baixado:
    etag: str | None
    last_modified: datetime


def baixar(url: str, destino: Path, etag: str | None) -> Baixado | None:
    """Grava o arquivo em `destino`. None se a fonte responder que não mudou (304)."""
    for espera in (*ESPERAS, None):
        try:
            return _tentar(url, destino, etag)
        except FalhaNoDownload as falha:
            if espera is None or not falha.passageira:
                raise
            time.sleep(espera)
    raise AssertionError("inalcançável")


def _conferir_origem(url: str) -> None:
    partes = urlsplit(url)
    if (partes.scheme, partes.hostname) not in ORIGENS:
        raise FalhaNoDownload("resposta_inesperada", f"origem não permitida: {partes.hostname}")


class _SoOrigensConhecidas(urllib.request.HTTPRedirectHandler):
    def redirect_request(
        self,
        req: urllib.request.Request,
        fp: IO[bytes],
        code: int,
        msg: str,
        headers: http.client.HTTPMessage,
        newurl: str,
    ) -> urllib.request.Request | None:
        _conferir_origem(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _tentar(url: str, destino: Path, etag: str | None) -> Baixado | None:
    _conferir_origem(url)
    pedido = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    if etag:
        pedido.add_header("If-None-Match", etag)
    prazo = time.monotonic() + TIMEOUT_TOTAL
    try:
        with (
            urllib.request.build_opener(_SoOrigensConhecidas).open(
                pedido, timeout=TIMEOUT_SOCKET
            ) as resposta,
            destino.open("wb") as arquivo,
        ):
            return _receber(resposta, arquivo, prazo)
    except urllib.error.HTTPError as erro:
        erro.close()
        if erro.code == 304 and etag:
            return None
        if erro.code == 429 or erro.code >= 500:
            raise FalhaNoDownload("fonte_indisponivel", f"HTTP {erro.code}", True) from erro
        raise FalhaNoDownload("resposta_inesperada", f"HTTP {erro.code}") from erro
    except TimeoutError as erro:
        raise FalhaNoDownload("tempo_esgotado", "a fonte parou de responder", True) from erro
    except (urllib.error.URLError, http.client.HTTPException, ConnectionError) as erro:
        if isinstance(getattr(erro, "reason", None), TimeoutError):
            raise FalhaNoDownload("tempo_esgotado", "sem conexão com a fonte", True) from erro
        raise FalhaNoDownload("fonte_indisponivel", f"{type(erro).__name__}: {erro}", True) from (
            erro
        )


def _receber(resposta: http.client.HTTPResponse, arquivo: IO[bytes], prazo: float) -> Baixado:
    if resposta.status != 200:
        raise FalhaNoDownload("resposta_inesperada", f"HTTP {resposta.status}")
    try:
        last_modified = parsedate_to_datetime(resposta.headers["Last-Modified"])
    except (TypeError, ValueError) as erro:
        # É a data de referência do lote: sem ela não dá para publicar.
        raise FalhaNoDownload("resposta_inesperada", "resposta sem Last-Modified") from erro
    if last_modified.tzinfo is None:
        raise FalhaNoDownload("resposta_inesperada", "Last-Modified sem fuso")

    declarado = resposta.headers.get("Content-Length")
    recebido = 0
    while bloco := resposta.read(BLOCO):
        recebido += len(bloco)
        if recebido > TAMANHO_MAXIMO:
            raise FalhaNoDownload("resposta_inesperada", f"mais de {TAMANHO_MAXIMO} bytes")
        if time.monotonic() > prazo:
            raise FalhaNoDownload("tempo_esgotado", "download passou do prazo total", True)
        arquivo.write(bloco)
    if declarado is not None and recebido != int(declarado):
        raise FalhaNoDownload(
            "fonte_indisponivel", f"corpo com {recebido} de {declarado} bytes", True
        )
    etag = resposta.headers.get("ETag")
    return Baixado(etag if etag and len(etag) <= 200 else None, last_modified)
