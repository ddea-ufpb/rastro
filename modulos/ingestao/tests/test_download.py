"""Download condicional contra um servidor local. Nenhum teste acessa a CGU."""

from __future__ import annotations

import socket
import time
from datetime import UTC, datetime
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from typing import TYPE_CHECKING

import pytest

from rastro_ingestao import download
from rastro_ingestao.download import FalhaNoDownload, baixar

if TYPE_CHECKING:  # conftest não é importável em --import-mode=importlib
    from conftest import FonteFalsa


@pytest.fixture
def destino(tmp_path: Path) -> Path:
    return tmp_path / "a.zip"


def _status(codigo: int):
    def _responde(h: BaseHTTPRequestHandler) -> None:
        h.send_response(codigo)
        h.end_headers()

    return _responde


def _redireciona(para: str):
    def _responde(h: BaseHTTPRequestHandler) -> None:
        h.send_response(302)
        h.send_header("Location", para)
        h.end_headers()

    return _responde


def _recusa(fonte: FonteFalsa, destino: Path, motivo: str, pedidos: int) -> None:
    with pytest.raises(FalhaNoDownload) as falha:
        baixar(fonte.url, destino, None)
    assert falha.value.motivo == motivo, falha.value
    assert len(fonte.pedidos) == pedidos


def test_baixa_seguindo_o_redirecionamento(fonte_falsa: FonteFalsa, destino: Path) -> None:
    fonte_falsa.corpo = b"x" * (download.BLOCO * 2 + 7)
    baixado = baixar(fonte_falsa.url, destino, None)
    assert destino.read_bytes() == fonte_falsa.corpo
    assert baixado.etag == '"v1"'
    assert baixado.last_modified == datetime(2026, 12, 14, 18, 13, 2, tzinfo=UTC)
    assert [p["caminho"] for p in fonte_falsa.pedidos] == ["/inicio", "/arquivo.zip"]
    assert {p["User-Agent"] for p in fonte_falsa.pedidos} == {"rastro-ingestao"}


def test_304_nao_baixa(fonte_falsa: FonteFalsa, destino: Path) -> None:
    assert baixar(fonte_falsa.url, destino, '"v1"') is None
    # O cabeçalho sobrevive ao redirecionamento.
    assert fonte_falsa.pedidos[-1]["If-None-Match"] == '"v1"'


def test_304_sem_ter_pedido(fonte_falsa: FonteFalsa, destino: Path) -> None:
    fonte_falsa.roteiro = [_status(304)]
    _recusa(fonte_falsa, destino, "resposta_inesperada", 1)


@pytest.mark.parametrize("codigo", [429, 500, 503])
def test_falha_passageira_tenta_de_novo(
    fonte_falsa: FonteFalsa, destino: Path, codigo: int
) -> None:
    fonte_falsa.roteiro = [_status(codigo), _status(codigo)]
    assert baixar(fonte_falsa.url, destino, None) is not None
    assert destino.read_bytes() == b"zip"


def test_desiste_depois_de_tres_tentativas(fonte_falsa: FonteFalsa, destino: Path) -> None:
    fonte_falsa.roteiro = [_status(503)] * 5
    _recusa(fonte_falsa, destino, "fonte_indisponivel", 3)


@pytest.mark.parametrize("codigo", [403, 404])
def test_erro_definitivo_nao_insiste(fonte_falsa: FonteFalsa, destino: Path, codigo: int) -> None:
    fonte_falsa.roteiro = [_status(codigo)]
    _recusa(fonte_falsa, destino, "resposta_inesperada", 1)


def test_corpo_incompleto(fonte_falsa: FonteFalsa, destino: Path) -> None:
    fonte_falsa.tamanho_declarado = 1000
    _recusa(fonte_falsa, destino, "fonte_indisponivel", 6)  # 3 tentativas de 2 saltos


@pytest.mark.parametrize(
    "para", ["http://localhost/x", "https://exemplo.com/x", "https://127.0.0.1/x"]
)
def test_redirecionamento_para_outra_origem(
    fonte_falsa: FonteFalsa, destino: Path, para: str
) -> None:
    fonte_falsa.roteiro = [_redireciona(para)]
    _recusa(fonte_falsa, destino, "resposta_inesperada", 1)


def test_origens_de_producao() -> None:
    assert {esquema for esquema, _ in download.ORIGENS} == {"https"}
    with pytest.raises(FalhaNoDownload, match="origem"):
        baixar("http://portaldatransparencia.gov.br/x", Path("/nao/usado"), None)


def test_grande_demais(
    fonte_falsa: FonteFalsa, destino: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(download, "TAMANHO_MAXIMO", 2)
    _recusa(fonte_falsa, destino, "resposta_inesperada", 2)


@pytest.mark.parametrize("valor", [None, "ontem", "Mon, 14 Dec 2026 18:13:02 -0000"])
def test_last_modified_inutil(fonte_falsa: FonteFalsa, destino: Path, valor: str | None) -> None:
    fonte_falsa.last_modified = valor
    _recusa(fonte_falsa, destino, "resposta_inesperada", 2)


def test_etag_ausente_ou_longo_e_ignorado(fonte_falsa: FonteFalsa, destino: Path) -> None:
    for etag in (None, '"' + "x" * 200 + '"'):
        fonte_falsa.etag = etag
        assert baixar(fonte_falsa.url, destino, None).etag is None


def test_outro_status_de_sucesso(fonte_falsa: FonteFalsa, destino: Path) -> None:
    fonte_falsa.roteiro = [_status(204)]
    _recusa(fonte_falsa, destino, "resposta_inesperada", 1)


def test_fonte_muda(
    fonte_falsa: FonteFalsa, destino: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(download, "TIMEOUT_SOCKET", 0.1)
    fonte_falsa.roteiro = [lambda _h: time.sleep(0.4)] * 3
    _recusa(fonte_falsa, destino, "tempo_esgotado", 3)


def test_prazo_total(
    fonte_falsa: FonteFalsa, destino: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(download, "TIMEOUT_TOTAL", -1.0)
    _recusa(fonte_falsa, destino, "tempo_esgotado", 6)


def test_ninguem_escuta(fonte_falsa: FonteFalsa, destino: Path) -> None:
    with pytest.raises(FalhaNoDownload) as falha, socket.socket() as s:
        s.bind(("127.0.0.1", 0))  # reservada, mas sem listen: conexão recusada
        baixar(f"http://127.0.0.1:{s.getsockname()[1]}/x", destino, None)
    assert falha.value.motivo in ("fonte_indisponivel", "tempo_esgotado")
