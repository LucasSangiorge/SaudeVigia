"""Monta um agente LangGraph: o LLM decide, as ferramentas executam, em loop.

Fluxo START -> llm -> (pediu ferramenta?) -> ferramentas -> llm -> ... -> END
Os agentes de compras e de valores usam o mesmo grafo; muda só o que recebem.
"""

from datetime import date

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import SystemMessage
from langchain_core.tools import BaseTool
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition


def montar_agente(llm: BaseChatModel, ferramentas: list[BaseTool], instrucoes: str):
    """Monta e compila o grafo com o LLM, as ferramentas e as instruções recebidas."""
    llm_com_ferramentas = llm.bind_tools(ferramentas)

    def chamar_llm(state: MessagesState) -> dict:
        """Nó "llm": lê as mensagens e decide (responder ou pedir ferramentas)."""
        sistema = SystemMessage(
            f"{instrucoes} Responda em texto simples, sem Markdown (a tela mostra "
            f"o texto como veio). Hoje é {date.today().isoformat()}."
        )
        resposta = llm_com_ferramentas.invoke([sistema, *state["messages"]])
        return {"messages": [resposta]}

    grafo = StateGraph(MessagesState)
    grafo.add_node("llm", chamar_llm)
    grafo.add_node("ferramentas", ToolNode(ferramentas))
    grafo.add_edge(START, "llm")
    grafo.add_conditional_edges(
        "llm", tools_condition, {"tools": "ferramentas", END: END}
    )
    grafo.add_edge("ferramentas", "llm")
    return grafo.compile()
