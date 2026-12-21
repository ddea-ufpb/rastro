"""Pagamentos por favorecido (plano 02-02): leitura, política de dados e gravação."""

from __future__ import annotations

import io
from collections.abc import Callable
from datetime import date
from pathlib import Path
from typing import TYPE_CHECKING

import psycopg
import pytest
from psycopg.conninfo import make_conninfo

from rastro_ingestao import fonte_cgu
from rastro_ingestao.fonte_cgu import FormatoInesperado, categoria, ler_emendas, ler_favorecidos
from rastro_ingestao.importacao import Resultado, importar

if TYPE_CHECKING:
    from conftest import Conectar

MontarZip = Callable[..., bytes]
EMENDA = "202512340001"
PF = {
    "Tipo Favorecido": "Pessoa Fisica",
    "Código do Favorecido": "***.132.844-**",
    "Favorecido": "FULANA DE TAL",
    "Natureza Jurídica": "Sem informação",
}
EI = {"Natureza Jurídica": "Empresário (Individual)", "Favorecido": "JOSE DA SILVA 12345678900"}
CAIXA = {
    "Código do Favorecido": "00360305000104",
    "Favorecido": "CAIXA ECONOMICA FEDERAL",
    "Natureza Jurídica": "Empresa Pública",
}
UG = {
    "Tipo Favorecido": "Unidade Gestora",
    "Código do Favorecido": "257001",
    "Favorecido": "FUNDO NACIONAL DE SAUDE",
    "Natureza Jurídica": "Sem informação",
}


def _ler(conteudo: bytes, codigos: set[str] = frozenset({EMENDA})) -> fonte_cgu.LeituraFavorecidos:
    return ler_favorecidos(io.BytesIO(conteudo), set(codigos))


def test_guarda_pessoa_juridica_e_unidade_gestora(montar_zip: MontarZip) -> None:
    z = montar_zip([{}], pagamentos=[{}, UG, {"Valor Recebido": "-20,00"}, CAIXA])
    leitura = _ler(z)
    assert [(f.favorecido_codigo, f.categoria, f.valor_centavos) for f in leitura.favorecidos] == [
        ("08778326000156", "prefeitura_ou_fundo_municipal", 50000),
        ("257001", "orgao_federal", 50000),
        ("08778326000156", "prefeitura_ou_fundo_municipal", -2000),  # estorno fica
        ("00360305000104", "intermediario_financeiro", 50000),
    ]
    primeiro = leitura.favorecidos[0]
    assert (primeiro.ano_mes, primeiro.uf, primeiro.municipio_nome, primeiro.linha) == (
        date(2026, 5, 1),
        "PB",
        "JOÃO PESSOA",
        2,
    )


def test_pessoa_fisica_e_empresario_individual_saem_sem_nome(montar_zip: MontarZip) -> None:
    leitura = _ler(montar_zip([{}], pagamentos=[PF, EI, {}]))
    assert len(leitura.favorecidos) == 1
    assert [(d.motivo, d.codigo, d.valor_centavos) for d in leitura.descartados] == [
        ("pessoa_fisica", EMENDA, 50000),
        ("empresario_individual", EMENDA, 50000),
    ]
    assert not hasattr(leitura.descartados[0], "favorecido_nome")
    assert leitura.descartes_de_qualidade == 0


@pytest.mark.parametrize(
    ("pagamento", "motivo"),
    [
        ({"Tipo Favorecido": "Inválido", "Código do Favorecido": "-1"}, "sem_identificacao"),
        ({"Código do Favorecido": "123"}, "sem_identificacao"),
        ({"Valor Recebido": "12.5"}, "valor_fora_do_formato"),
        ({"Ano/Mês": "202613"}, "mes_invalido"),
    ],
)
def test_descartes_de_qualidade(montar_zip: MontarZip, pagamento: dict, motivo: str) -> None:
    leitura = _ler(montar_zip([{}], pagamentos=[pagamento]))
    assert [d.motivo for d in leitura.descartados] == [motivo]
    assert leitura.descartes_de_qualidade == 1


def test_so_le_pagamentos_do_recorte(montar_zip: MontarZip) -> None:
    z = montar_zip([{}], pagamentos=[{"Código da Emenda": "202599990001"}, {}])
    leitura = _ler(z)
    assert (leitura.linhas_lidas, leitura.linhas_recorte) == (2, 1)


def test_sem_arquivo_de_favorecidos(montar_zip: MontarZip) -> None:
    with pytest.raises(FormatoInesperado, match="0 arquivos EmendasParlamentares_PorFavorecido"):
        _ler(montar_zip([{}], pagamentos=None))


@pytest.mark.parametrize(
    ("natureza", "nome", "tipo", "esperado"),
    [
        ("Município", "MUNICIPIO DE X", "Pessoa Jurídica", "prefeitura_ou_fundo_municipal"),
        ("Estado ou Distrito Federal", "ESTADO DA PARAIBA", "Pessoa Jurídica", "governo_estadual"),
        ("Autarquia Estadual ou do Distrito Federal", "X", "Pessoa Jurídica", "governo_estadual"),
        ("Autarquia Federal", "UFPB", "Pessoa Jurídica", "orgao_federal"),
        (
            "Sociedade de Economia Mista",
            "BANCO DO BRASIL SA",
            "Pessoa Jurídica",
            "intermediario_financeiro",
        ),
        ("Associação Privada", "ASSOCIACAO X", "Pessoa Jurídica", "entidade_sem_fins_lucrativos"),
        ("Sociedade Empresária Limitada", "X LTDA", "Pessoa Jurídica", "empresa"),
        ("Cooperativa", "COOP", "Pessoa Jurídica", "empresa"),
        ("Organização Internacional", "ONU", "Pessoa Jurídica", "outro"),
    ],
)
def test_categoria(natureza: str, nome: str, tipo: str, esperado: str) -> None:
    assert categoria(natureza, nome, tipo) == esperado


