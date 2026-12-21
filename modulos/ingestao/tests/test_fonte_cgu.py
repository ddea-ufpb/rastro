"""Leitor da fonte: formato, recorte, normalização e descartes. Só dados fictícios."""

from __future__ import annotations

import io
import zipfile
from collections.abc import Callable
from datetime import date

import pytest

from rastro_ingestao import fonte_cgu
from rastro_ingestao.fonte_cgu import Descartada, FormatoInesperado, data_interna, ler_emendas

MontarZip = Callable[..., bytes]


def _ler(conteudo: bytes) -> fonte_cgu.Leitura:
    return ler_emendas(io.BytesIO(conteudo))


def test_linha_municipal_completa(montar_zip: MontarZip) -> None:
    leitura = _ler(montar_zip([{}]))
    assert leitura.linhas_lidas == leitura.linhas_recorte == 1
    assert leitura.descartadas == []
    e = leitura.emendas[0]
    assert (e.linha, e.codigo, e.codigo_oficial, e.ano) == (2, "202512340001", True, 2025)
    assert (e.abrangencia, e.municipio_codigo_ibge) == ("municipal", "2507507")
    assert (e.tipo_emenda, e.autor_tipo) == ("individual_finalidade_definida", "individual")
    assert (e.autor_codigo, e.autor_nome) == ("1234", "PARLAMENTAR FICTÍCIO")
    assert (
        e.empenhado_centavos,
        e.liquidado_centavos,
        e.pago_centavos,
        e.rap_inscrito_centavos,
        e.rap_cancelado_centavos,
        e.rap_pago_centavos,
    ) == (100001, 80002, 70003, 30004, 5, 20006)


def test_centavos_exatos_onde_float_erraria(montar_zip: MontarZip) -> None:
    leitura = _ler(montar_zip([{"Valor Empenhado": "90071992547409,93"}]))
    assert leitura.emendas[0].empenhado_centavos == 9007199254740993


@pytest.mark.parametrize(
    ("localidade", "abrangencia"), [("PARAÍBA (UF)", "estadual"), ("MÚLTIPLO", "multiplo")]
)
def test_sem_municipio_unico(montar_zip: MontarZip, localidade: str, abrangencia: str) -> None:
    linha = {
        "Localidade de aplicação do recurso": localidade,
        "Código Município IBGE": "Sem informação",
    }
    e = _ler(montar_zip([linha])).emendas[0]
    assert (e.abrangencia, e.municipio_codigo_ibge) == (abrangencia, None)


def test_recorte_usa_o_codigo_da_uf(montar_zip: MontarZip) -> None:
    de_fora = {
        "Código UF IBGE": "3300000",
        "Localidade de aplicação do recurso": "PARAÍBA DO SUL - RJ",
        "Valor Pago": "ilegível",
    }
    leitura = _ler(montar_zip([de_fora, {}]))
    assert (leitura.linhas_lidas, leitura.linhas_recorte) == (2, 1)
    assert leitura.emendas[0].linha == 3


def test_numero_da_linha_com_campo_de_varias_linhas(montar_zip: MontarZip) -> None:
    leitura = _ler(montar_zip([{"Nome Ação": "Ação\r\nem duas linhas"}, {"codigo": 2}]))
    assert [e.linha for e in leitura.emendas] == [2, 4]


def test_chave_sem_codigo_e_fixa(montar_zip: MontarZip) -> None:
    sem_codigo = {"Código da Emenda": "Sem informação"}
    e = _ler(montar_zip([sem_codigo])).emendas[0]
    assert e.codigo_oficial is False
    # Valor congelado: se mudar, a comparação entre lotes quebra (ver chave_sem_codigo).
    assert e.codigo == "SI-2025-0646d79c"
    # Valor e autor não entram na chave: mudam entre lotes sem mudar a emenda.
    mudou = {**sem_codigo, "Valor Pago": "999,99", "Nome do Autor da Emenda": "OUTRO"}
    assert _ler(montar_zip([mudou])).emendas[0].codigo == e.codigo


