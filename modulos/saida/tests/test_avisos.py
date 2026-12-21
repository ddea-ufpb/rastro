"""S-01, S-03, S-04: assinatura anônima, filtro por município e entrega única."""

import threading
from collections.abc import Callable
from typing import TYPE_CHECKING

import psycopg
import pytest

from rastro_saida.avisos import MunicipioInexistente, SemDados, assinar, avisos, cancelar

if TYPE_CHECKING:  # conftest não é importável em --import-mode=importlib
    from conftest import Publicar

JP, CG = "2507507", "2504009"
API = Callable[[], psycopg.Connection]


def _resumo(painel: dict) -> list[tuple]:
    return [(a["lote_id"], a["codigo"], a["tipo"], a["novo"]) for a in painel["avisos"]]


def test_municipio_inexistente(api: API, publicar: "Publicar") -> None:
    publicar(1)
    with pytest.raises(MunicipioInexistente):
        assinar(api(), "2599999", None)


def test_sem_lote_nao_assina(api: API) -> None:
    with pytest.raises(SemDados):
        assinar(api(), JP, None)


def test_chave_anonima_e_so_o_hash_fica(
    api: API, banco: psycopg.Connection, publicar: "Publicar"
) -> None:
    publicar(1)
    a = assinar(api(), JP, None)
    assert len(a.chave) >= 22  # 16 bytes em base64 url
    guardado = banco.execute("SELECT chave_sha256 FROM saida.assinatura").fetchone()[0]
    assert a.chave.encode() not in bytes(guardado)
    assert assinar(api(), JP, None).chave != a.chave


def test_avisa_so_o_municipio_e_depois_da_assinatura(api: API, publicar: "Publicar") -> None:
    publicar(1, ("antes", JP, JP, "estado", "estado", "empenhada", "paga"))
    a = assinar(api(), JP, None)
    publicar(
        2,
        ("A", JP, JP, "estado", "estado", "empenhada", "paga"),
        ("B", CG, CG, "estado", "estado", "empenhada", "paga"),
        ("C", None, JP, "nova", "emenda", None, "empenhada"),
        ("D", JP, CG, "local", "local", "x", "y"),
        ("E", JP, JP, "valor", "pago", "0", "100"),
    )
    painel = avisos(api(), a.chave)
    assert sorted(_resumo(painel)) == [
        (2, "A", "estado", True),
        (2, "C", "nova", True),
        (2, "D", "local", True),
    ]
    # Segunda leitura: os mesmos avisos, já sem a marca de novo.
    assert sorted(_resumo(avisos(api(), a.chave))) == [
        (2, "A", "estado", False),
        (2, "C", "nova", False),
        (2, "D", "local", False),
    ]


def test_limiar_de_valor(api: API, publicar: "Publicar") -> None:
    publicar(1)
    a = assinar(api(), JP, 10_000)
    publicar(
        2,
        ("pouco", JP, JP, "valor", "pago", "0", "9999"),
        ("bastante", JP, JP, "valor", "pago", "100000", "90000"),
    )
    assert _resumo(avisos(api(), a.chave)) == [(2, "bastante", "valor", True)]


def test_nao_perde_lote_substituido(api: API, publicar: "Publicar") -> None:
    """S-04: dois lotes publicados entre duas leituras: os dois geram aviso."""
    publicar(1)
    a = assinar(api(), JP, None)
    publicar(2, ("A", JP, JP, "estado", "estado", "empenhada", "liquidada"))
    publicar(3, ("A", JP, JP, "estado", "estado", "liquidada", "paga"))
    assert [x[:2] for x in _resumo(avisos(api(), a.chave))] == [(3, "A"), (2, "A")]


def test_leituras_simultaneas_geram_um_aviso_so(api: API, publicar: "Publicar") -> None:
    publicar(1)
    a = assinar(api(), JP, None)
    publicar(2, *[(f"E{i}", JP, JP, "estado", "estado", "empenhada", "paga") for i in range(200)])
    paineis: list[dict] = []
    barreira = threading.Barrier(8)

    def _ler() -> None:
        c = api()
        barreira.wait()
        paineis.append(avisos(c, a.chave))

    threads = [threading.Thread(target=_ler) for _ in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    novos = sum(x["novo"] for p in paineis for x in p["avisos"])
    assert novos == 200
    assert all(len(p["avisos"]) == 200 for p in paineis)


def test_chave_errada_ou_cancelada(api: API, publicar: "Publicar") -> None:
    publicar(1)
    a = assinar(api(), JP, None)
    assert avisos(api(), "chave-que-nao-existe") is None
    assert cancelar(api(), a.chave)
    assert not cancelar(api(), a.chave)
    assert avisos(api(), a.chave) is None


@pytest.mark.parametrize(
    ("municipio", "limiar", "regra"),
    [(JP, 0, "assinatura_limiar_positivo")],
)
def test_assinatura_recusada(
    api: API, publicar: "Publicar", municipio: str, limiar: int | None, regra: str
) -> None:
    publicar(1)
    with pytest.raises(psycopg.errors.CheckViolation) as erro:
        assinar(api(), municipio, limiar)
    assert erro.value.diag.constraint_name == regra


@pytest.mark.parametrize(
    "sql",
    [
        "DELETE FROM saida.aviso",
        "DELETE FROM saida.assinatura",
        "UPDATE saida.assinatura SET municipio_codigo_ibge = '2504009'",
        "UPDATE saida.aviso SET depois = 'x'",
    ],
)
def test_api_nao_apaga_nem_reescreve(api: API, sql: str) -> None:
    with pytest.raises(psycopg.errors.InsufficientPrivilege):
        api().execute(sql)
