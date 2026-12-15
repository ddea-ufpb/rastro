"""Importação ponta a ponta, sempre com os privilégios de rastro_carga."""

from __future__ import annotations

import csv
import io
import json
import os
import zipfile
from collections.abc import Callable
from datetime import date
from pathlib import Path
from typing import TYPE_CHECKING

import psycopg
import pytest
from psycopg.conninfo import make_conninfo

from rastro_ingestao import fonte_cgu, importacao
from rastro_ingestao.__main__ import main
from rastro_ingestao.importacao import Resultado, importar

if TYPE_CHECKING:  # conftest não é importável em --import-mode=importlib
    from conftest import Conectar

DIA = date(2026, 12, 14)
HOJE = date(2026, 12, 15)
NEGATIVO = {"Valor Pago": "-1,00"}

Importar = Callable[..., Resultado]


def _linhas(n: int, inicio: int = 1) -> list[dict]:
    return [{"codigo": i} for i in range(inicio, inicio + n)]


@pytest.fixture
def dsn_carga(bd: str, dsn: str) -> str:
    return make_conninfo(dsn, options="-c role=rastro_carga")


@pytest.fixture
def importa(dsn_carga: str, montar_zip: Callable[..., bytes], tmp_path: Path) -> Importar:
    """Monta o ZIP (ou usa os bytes dados) e importa."""

    def _importa(conteudo: list[dict] | bytes, dia: date = DIA, **zip_extra) -> Resultado:
        if isinstance(conteudo, list):
            conteudo = montar_zip(conteudo, **zip_extra)
        arquivo = tmp_path / "emendas.zip"
        arquivo.write_bytes(conteudo)
        return importar(dsn_carga, arquivo, dia, hoje=HOJE)

    return _importa


@pytest.fixture
def banco(conectar: Conectar) -> psycopg.Connection:
    return conectar()


def _vigente(banco: psycopg.Connection) -> int | None:
    linha = banco.execute("SELECT lote_id FROM ingestao.lote_vigente").fetchone()
    return linha[0] if linha else None


def _lotes(banco: psycopg.Connection) -> list[tuple]:
    return banco.execute("SELECT status, motivo_falha FROM ingestao.lote ORDER BY id").fetchall()


def _confere_recusa(
    banco: psycopg.Connection, r: Resultado, motivo: str, vigente: int | None
) -> None:
    assert (r.saida, r.relatorio["resultado"], r.relatorio["motivo"]) == (1, "falhou", motivo)
    lote = r.relatorio["lote_id"]
    assert _lotes(banco)[-1] == ("falhou", motivo)
    assert _vigente(banco) == vigente
    for tabela in ("emenda", "emenda_descartada"):
        restos = banco.execute(
            f"SELECT count(*) FROM ingestao.{tabela} WHERE lote_id = %s", (lote,)
        )
        assert restos.fetchone() == (0,)


# --- AC-1 e AC-3 ---


def test_publica_o_lote(importa: Importar, banco: psycopg.Connection, conectar: Conectar) -> None:
    de_fora = {"codigo": 99, "Código UF IBGE": "3300000"}
    sem_codigo = {"Código da Emenda": "Sem informação"}
    r = importa([de_fora, *_linhas(40), sem_codigo, {"codigo": 41, **NEGATIVO}])

    assert r.saida == 0
    rel = r.relatorio
    assert rel["resultado"] == "nova_versao"
    assert (rel["linhas_lidas"], rel["linhas_recorte"], rel["emendas"]) == (43, 42, 41)
    assert rel["emendas_por_abrangencia"] == {"municipal": 41}
    assert rel["emendas_sem_codigo"] == 1
    assert rel["descartes"] == {"valor_negativo": 1}
    assert rel["somas"]["empenhado_centavos"] == 41 * 100001
    assert rel["somas_vigente_anterior"] is None

    assert _vigente(banco) == rel["lote_id"]
    lote = banco.execute(
        "SELECT status, arquivo_nome, sha256, data_referencia, linhas_lidas, linhas_recorte,"
        " linhas_descartadas FROM ingestao.lote"
    ).fetchall()
    assert lote == [("publicado", "emendas.zip", rel["sha256"], DIA, 43, 42, 1)]

    leitor = conectar("rastro_leitura")
    assert leitor.execute("SELECT count(*) FROM ingestao.emenda_vigente").fetchone() == (41,)
    primeira = leitor.execute(
        "SELECT linha, arquivo, pago_centavos, rap_pago_centavos, autor_nome, abrangencia,"
        " extraido_em IS NOT NULL, fonte_id IS NOT NULL"
        " FROM ingestao.emenda_vigente WHERE codigo = '202512340001'"
    ).fetchone()
    assert primeira == (
        *(3, "EmendasParlamentares.csv", 70003, 20006),
        *("PARLAMENTAR FICTÍCIO", "municipal", True, True),
    )
    # A emenda descartada continua identificável: não "sumiu da fonte".
    assert leitor.execute(
        "SELECT linha, codigo, motivo FROM ingestao.emenda_descartada_por_lote"
    ).fetchall() == [(44, "202512340041", "valor_negativo")]


