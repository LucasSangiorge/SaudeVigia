"""Roteador: decide qual agente (compras ou valores) responde a pergunta.

Ele não responde nada: só classifica a pergunta, com saída estruturada,
e o grafo encaminha para o agente escolhido.

Fluxo START -> (roteador) -> agente de compras ou agente de valores -> END
"""

from typing import Literal

from langchain_core.language_models import BaseChatModel
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, MessagesState, StateGraph
from pydantic import BaseModel, Field

from ia.compras.agente import criar_agente as criar_agente_de_compras
from ia.valores.agente import criar_agente as criar_agente_de_valores

INSTRUCOES = (
    "Você encaminha perguntas sobre compras públicas de saúde para o agente certo. "
    "Escolha 'valores' se a pergunta for sobre quanto foi gasto, preço ou valor; "
    "escolha 'compras' se for sobre quais compras foram feitas ou publicadas."
)


class Destino(BaseModel):
    """O formulário que o LLM é obrigado a preencher."""

    agente: Literal["compras", "valores"] = Field(
        description="Agente que deve responder a pergunta."
    )


def escolher_agente(llm: BaseChatModel, pergunta: str) -> str:
    """Pede ao LLM o agente da pergunta, já validado pelo Pydantic."""
    llm_estruturado = llm.with_structured_output(Destino)
    resultado = llm_estruturado.invoke([("system", INSTRUCOES), ("human", pergunta)])
    return Destino.model_validate(resultado).agente


def criar_assistente(llm: BaseChatModel, memoria: BaseCheckpointSaver | None = None):
    """Monta o grafo com o roteador na entrada e os dois agentes como nós.

    Com `memoria`, o grafo guarda as mensagens de cada conversa (thread_id)
    e a próxima pergunta chega junto com o histórico.
    """

    def rotear(state: MessagesState) -> str:
        """Lê a última pergunta e devolve o nome do nó que vai responder."""
        return escolher_agente(llm, state["messages"][-1].text)

    grafo = StateGraph(MessagesState)
    grafo.add_node("compras", criar_agente_de_compras(llm))
    grafo.add_node("valores", criar_agente_de_valores(llm))
    grafo.add_conditional_edges(START, rotear, ["compras", "valores"])
    grafo.add_edge("compras", END)
    grafo.add_edge("valores", END)
    return grafo.compile(checkpointer=memoria)
