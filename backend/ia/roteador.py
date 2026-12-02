"""Roteador: decide qual agente (compras, valores ou busca) responde a pergunta.

Ele não responde nada: só classifica a pergunta, com saída estruturada,
e o grafo encaminha para o agente escolhido.

Fluxo START -> (roteador) -> agente de compras, de valores ou de busca -> END
"""

from typing import Literal

from langchain_core.embeddings import Embeddings
from langchain_core.language_models import BaseChatModel
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, MessagesState, StateGraph
from pydantic import BaseModel, Field

from ia.busca.agente import criar_agente as criar_agente_de_busca
from ia.compras.agente import criar_agente as criar_agente_de_compras
from ia.valores.agente import criar_agente as criar_agente_de_valores

INSTRUCOES = (
    "Você encaminha perguntas sobre compras públicas de saúde para o agente certo. "
    "Escolha 'valores' se a pergunta for sobre quanto foi gasto, preço ou valor; "
    "escolha 'busca' se perguntar se houve compra de um item ou assunto específico "
    "(ex.: losartana, seringa, remédio para pressão); escolha 'compras' se for sobre "
    "quais compras de saúde foram publicadas, sem um item específico."
)


class Destino(BaseModel):
    """O formulário que o LLM é obrigado a preencher."""

    agente: Literal["compras", "valores", "busca"] = Field(
        description="Agente que deve responder a pergunta."
    )


def escolher_agente(llm: BaseChatModel, pergunta: str) -> str:
    """Pede ao LLM o agente da pergunta, já validado pelo Pydantic."""
    llm_estruturado = llm.with_structured_output(Destino)
    resultado = llm_estruturado.invoke([("system", INSTRUCOES), ("human", pergunta)])
    return Destino.model_validate(resultado).agente


def criar_assistente(
    llm: BaseChatModel,
    embeddings: Embeddings,
    memoria: BaseCheckpointSaver | None = None,
):
    """Monta o grafo com o roteador na entrada e os três agentes como nós.

    `embeddings` é o modelo que transforma texto em vetor para o agente de busca
    (o Gemini ou o falso dos testes).

    Com `memoria`, o grafo guarda as mensagens de cada conversa (thread_id)
    e a próxima pergunta chega junto com o histórico.
    """

    def rotear(state: MessagesState) -> str:
        """Lê a última pergunta e devolve o nome do nó que vai responder."""
        return escolher_agente(llm, state["messages"][-1].text)

    grafo = StateGraph(MessagesState)
    grafo.add_node("compras", criar_agente_de_compras(llm))
    grafo.add_node("valores", criar_agente_de_valores(llm))
    grafo.add_node("busca", criar_agente_de_busca(llm, embeddings))
    grafo.add_conditional_edges(START, rotear, ["compras", "valores", "busca"])
    grafo.add_edge("compras", END)
    grafo.add_edge("valores", END)
    grafo.add_edge("busca", END)
    return grafo.compile(checkpointer=memoria)
