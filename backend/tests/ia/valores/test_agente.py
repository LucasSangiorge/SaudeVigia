"""Teste do agente de valores com LLM e PNCP falsos: sem internet e sem custo."""

from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

from ia.valores import ferramentas
from ia.valores.agente import criar_agente


class LLMFalso(GenericFakeChatModel):
    """Finge ser o Gemini: devolve as mensagens combinadas no teste, em ordem."""

    def bind_tools(self, tools, *kawargs):
        return self


def test_agente_de_valores_chama_a_ferramenta_e_responde(monkeypatch):
    monkeypatch.setattr(ferramentas, "manter_saude_humana", lambda llm, c: c)
    monkeypatch.setattr(
        ferramentas,
        "buscar_compras_do_periodo",
        lambda cliente, inicio, fim: [
            {"objetoCompra": "Aquisição de medicamentos", "valorTotalEstimado": 10_000},
            {"objetoCompra": "Aquisição de medicamentos", "valorTotalEstimado": 30_000},
        ],
    )
    llm = LLMFalso(
        messages=iter(
            [
                AIMessage(
                    content="",
                    tool_calls=[
                        {
                            "name": "resumir_valores_de_saude",
                            "args": {"inicio": "2026-11-10", "fim": "2026-11-18"},
                            "id": "pedido-1",
                        }
                    ],
                ),
                AIMessage(content="O total estimado foi de R$ 40.000,00."),
            ]
        )
    )

    resultado = criar_agente(llm).invoke(
        {"messages": [HumanMessage("Quanto foi gasto de 10 a 18/11/2026?")]}
    )

    mensagens = resultado["messages"]
    assert len(mensagens) == 4
    assert isinstance(mensagens[2], ToolMessage)
    assert '"total": 40000' in mensagens[2].text
    assert mensagens[-1].text == "O total estimado foi de R$ 40.000,00."
