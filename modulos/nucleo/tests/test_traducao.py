"""Tradução versionada: fonte obrigatória, nada proibido, versão fechada (N-03, N-04)."""

import unicodedata

import psycopg
import pytest

PROIBIDAS = [
    "obra",
    "entreg",
    "conclui",
    "pront",
    "executad",
    "inaugur",
    "servico prestado",
    "desvi",
    "atrasad",
]
ESTADOS = {"paga", "paga_em_parte", "cancelada", "liquidada", "empenhada", "sem_execucao"}


def _normal(texto: str) -> str:
    sem_acento = unicodedata.normalize("NFKD", texto.lower())
    return "".join(c for c in sem_acento if not unicodedata.combining(c))


def test_versao_inicial_completa(leitor: psycopg.Connection) -> None:
    termos = leitor.execute(
        "SELECT slug, estado, traducao, explicacao, fonte_titulo, fonte_url"
        " FROM nucleo.termo_vigente ORDER BY ordem"
    ).fetchall()
    assert {t[1] for t in termos if t[1]} == ESTADOS
    for slug, _, traducao, explicacao, titulo, url in termos:
        assert titulo and url.startswith("https://"), slug
        texto = _normal(f"{traducao} {explicacao}")
        for proibida in PROIBIDAS:
            assert not any(p.startswith(proibida) for p in texto.split()), (slug, proibida)


def _nova_versao(banco: psycopg.Connection, versao: int, troca: dict[str, str]) -> None:
    with banco.transaction():
        banco.execute(
            "INSERT INTO nucleo.traducao (versao, responsavel, aprovada_por, nota)"
            " VALUES (%s, 'a', 'b', 'teste')",
            (versao,),
        )
        banco.execute(
            "INSERT INTO nucleo.termo SELECT %s, slug, estado, ordem, termo_oficial,"
            " traducao, explicacao, fonte_titulo, fonte_url FROM nucleo.termo WHERE versao = 1",
            (versao,),
        )
        for coluna, valor in troca.items():
            # Troca na mesma transação: o trigger só aceita INSERT, então refaz a linha.
            linha = banco.execute(
                "SELECT * FROM nucleo.termo WHERE versao = %s AND slug = 'paga'", (versao,)
            ).fetchone()
            assert linha
            banco.execute("SET LOCAL session_replication_role = replica")
            banco.execute(
                f"UPDATE nucleo.termo SET {coluna} = %s WHERE versao = %s AND slug = 'paga'",
                (valor, versao),
            )
            banco.execute("SET LOCAL session_replication_role = origin")


def test_versao_nova_passa_a_valer(banco: psycopg.Connection, leitor: psycopg.Connection) -> None:
    _nova_versao(banco, 2, {"traducao": "Dinheiro todo pago"})
    assert leitor.execute(
        "SELECT versao, traducao FROM nucleo.termo_vigente WHERE slug = 'paga'"
    ).fetchone() == (2, "Dinheiro todo pago")


@pytest.mark.parametrize(
    "texto",
    [
        "A obra foi entregue",
        "Serviço prestado",
        "Concluída",
        "Está PRONTA",
        "Executada",
        "Houve desvio",
        "Pagamento atrasado",
        "Inaugurada",
    ],
)
def test_expressao_proibida_recusada(banco: psycopg.Connection, texto: str) -> None:
    with pytest.raises(psycopg.errors.CheckViolation) as erro:
        _nova_versao(banco, 2, {"explicacao": texto})
    assert erro.value.diag.constraint_name == "termo_sem_expressao_proibida"


def test_palavra_parecida_aceita(banco: psycopg.Connection) -> None:
    _nova_versao(banco, 2, {"explicacao": "Pagamento obrigatório, conforme a obrigação legal"})


@pytest.mark.parametrize(
    ("coluna", "valor", "regra"),
    [
        ("fonte_url", "http://inseguro", "termo_fonte_preenchida"),
        ("fonte_titulo", "", "termo_fonte_preenchida"),
        ("traducao", "", "termo_textos_preenchidos"),
    ],
)
def test_fonte_e_texto_obrigatorios(
    banco: psycopg.Connection, coluna: str, valor: str, regra: str
) -> None:
    with pytest.raises(psycopg.errors.CheckViolation) as erro:
        _nova_versao(banco, 2, {coluna: valor})
    assert erro.value.diag.constraint_name == regra


def test_versao_publicada_nao_muda(banco: psycopg.Connection) -> None:
    for sql in (
        "UPDATE nucleo.termo SET traducao = 'x' WHERE versao = 1 AND slug = 'paga'",
        "DELETE FROM nucleo.termo WHERE versao = 1",
        "UPDATE nucleo.traducao SET nota = 'x'",
        "INSERT INTO nucleo.termo SELECT 1, 'novo', NULL, 99, 'a', 'b', 'c', 'd', 'https://x' ",
    ):
        with pytest.raises(psycopg.errors.CheckViolation) as erro:
            banco.execute(sql)
        assert erro.value.diag.constraint_name == "traducao_versao_fechada", sql


def test_versao_sem_os_seis_estados(banco: psycopg.Connection) -> None:
    with pytest.raises(psycopg.errors.CheckViolation) as erro, banco.transaction():
        banco.execute(
            "INSERT INTO nucleo.traducao (versao, responsavel, aprovada_por, nota)"
            " VALUES (2, 'a', 'b', 'incompleta')"
        )
    assert erro.value.diag.constraint_name == "traducao_seis_estados"


def test_mesma_pessoa_nao_aprova(banco: psycopg.Connection) -> None:
    with pytest.raises(psycopg.errors.CheckViolation) as erro:
        banco.execute(
            "INSERT INTO nucleo.traducao (versao, responsavel, aprovada_por, nota)"
            " VALUES (2, 'a', 'a', 'x')"
        )
    assert erro.value.diag.constraint_name == "traducao_aprovada_por_outro"


def test_leitor_nao_escreve(leitor: psycopg.Connection) -> None:
    with pytest.raises(psycopg.errors.InsufficientPrivilege):
        leitor.execute("INSERT INTO nucleo.traducao VALUES (9, now(), 'a', 'b', 'c')")
