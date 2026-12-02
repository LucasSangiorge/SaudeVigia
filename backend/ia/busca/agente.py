"""Agente de busca: o RAG completo.

A ferramenta faz o "R" (acha as compras mais parecidas com o assunto) e
devolve o texto e as etiquetas de cada uma. O resultado entra no histórico
como ToolMessage, e o LLM lê antes de responder: esse é o "A" (o contexto
aumentado) e o "G" (a resposta gerada a partir dele).
"""

from langchain_core.embeddings import Embeddings
from langchain_core.language_models import BaseChatModel

from ia.busca.ferramentas import criar_ferramentas
from ia.comum.agente import montar_agente

# A busca sempre devolve as mais parecidas, mesmo quando nenhuma tem a ver com
# a pergunta: quem confere se a compra responde de verdade é o LLM.
INSTRUCOES = (
    "Você responde se houve compra pública de algo específico (um remédio, um "
    "equipamento, um material), usando a ferramenta de busca por significado. "
    "A ferramenta devolve as compras mais parecidas, mas nem todas combinam com a "
    "pergunta: use só as que realmente têm a ver e ignore as outras. Se nenhuma "
    "combinar, diga que não encontrou compras desse item no período. Nunca invente "
    "compras. Para cada compra citada, informe o órgão, a data e o número PNCP, "
    "para que o usuário possa conferir no portal."
)


def criar_agente(llm: BaseChatModel, embeddings: Embeddings):
    """Monta o agente de busca com o LLM e os embeddings recebidos."""
    return montar_agente(llm, criar_ferramentas(embeddings), INSTRUCOES)
