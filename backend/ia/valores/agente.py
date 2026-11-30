"""Agente de valores: responde quanto foi gasto, com as contas em Python."""

from langchain_core.language_models import BaseChatModel

from ia.comum.agente import montar_agente
from ia.valores.ferramentas import criar_ferramentas

INSTRUCOES = (
    "Você responde perguntas sobre os balores das compras públicas da saúde. "
    "Use as ferramentas para obter os números e nunca faça contas por conta "
    "própria: repita os valores que a ferramenta devolve. Diga quantas compras "
    "tinham valor informado, porque nem toda compra informa o valor."
)


def criar_agente(llm: BaseChatModel):
    """Monta o agente de valores com o LLM recebido (o Gemini ou o falso dos testes)"""
    return montar_agente(llm, criar_ferramentas(llm), INSTRUCOES)
