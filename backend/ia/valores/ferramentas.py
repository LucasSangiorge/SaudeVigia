"""Ferramentas do agente de valores: as contas ficam aqui, em Python.

O LLM decide qual conta pedir e explica o resultado, mas não calcula:
conta feita por LLM pode sair errada sem aviso.
"""

from datetime import date
from statistics import median

import httpx
from langchain_core.language_models import BaseChatModel
from langchain_core.tools import BaseTool, tool

from dados.pncp import buscar_compras_do_periodo, filtrar_saude
from ia.compras.ferramentas import AVISO_LLM_FORA, AVISO_PNCP_FORA, manter_saude_humana

MAXIMO_DIAS = 31  # cada compra candidata custa uma chamada ao LLM

AVISO_PERIODO_INVERTIDO = "A data inicial é depois da data final. Confira o período."
AVISO_DATA_FUTURA = "O período termina numa data que ainda não chegou."
AVISO_PERIODO_LONGO = f"O período pode ter no máximo {MAXIMO_DIAS} dias."
AVISO_SEM_VALOR = "Nenhuma compra de saúde humana com valor informado nesse período."


def resumir_valores(compras: list[dict]) -> dict | None:
    """Calcula quantidade, total, mínimo, mediana e máximo do valor estimado.

    Valor 0.0 ou ausente conta como "não informado" e fica fora das contas
    (premissa registrada no ROADMAP). Devolve None se nenhuma compra tiver valor.
    """

    valores = [
        compra["valorTotalEstimado"]
        for compra in compras
        if compra.get("valorTotalEstimado")
    ]
    if not valores:
        return None
    return {
        "compras": len(compras),
        "com_valor_informado": len(valores),
        "total": round(sum(valores), 2),
        "minimo": min(valores),
        "mediana": round(median(valores), 2),
        "maximo": max(valores),
    }


def validar_periodo(inicio: date, fim: date, hoje: date) -> str | None:
    """Devolve um aviso se o período não puder ser consultado, ou None se estiver ok."""
    if inicio > fim:
        return AVISO_PERIODO_INVERTIDO
    if fim > hoje:
        return AVISO_DATA_FUTURA
    if (fim - inicio).days + 1 > MAXIMO_DIAS:
        return AVISO_PERIODO_LONGO
    return None


def criar_ferramentas(llm: BaseChatModel) -> list[BaseTool]:
    """Monta as ferramentas com o LLM recebido (o Gemini ou o falso dos testes)."""

    @tool
    def resumir_valores_de_saude(inicio: date, fim: date) -> dict | str:
        """Resume o valor estimado das compras de saúde humana (pregão eletrônico
        de Belo Horizonte) publicadas no PNCP entre duas datas: total, mínimo,
        mediana e máximo. Use quando o usuário perguntar quanto foi gasto ou o
        valor das compras num  período. Para um dia só, use a mesma data nos dois."""
        aviso = validar_periodo(inicio, fim, hoje=date.today())
        if aviso:
            return aviso
        try:
            with httpx.Client(timeout=60) as cliente:
                compras = buscar_compras_do_periodo(cliente, inicio, fim)
        except httpx.HTTPError:
            return AVISO_PNCP_FORA

        try:
            humanas = manter_saude_humana(llm, filtrar_saude(compras))
        except Exception:  # LLM fora do ar ou cota esgotada: avisa em vez de quebrar
            return AVISO_LLM_FORA

        return resumir_valores(humanas) or AVISO_SEM_VALOR

    return [resumir_valores_de_saude]
