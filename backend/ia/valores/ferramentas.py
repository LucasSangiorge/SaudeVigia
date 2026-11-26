"""Ferramentas do agente de valores: as contas ficam aqui, em Python.

O LLM decide qual conta pedir e explicar o resultado, mas não calcula:
conta feita por LLM pode sair errada sem aviso.
"""

from statistics import median


def resumir_valores(compras: list[dict]) -> dict | None:
    """Calcula quantidade, total, mínimo, mediana e máximo do valor estimado.

    Valor 0.0 ou ausente conta como "não informado" e fica fora das contas
    (premissa registrada no ROADMAP). Devolve NOne se nenhuma compra tiver valor.
    """

    valores = [
        compra["valorTotalEstimado"]
        for compra in compras
        if compra.get("valorTotalEstimado")
    ]
    if not valores:
        return None
    return{
        "compras": len(compras),
        "com_valor_informado": len(valores),
        "total": round(sum(valores),2),
        "minimo": min(valores),
        "mediana": round(median(valores), 2),
        "maximo": max(valores),
    }