@pytest.mark.parametrize(
    ("tipo", "codigo", "esperado"),
    [
        ("Emenda de Bancada", "7116", ("bancada", "bancada", "7116")),
        ("Emenda de Comissão", "-99", ("comissao", "relator", "-99")),
        ("Emenda de Relator", "S/I", ("relator", "nao_informado", None)),
        (
            "Emenda Individual - Transferências Especiais",
            "1234",
            ("individual_transferencia_especial", "individual", "1234"),
        ),
    ],
)
def test_autor(
    montar_zip: MontarZip, tipo: str, codigo: str, esperado: tuple[str, str, str | None]
) -> None:
    linha = {"Tipo de Emenda": tipo, "Código do Autor da Emenda": codigo}
    e = _ler(montar_zip([linha])).emendas[0]
    assert (e.tipo_emenda, e.autor_tipo, e.autor_codigo) == esperado
    assert (e.autor_nome is None) == (e.autor_codigo is None)


def test_coluna_nova_ou_fora_de_ordem_nao_muda_nada(montar_zip: MontarZip) -> None:
    # O arquivo de 10/2026 não tinha a coluna do apoiador; o de 11/2026 tem, no meio.
    padrao = _ler(montar_zip([{}]))
    colunas = list(fonte_cgu.COLUNAS_EXIGIDAS)
    assert _ler(montar_zip([{}], colunas=colunas)) == padrao
    com_nova = [*colunas[:5], "Possui Apoiador/Solicitante? ", *colunas[5:]]
    assert _ler(montar_zip([{}], colunas=com_nova)) == padrao
    assert _ler(montar_zip([{}], colunas=colunas[::-1])) == padrao


NEGATIVO = {"Valor Pago": "-1,00"}


@pytest.mark.parametrize(
    ("linha", "esperado"),
    [
        (NEGATIVO, ("valor_negativo", "202512340001", "2507507", 100001)),
        ({"Valor Empenhado": "-1,00"}, ("valor_negativo", "202512340001", "2507507", -100)),
        ({"Valor Empenhado": "1.000,00"}, ("valor_fora_do_formato",) + ("202512340001",)),
        ({"Valor Pago": "1,5"}, ("valor_fora_do_formato",)),
        ({"Valor Pago": "Sem informação"}, ("valor_fora_do_formato",)),
        ({"Código da Emenda": "ABC"}, ("codigo_invalido", None)),
        ({"Ano da Emenda": "2013"}, ("ano_invalido", "202512340001")),
        ({"Ano da Emenda": "x" * 50, "Código da Emenda": "Sem informação"}, ("ano_invalido", None)),
        ({"Tipo de Emenda": "Emenda Nova"}, ("tipo_desconhecido",)),
        ({"Código Município IBGE": "3550308"}, ("localidade_desconhecida", "202512340001", None)),
        (
            {
                "Código Município IBGE": "Sem informação",
                "Localidade de aplicação do recurso": "Nacional",
            },
            ("localidade_desconhecida",),
        ),
        # Dois problemas na mesma linha: um motivo só, pela precedência.
        ({**NEGATIVO, "Código da Emenda": "ABC"}, ("valor_negativo", None)),
        ({**NEGATIVO, "Valor Empenhado": "?"}, ("valor_negativo", "202512340001", "2507507", None)),
    ],
)
def test_descarte(montar_zip: MontarZip, linha: dict[str, str], esperado: tuple) -> None:
    leitura = _ler(montar_zip([linha, {"codigo": 2}]))
    assert len(leitura.emendas) == 1
    assert leitura.linhas_recorte == 2
    d = leitura.descartadas[0]
    assert isinstance(d, Descartada)
    assert d.linha == 2
    obtido = (d.motivo, d.codigo, d.municipio_codigo_ibge, d.empenhado_centavos)
    assert obtido[: len(esperado)] == esperado


# --- Formato inesperado: o arquivo inteiro é recusado ---


def _zip_com(*membros: tuple[str, bytes]) -> bytes:
    saida = io.BytesIO()
    with zipfile.ZipFile(saida, "w", zipfile.ZIP_DEFLATED) as z:
        for nome, conteudo in membros:
            z.writestr(nome, conteudo)
    return saida.getvalue()


