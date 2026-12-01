"""Agente de compras: diz quais compras de saúde humana foram publicadas."""

from langchain_core.language_models import BaseChatModel

from ia.compras.ferramentas import criar_ferramentas
from ia.comum.agente import montar_agente

INSTRUCOES = (
    "Você responde perguntas sobre compras públicas de saúde. "
    "Use as ferramentas para buscar os dados e não invente compras."
)


def criar_agente(llm: BaseChatModel):
    """Monta o agente de compras com o LLM recebido (o Gemini ou o falso dos testes)."""
    return montar_agente(llm, criar_ferramentas(llm), INSTRUCOES)
