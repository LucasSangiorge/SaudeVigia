"""Teste do agente de busca com LLM, PNCP e embeddings falsos: sem internet."""

from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

from ia.busca import ferramentas
from ia.busca.agente import criar_agente


class LLMFalso(GenericFakeChatModel):
    """Finge ser o Gemini: devolve as mensagens combinadas no teste, em ordem."""

    def bind_tools(self, tools, **kwargs):
        return self


def test_agente_de_busca_le_as_compras_parecidas_e_responde(
    monkeypatch, compra, embeddings_falso
):
    monkeypatch.setattr(
        ferramentas,
        "buscar_compras_do_periodo",
        lambda cliente, inicio, fim: [
            compra("Aquisição de papel a4 para escritório"),
            compra("Aquisição de losartana para hipertensão"),
        ],
    )
    llm = LLMFalso(
        messages=iter(
            [
                AIMessage(
                    content="",
                    tool_calls=[
                        {
                            "name": "buscar_compras_parecidas",
                            "args": {
                                "assunto": "remédio para pressão",
                                "inicio": "2026-11-18",
                                "fim": "2026-11-18",
                            },
                            "id": "pedido-1",
                        }
                    ],
                ),
                AIMessage(content="Sim: losartana, PNCP 18715383000140-1-000001/2026."),
            ]
        )
    )

    resultado = criar_agente(llm, embeddings_falso).invoke(
        {"messages": [HumanMessage("Teve compra de remédio para pressão em 18/11?")]}
    )

    mensagens = resultado["messages"]
    assert len(mensagens) == 4
    assert isinstance(mensagens[2], ToolMessage)
    # a compra mais parecida vem primeiro no resultado que o LLM vai ler
    assert mensagens[2].text.index("losartana") < mensagens[2].text.index("papel")
    assert "18715383000140-1-000001/2026" in mensagens[2].text