def test_sem_codigo_repetido_descarta_as_duas_linhas(montar_zip: MontarZip) -> None:
    sem_codigo = {"Código da Emenda": "Sem informação"}
    outra = {**sem_codigo, "Código Ação": "9999"}
    leitura = ler_emendas(io.BytesIO(montar_zip([{}, sem_codigo, sem_codigo, outra])))
    assert [e.codigo_oficial for e in leitura.emendas] == [True, False]
    assert [(d.linha, d.motivo) for d in leitura.descartadas] == [
        (3, "sem_codigo_repetida"),
        (4, "sem_codigo_repetida"),
    ]


# --- Importação no banco ---


@pytest.fixture
def importa(bd: str, dsn: str, montar_zip: MontarZip, tmp_path: Path) -> Callable[..., Resultado]:
    def _importa(linhas: list[dict], pagamentos: list[dict]) -> Resultado:
        arquivo = tmp_path / "emendas.zip"
        arquivo.write_bytes(montar_zip(linhas, pagamentos=pagamentos))
        carga = make_conninfo(dsn, options="-c role=rastro_carga")
        return importar(carga, arquivo, date(2026, 12, 14), hoje=date(2026, 12, 15))

    return _importa


def test_grava_e_publica_pela_view(importa: Callable[..., Resultado], conectar: Conectar) -> None:
    r = importa([{}, {"codigo": 2}], [{}, PF, PF, EI, {"Código da Emenda": "202512340002"}])
    assert r.saida == 0, r.relatorio
    assert r.relatorio["favorecidos"] == {
        "linhas_recorte": 5,
        "gravados": 2,
        "descartes": {"empresario_individual": 1, "pessoa_fisica": 2},
    }
    with conectar() as c:
        c.execute("SET ROLE rastro_leitura")
        pagos = c.execute(
            "SELECT codigo, favorecido_nome, valor_centavos, arquivo FROM"
            " ingestao.favorecido_por_lote ORDER BY linha"
        ).fetchall()
        assert pagos == [
            (EMENDA, "FUNDO MUNICIPAL DE SAUDE DE TESTE", 50000, fonte_cgu.CSV_FAVORECIDOS),
            ("202512340002", "FUNDO MUNICIPAL DE SAUDE DE TESTE", 50000, fonte_cgu.CSV_FAVORECIDOS),
        ]
        sem_nome = c.execute(
            "SELECT motivo, pagamentos, valor_centavos FROM"
            " ingestao.favorecido_nao_identificado_por_lote ORDER BY motivo"
        ).fetchall()
        assert sem_nome == [("empresario_individual", 1, 50000), ("pessoa_fisica", 2, 100000)]
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            c.execute("SELECT * FROM ingestao.favorecido_descartado")


def test_pessoa_fisica_nao_conta_no_limite(importa: Callable[..., Resultado]) -> None:
    assert importa([{}], [{}, *[PF] * 50]).saida == 0


def test_descartes_de_favorecido_acima_do_limite(
    importa: Callable[..., Resultado], conectar: Conectar
) -> None:
    ruim = {"Código do Favorecido": "123"}
    r = importa([{}], [*[{}] * 19, ruim, ruim])
    assert (r.saida, r.relatorio["motivo"]) == (1, "descartes_acima_do_limite")
    assert "favorecidos: 2 de 21" in r.relatorio["mensagem"]
    with conectar() as c:
        assert c.execute("SELECT count(*) FROM ingestao.favorecido").fetchone() == (0,)
    # 1 de 20 (5%) ainda passa
    assert importa([{}], [*[{}] * 19, ruim]).saida == 0


def test_favorecido_de_lote_publicado_nao_muda(
    importa: Callable[..., Resultado], conectar: Conectar
) -> None:
    assert importa([{}], [{}]).saida == 0
    with conectar() as c, pytest.raises(psycopg.errors.RaiseException, match="não pode"):
        c.execute("SET ROLE rastro_carga")
        c.execute("UPDATE ingestao.favorecido SET valor_centavos = 0")


def test_favorecido_recusa_cpf(importa: Callable[..., Resultado], conectar: Conectar) -> None:
    assert importa([{}], []).saida == 0  # cria a fonte
    with conectar() as c:
        lote = c.execute(
            "INSERT INTO ingestao.lote (fonte_id, status) VALUES"
            " ((SELECT id FROM ingestao.fonte LIMIT 1), 'em_andamento') RETURNING id"
        ).fetchone()[0]
        with pytest.raises(psycopg.errors.CheckViolation, match="favorecido_sem_pessoa_fisica"):
            c.execute(
                "INSERT INTO ingestao.favorecido VALUES (%s, 2, 'a.csv', %s, '2026-05-01',"
                " '12345678900', 'FULANO', 'x', 'empresa', 'PB', NULL, 1)",
                (lote, EMENDA),
            )