def test_segundo_lote_troca_o_vigente(importa: Importar, banco: psycopg.Connection) -> None:
    primeiro = importa(_linhas(10)).relatorio
    segundo = importa(_linhas(11)).relatorio
    assert _vigente(banco) == segundo["lote_id"] != primeiro["lote_id"]
    assert segundo["somas_vigente_anterior"] == primeiro["somas"]


# --- AC-4: recusa ---


@pytest.mark.parametrize(
    "conteudo",
    [
        pytest.param(b"nada", id="nao e zip"),
        pytest.param([*_linhas(10), {"codigo": 1}], id="codigo repetido"),
        pytest.param([{"Código UF IBGE": "3500000"}], id="recorte vazio"),
    ],
)
def test_formato_inesperado(
    importa: Importar, banco: psycopg.Connection, conteudo: bytes | list[dict]
) -> None:
    vigente = importa(_linhas(10)).relatorio["lote_id"]
    _confere_recusa(banco, importa(conteudo), "formato_inesperado", vigente)


def test_formato_inesperado_no_primeiro_lote(importa: Importar, banco: psycopg.Connection) -> None:
    _confere_recusa(banco, importa(b"nada"), "formato_inesperado", None)


def test_queda_de_volume(importa: Importar, banco: psycopg.Connection) -> None:
    vigente = importa(_linhas(200)).relatorio["lote_id"]
    _confere_recusa(banco, importa(_linhas(197)), "queda_de_volume", vigente)
    # Exatamente 1% a menos ainda passa.
    assert importa(_linhas(198)).saida == 0


def test_descartes_no_primeiro_lote(importa: Importar, banco: psycopg.Connection) -> None:
    ruins = [{**linha, **NEGATIVO} for linha in _linhas(6, inicio=101)]
    _confere_recusa(banco, importa([*_linhas(94), *ruins]), "descartes_acima_do_limite", None)
    assert importa([*_linhas(95), *ruins[:5]]).saida == 0


def test_descartes_depois_do_primeiro_lote(importa: Importar, banco: psycopg.Connection) -> None:
    ruins = [{**linha, **NEGATIVO} for linha in _linhas(5, inicio=101)]
    vigente = importa([*_linhas(99), *ruins[:1]]).relatorio["lote_id"]  # base: 1%
    _confere_recusa(
        banco, importa([*_linhas(96), *ruins[:4]]), "descartes_acima_do_limite", vigente
    )
    assert importa([*_linhas(97), *ruins[:3]]).saida == 0  # 1% + 2 p.p.


def test_coluna_de_valor_zerada(importa: Importar, banco: psycopg.Connection) -> None:
    vigente = importa(_linhas(10)).relatorio["lote_id"]
    zerado = [{**linha, "Valor Pago": "0,00"} for linha in _linhas(10)]
    r = importa(zerado)
    _confere_recusa(banco, r, "formato_inesperado", vigente)
    assert "pago_centavos" in r.relatorio["mensagem"]


@pytest.mark.parametrize("etapa", ["_validar", "_publicar", "_tornar_vigente"])
def test_falha_antes_do_commit(
    importa: Importar, banco: psycopg.Connection, monkeypatch: pytest.MonkeyPatch, etapa: str
) -> None:
    """Falha depois do COPY, depois de validado e depois de publicado."""
    vigente = importa(_linhas(10)).relatorio["lote_id"]

    def _quebra(*_args: object) -> None:
        raise RuntimeError("falha injetada")

    with monkeypatch.context() as m:
        m.setattr(importacao, etapa, _quebra)
        _confere_recusa(banco, importa(_linhas(11)), "erro_interno", vigente)
    # A falha não impede a retentativa com o mesmo arquivo.
    assert importa(_linhas(11)).relatorio["resultado"] == "nova_versao"


def test_interrompido_pelo_operador(
    importa: Importar, banco: psycopg.Connection, monkeypatch: pytest.MonkeyPatch
) -> None:
    def _ctrl_c(*_args: object) -> None:
        raise KeyboardInterrupt

    monkeypatch.setattr(importacao, "_publicar", _ctrl_c)
    _confere_recusa(banco, importa(_linhas(10)), "interrompido", None)


