"""N-05: mudanças entre um lote e o publicado antes dele, uma linha por campo."""

from typing import TYPE_CHECKING

import psycopg

if TYPE_CHECKING:  # conftest não é importável em --import-mode=importlib
    from conftest import Publicar


def _mudancas(leitor: psycopg.Connection, lote: int) -> set[tuple]:
    return set(
        leitor.execute(
            "SELECT codigo, tipo, campo, antes, depois FROM nucleo.mudancas_do_lote(%s)",
            (lote,),
        ).fetchall()
    )


def test_primeiro_lote_nao_tem_mudancas(publicar: "Publicar", leitor: psycopg.Connection) -> None:
    publicar(1, [{"codigo": "A"}])
    assert _mudancas(leitor, 1) == set()


def test_cada_tipo_de_mudanca(publicar: "Publicar", leitor: psycopg.Connection) -> None:
    publicar(
        1,
        [
            {"codigo": "igual", "empenhado_centavos": 100},
            {"codigo": "pagou", "empenhado_centavos": 100},
            {"codigo": "sumiu", "empenhado_centavos": 5},
            {"codigo": "mudou-local", "municipio_codigo_ibge": "2507507"},
        ],
    )
    publicar(
        2,
        [
            {"codigo": "igual", "empenhado_centavos": 100},
            {"codigo": "pagou", "empenhado_centavos": 100, "pago_centavos": 100},
            {"codigo": "nova", "empenhado_centavos": 7},
            {
                "codigo": "mudou-local",
                "municipio_codigo_ibge": "2504009",
                "localidade": "CAMPINA GRANDE - PB",
            },
        ],
    )
    assert _mudancas(leitor, 2) == {
        ("pagou", "estado", "estado", "empenhada", "paga"),
        ("pagou", "valor", "pago", "0", "100"),
        ("sumiu", "removida", "emenda", "empenhada", None),
        ("nova", "nova", "emenda", None, "empenhada"),
        (
            "mudou-local",
            "local",
            "local",
            "2507507 JOÃO PESSOA - PB",
            "2504009 CAMPINA GRANDE - PB",
        ),
    }
    municipios = leitor.execute(
        "SELECT municipio_antes, municipio_depois FROM nucleo.mudancas_do_lote(2)"
        " WHERE codigo = 'mudou-local'"
    ).fetchone()
    assert municipios == ("2507507", "2504009")


def test_compara_com_o_lote_imediatamente_anterior(
    publicar: "Publicar", leitor: psycopg.Connection
) -> None:
    publicar(1, [{"codigo": "A", "empenhado_centavos": 1}])
    publicar(2, [{"codigo": "A", "empenhado_centavos": 2}])
    publicar(3, [{"codigo": "A", "empenhado_centavos": 3}])
    assert _mudancas(leitor, 3) == {("A", "valor", "empenhado", "2", "3")}
    assert leitor.execute(
        "SELECT lote_id, lote_anterior_id, emendas FROM nucleo.lote_publicado ORDER BY lote_id"
    ).fetchall() == [(1, None, 1), (2, 1, 1), (3, 2, 1)]


def test_todos_os_valores(publicar: "Publicar", leitor: psycopg.Connection) -> None:
    campos = ["empenhado", "liquidado", "pago", "rap_inscrito", "rap_cancelado", "rap_pago"]
    publicar(1, [{"codigo": "A"}])
    publicar(2, [{"codigo": "A", **{f"{c}_centavos": 1 for c in campos}}])
    valores = {m[2] for m in _mudancas(leitor, 2) if m[1] == "valor"}
    assert valores == set(campos)


def test_lote_inexistente(leitor: psycopg.Connection) -> None:
    assert _mudancas(leitor, 99) == set()


def test_emenda_vigente_tem_estado(publicar: "Publicar", leitor: psycopg.Connection) -> None:
    publicar(1, [{"codigo": "A", "empenhado_centavos": 10}])
    publicar(2, [{"codigo": "A", "empenhado_centavos": 10, "pago_centavos": 4}])
    assert leitor.execute(
        "SELECT lote_id, codigo, estado FROM nucleo.emenda_vigente"
    ).fetchall() == [(2, "A", "paga_em_parte")]
    assert leitor.execute("SELECT count(*) FROM nucleo.emenda_por_lote").fetchone() == (2,)