def _recusa(conteudo: bytes, trecho: str) -> None:
    with pytest.raises(FormatoInesperado, match=trecho):
        _ler(conteudo)


def test_nao_e_zip() -> None:
    _recusa(b"<html>erro</html>", "BadZipFile")


def test_zip_truncado(montar_zip: MontarZip) -> None:
    _recusa(montar_zip([{}])[:-40], "BadZipFile")


def test_conteudo_corrompido(montar_zip: MontarZip) -> None:
    dados = bytearray(montar_zip([{"codigo": i} for i in range(200)]))
    inicio = 30 + len(fonte_cgu.CSV_EMENDAS)
    dados[inicio + 100 : inicio + 140] = b"\x00" * 40
    _recusa(bytes(dados), "error|BadZipFile|UnicodeDecodeError")


def test_sem_o_csv() -> None:
    _recusa(_zip_com(("outro.csv", b"a")), "0 arquivos")


@pytest.mark.filterwarnings("ignore:Duplicate name")
def test_csv_duas_vezes() -> None:
    nome = fonte_cgu.CSV_EMENDAS
    _recusa(_zip_com((nome, b"a"), (nome, b"b")), "2 arquivos")


def test_csv_cifrado(montar_zip: MontarZip) -> None:
    dados = bytearray(montar_zip([{}]))
    central = dados.index(b"PK\x01\x02")
    dados[6] |= 1
    dados[central + 8] |= 1
    _recusa(bytes(dados), "cifrado")


def test_csv_grande_demais(montar_zip: MontarZip, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(fonte_cgu, "TAMANHO_MAXIMO", 100)
    _recusa(montar_zip([{}]), "bytes")


def test_csv_vazio() -> None:
    _recusa(_zip_com((fonte_cgu.CSV_EMENDAS, b"")), "0 vezes")


def test_byte_invalido_em_cp1252(montar_zip: MontarZip) -> None:
    _recusa(montar_zip([{}], troca=(b"LOCAL", b"LOC\x81L")), "UnicodeDecodeError")


def test_aspas_malformadas(montar_zip: MontarZip) -> None:
    _recusa(montar_zip([{}], troca=(b'"LOCAL', b'"LO"CAL')), "Error")


@pytest.mark.parametrize("coluna", fonte_cgu.COLUNAS_EXIGIDAS)
def test_coluna_exigida_ausente(montar_zip: MontarZip, coluna: str) -> None:
    colunas = [c for c in fonte_cgu.COLUNAS_EXIGIDAS if c != coluna]
    _recusa(montar_zip([{}], colunas=colunas), "0 vezes")


def test_coluna_duplicada(montar_zip: MontarZip) -> None:
    colunas = [*fonte_cgu.COLUNAS_EXIGIDAS, "Valor Pago"]
    _recusa(montar_zip([{}], colunas=colunas), "2 vezes")


def test_linha_com_campo_a_mais(montar_zip: MontarZip) -> None:
    _recusa(montar_zip([{}], troca=(b'"LOCAL', b'"x";"LOCAL')), "linha 2 tem")


def test_codigo_repetido_cita_as_duas_linhas(montar_zip: MontarZip) -> None:
    _recusa(montar_zip([{}, {"codigo": 2}, {}]), "202512340001 repetida nas linhas 2 e 4")


def test_codigo_repetido_conta_linha_descartada(montar_zip: MontarZip) -> None:
    _recusa(montar_zip([{}, NEGATIVO]), "repetida")


def test_recorte_vazio(montar_zip: MontarZip) -> None:
    _recusa(montar_zip([{"Código UF IBGE": "3500000"}]), "nenhuma linha")


def test_data_interna(montar_zip: MontarZip) -> None:
    assert data_interna(io.BytesIO(montar_zip([{}], dia_zip=date(2026, 12, 14)))) == date(
        2026, 12, 14
    )
    assert data_interna(io.BytesIO(b"nada")) is None
    assert data_interna(io.BytesIO(_zip_com(("outro.csv", b"a")))) is None