def test_tempo_esgotado(
    importa: Importar,
    banco: psycopg.Connection,
    conectar: Conectar,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    vigente = importa(_linhas(10)).relatorio["lote_id"]
    monkeypatch.setattr(importacao, "LOCK_TIMEOUT", "200ms")
    trava = conectar(autocommit=False)
    trava.execute("SELECT * FROM ingestao.lote_vigente FOR UPDATE")
    r = importa(_linhas(11))
    trava.rollback()
    _confere_recusa(banco, r, "tempo_esgotado", vigente)


def test_conexao_cai_antes_do_commit(
    importa: Importar, banco: psycopg.Connection, monkeypatch: pytest.MonkeyPatch
) -> None:
    def _derruba(c: psycopg.Connection, _lote_id: int) -> None:
        banco.execute("SELECT pg_terminate_backend(%s)", (c.info.backend_pid,))
        c.execute("SELECT 1")

    monkeypatch.setattr(importacao, "_publicar", _derruba)
    _confere_recusa(banco, importa(_linhas(10)), "erro_interno", None)


def test_conexao_cai_depois_do_commit(
    importa: Importar, banco: psycopg.Connection, monkeypatch: pytest.MonkeyPatch
) -> None:
    """O commit valeu, mas a resposta se perdeu: é sucesso, e quem diz é o banco."""
    original = importacao._carregar

    def _perde_a_resposta(c: psycopg.Connection, *args: object) -> None:
        original(c, *args)
        c.close()
        raise psycopg.OperationalError("conexão perdida")

    monkeypatch.setattr(importacao, "_carregar", _perde_a_resposta)
    r = importa(_linhas(10))
    assert (r.saida, r.relatorio["resultado"]) == (0, "nova_versao")
    assert _vigente(banco) == r.relatorio["lote_id"]


def test_banco_fora_na_hora_de_marcar_falha(capsys: pytest.CaptureFixture[str]) -> None:
    class Fechada:
        closed = True

    dsn = "postgresql://u:segredo@/x?host=/nao/existe"
    assert importacao._marcar_falha(dsn, Fechada(), 7, "erro_interno") is None
    erro = capsys.readouterr().err
    assert "lote 7" in erro and "segredo" not in erro


# --- AC-5: idempotência, exclusão, recuperação e datas ---


def test_mesmo_zip_nao_cria_lote(importa: Importar, banco: psycopg.Connection) -> None:
    primeiro = importa(_linhas(10)).relatorio
    r = importa(_linhas(10))
    assert (r.saida, r.relatorio["resultado"]) == (0, "sem_mudanca")
    assert r.relatorio["lote_id"] == primeiro["lote_id"]
    assert len(_lotes(banco)) == 1


def test_outra_importacao_em_andamento(
    importa: Importar, banco: psycopg.Connection, conectar: Conectar
) -> None:
    outra = conectar()
    outra.execute("SELECT pg_advisory_lock(%s)", (importacao.CHAVE_LOCK_IMPORTACAO,))
    r = importa(_linhas(10))
    assert (r.saida, r.relatorio["resultado"]) == (3, "ocupado")
    assert _lotes(banco) == []
    assert banco.execute("SELECT count(*) FROM ingestao.fonte").fetchone() == (0,)


@pytest.mark.parametrize("status", ["em_andamento", "validado"])
def test_lote_orfao_e_encerrado(
    importa: Importar, banco: psycopg.Connection, monkeypatch: pytest.MonkeyPatch, status: str
) -> None:
    # Processo morto: o lote fica aberto, com o mesmo sha256 da próxima tentativa.
    with monkeypatch.context() as m:
        m.setattr(importacao, "_marcar_falha", lambda *_: None)
        m.setattr(importacao, "_carregar", lambda *_: 1 / 0)
        importa(_linhas(10))
    if status == "validado":
        banco.execute(
            "UPDATE ingestao.lote SET status = 'validado', linhas_lidas = 1, linhas_recorte = 1,"
            " linhas_descartadas = 0"
        )
    assert _lotes(banco) == [(status, None)]

    assert importa(_linhas(10)).saida == 0
    assert _lotes(banco) == [("falhou", "interrompido"), ("publicado", None)]


@pytest.mark.parametrize(
    ("dia", "trecho"),
    [
        (date(2062, 12, 14), "futuro"),
        (date(2026, 12, 16), "futuro"),
        (date(2026, 12, 12), "anterior ao CSV"),
    ],
)
def test_data_errada_nao_cria_lote(
    importa: Importar, banco: psycopg.Connection, dia: date, trecho: str
) -> None:
    r = importa(_linhas(10), dia)
    assert (r.saida, r.relatorio["resultado"]) == (1, "recusado")
    assert trecho in r.relatorio["mensagem"]
    assert _lotes(banco) == []


def test_data_de_hoje_e_vespera_do_zip_valem(importa: Importar) -> None:
    assert importa(_linhas(10), date(2026, 12, 13)).saida == 0
    assert importa(_linhas(11), HOJE).saida == 0


def test_lote_mais_velho_que_o_vigente(importa: Importar, banco: psycopg.Connection) -> None:
    vigente = importa(_linhas(10)).relatorio["lote_id"]
    r = importa(_linhas(12), date(2026, 12, 13), dia_zip=date(2026, 12, 13))
    assert (r.saida, r.relatorio["resultado"]) == (1, "recusado")
    assert "vigente" in r.relatorio["mensagem"]
    assert _vigente(banco) == vigente
    assert len(_lotes(banco)) == 1


def test_voltar_o_vigente_por_sql(
    importa: Importar, banco: psycopg.Connection, conectar: Conectar
) -> None:
    anterior = importa(_linhas(10)).relatorio["lote_id"]
    importa(_linhas(11))
    conectar("rastro_carga").execute(importacao.SQL_VOLTAR_VIGENTE, {"lote_id": anterior})
    assert _vigente(banco) == anterior


# --- CLI ---


def test_cli(
    dsn_carga: str,
    montar_zip: Callable[..., bytes],
    tmp_path: Path,
    url_bd: str,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv("RASTRO_DATABASE_URL", url_bd)
    arquivo = tmp_path / "e.zip"
    # Data antiga: a CLI usa o relógio real e recusa data futura.
    arquivo.write_bytes(montar_zip(_linhas(3), dia_zip=date(2026, 1, 10)))
    argumentos = ["importar", "--arquivo", str(arquivo), "--data-referencia", "2026-01-10"]
    assert main(argumentos) == 0
    assert json.loads(capsys.readouterr().out)["resultado"] == "nova_versao"


def test_cli_sem_url(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("RASTRO_DATABASE_URL", raising=False)
    assert main(["importar", "--arquivo", "x", "--data-referencia", "2026-01-10"]) == 2


def test_cli_nao_mostra_a_url(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "e.zip").write_bytes(b"x")
    monkeypatch.setenv("RASTRO_DATABASE_URL", "postgresql+psycopg://u:segredo@/x?host=/nao/existe")
    argumentos = ["importar", "--arquivo", str(tmp_path / "e.zip")]
    assert main([*argumentos, "--data-referencia", "2026-01-10"]) == 1
    saida = capsys.readouterr()
    assert "segredo" not in saida.out + saida.err


def test_cli_arquivo_inexistente(
    bd: str, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("RASTRO_DATABASE_URL", bd)
    assert main(["importar", "--arquivo", "/nao/existe", "--data-referencia", "2026-01-10"]) == 1
    assert "/nao/existe" in capsys.readouterr().err


# --- Arquivo real, fora do Git ---


@pytest.mark.skipif(
    not os.environ.get("RASTRO_TEST_ZIP_CGU"), reason="defina RASTRO_TEST_ZIP_CGU com o ZIP real"
)
def test_arquivo_real(dsn_carga: str, banco: psycopg.Connection) -> None:
    arquivo = Path(os.environ["RASTRO_TEST_ZIP_CGU"])
    with arquivo.open("rb") as f:
        dia = fonte_cgu.data_interna(f)
    r = importar(dsn_carga, arquivo, dia)
    assert r.saida == 0, r.relatorio
    rel = r.relatorio
    assert sum(rel["emendas_por_abrangencia"].values()) == rel["emendas"]
    assert rel["emendas"] + sum(rel["descartes"].values()) == rel["linhas_recorte"]

    # Recalcula direto do CSV, sem o leitor, e compara com o que ficou no banco.
    esperado = dict.fromkeys(fonte_cgu.COLUNAS_DE_VALOR, 0)
    descartadas = {n for (n,) in banco.execute("SELECT linha FROM ingestao.emenda_descartada")}
    with zipfile.ZipFile(arquivo) as z, z.open(fonte_cgu.CSV_EMENDAS) as bruto:
        texto = io.TextIOWrapper(bruto, encoding="cp1252", newline="")
        for n, linha in enumerate(csv.DictReader(texto, delimiter=";"), start=2):
            if linha["Código UF IBGE"] == "2500000" and n not in descartadas:
                for coluna in esperado:
                    esperado[coluna] += int(linha[coluna].replace(",", ""))
    somas = ", ".join(f"sum({v})::bigint" for v in importacao.VALORES)
    no_banco = banco.execute(f"SELECT {somas} FROM ingestao.emenda_vigente").fetchone()
    assert no_banco == tuple(esperado.values())

    assert importar(dsn_carga, arquivo, dia).relatorio["resultado"] == "sem_mudanca"
    print(json.dumps(rel, ensure_ascii=False))
