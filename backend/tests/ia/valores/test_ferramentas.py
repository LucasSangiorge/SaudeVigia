"""Testes das contas do agente de valores (Python puro, sem LLM e sem internet)."""

from ia.valores.ferramentas import resumir_valores


def compra(valor: float | None) -> dict:
    """Compra mínima para os testes: só o campo usado nas contas."""
    return {"valorTotalEstimado": valor}


def test_resumir_valores_calcula_total_minimo_mediana_e_maximo():
    compras = [
        compra(10_000),
        compra(12_000),
        compra(15_000),
        compra(18_000),
        compra(2_000_000),
    ]

    resumo = resumir_valores(compras)

    assert resumo == {
        "compras": 5,
        "com_valor_informado": 5,
        "total": 2_055_000,
        "minimo": 10_000,
        "mediana": 15_000,
        "maximo": 2_000_000,
    }


def test_resumir_valores_ignora_valor_zero_e_ausente():
    compras = [compra(10_000), compra(0.0), compra(None), compra(20_000)]

    resumo = resumir_valores(compras)

    assert resumo is not None
    assert resumo["compras"] == 4
    assert resumo["com_valor_informado"] == 2
    assert resumo["mediana"] == 15_000


def test_resumir_valores_devolve_none_sem_valor_informado():
    assert resumir_valores([compra(0.0), compra(None)]) is None
