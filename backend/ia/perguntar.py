"""Conversa com o assistente do SaudeVigia pelo terminal, com memória.

Uso (dentro da pasta backend, com o venv ativado):
    python -m ia.perguntar

Digite uma pergunta por vez; "sair" encerra. Cada pergunta gasta várias chamadas
ao Gemini (roteador, agente e uma por compra candidata): a cota grátis é pequena.
"""

from uuid import uuid4

from langchain_core.messages import HumanMessage
from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.memory import InMemorySaver

from ia.comum.embeddings import criar_embeddings
from ia.comum.llm import criar_llm
from ia.roteador import criar_assistente


def mostrar_mensagens(mensagens: list, a_partir_de: int = 0) -> None:
    """Mostra cada passo do agente: pergunta, pedido de ferramenta,
    resultado e resposta. `a_partir_de` pula as mensagens já mostradas."""
    for numero, mensagem in enumerate(mensagens[a_partir_de:], start=a_partir_de + 1):
        print(f"\n[{numero}] {type(mensagem).__name__}")
        if getattr(mensagem, "tool_calls", None):
            for pedido in mensagem.tool_calls:
                print(f"    pediu a ferramenta: {pedido['name']} {pedido['args']}")
        else:
            print("   ", mensagem.text[:300])


if __name__ == "__main__":
    assistente = criar_assistente(
        criar_llm(), criar_embeddings(), memoria=InMemorySaver()
    )
    conversa: RunnableConfig = {"configurable": {"thread_id": str(uuid4())}}
    ja_mostradas = 0

    while True:
        pergunta = input("\nVocê: ").strip()
        if not pergunta:
            continue
        if pergunta.lower() == "sair":
            break

        resultado = assistente.invoke({"messages": [HumanMessage(pergunta)]}, conversa)
        mostrar_mensagens(resultado["messages"], a_partir_de=ja_mostradas)
        ja_mostradas = len(resultado["messages"])
