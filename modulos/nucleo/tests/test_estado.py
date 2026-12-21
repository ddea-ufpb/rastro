"""N-02: seis estados, primeira linha que casar. Todos os ramos e as fronteiras."""

import psycopg
import pytest

# (empenhado, liquidado, pago, rap_cancelado, rap_pago) em centavos
CASOS = [
    ((100, 100, 100, 0, 0), "paga"),  # P = D
    ((100, 0, 0, 0, 100), "paga"),  # só restos a pagar
    ((100, 0, 60, 40, 0), "paga"),  # P = D depois do cancelamento
    ((100, 100, 150, 0, 0), "paga"),  # P > D
    ((100, 100, 99, 0, 0), "paga_em_parte"),
    ((100, 0, 0, 0, 1), "paga_em_parte"),
    ((100, 0, 0, 100, 0), "cancelada"),  # D = 0
    ((100, 100, 0, 150, 0), "cancelada"),  # D < 0, mesmo liquidada
    ((100, 50, 0, 0, 0), "liquidada"),
    ((100, 50, 0, 99, 0), "liquidada"),  # D = 1
    ((100, 0, 0, 0, 0), "empenhada"),
    ((100, 0, 0, 99, 0), "empenhada"),
    ((0, 0, 0, 0, 0), "sem_execucao"),
    ((0, 10, 0, 0, 0), "liquidada"),  # liquidado sem empenho no ano: rap
]


@pytest.mark.parametrize(("valores", "esperado"), CASOS)
def test_regra_n02(leitor: psycopg.Connection, valores: tuple[int, ...], esperado: str) -> None:
    obtido = leitor.execute(
        "SELECT nucleo.estado_execucao(%s, %s, %s, %s, %s)", valores
    ).fetchone()[0]
    assert obtido == esperado


def test_todos_os_estados_cobertos() -> None:
    assert {e for _, e in CASOS} == {
        "paga",
        "paga_em_parte",
        "cancelada",
        "liquidada",
        "empenhada",
        "sem_execucao",
    }


def test_valor_nulo_nao_vira_estado(leitor: psycopg.Connection) -> None:
    assert leitor.execute("SELECT nucleo.estado_execucao(NULL, 0, 0, 0, 0)").fetchone() == (None,)
