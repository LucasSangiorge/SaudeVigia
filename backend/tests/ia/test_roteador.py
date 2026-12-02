"""Testes do roteador com LLM e PNCP falsos: sem internet e sem custo."""

from typing import Any

import pytest
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langchain_core.runnables import RunnableConfig, RunnableLambda
from langgraph.checkpoint.memory import InMemorySaver
from pydantic import ValidationError

from ia import roteador
from ia.busca import ferramentas as ferramentas_de_busca
from ia.compras import ferramentas as ferramentas_de_compras
from ia.valores import ferramentas as ferramentas_de_valores


class LLMFalso(GenericFakeChatModel):
    """Finge ser o Gemini nos dois papéis: no roteador e dentro do agente."""

    destino: Any = None  # o que o roteador "responde"

    def with_structured_output(self, schema, *, include_raw=False, **kwargs):
        return RunnableLambda(lambda mensagens: self.destino)

    def bind_tools(self, tools, **kwargs):
        return self


def pedido_de_ferramenta(nome: str, args: dict) -> AIMessage:
    """Mensagem em que o LLM falso pede uma ferramenta."""
    return AIMessage(
        content="", tool_calls=[{"name": nome, "args": args, "id": "pedido-1"}]
    )


@pytest.mark.parametrize("agente", ["compras", "valores", "busca"])
def test_escolher_agente_devolve_o_destino_do_llm(agente):
    llm = LLMFalso(messages=iter([]), destino={"agente": agente})

    assert roteador.escolher_agente(llm, "uma pergunta") == agente


def test_escolher_agente_rejeita_agente_que_nao_existe():
    llm = LLMFalso(messages=iter([]), destino={"agente": "clima"})

    with pytest.raises(ValidationError):
        roteador.escolher_agente(llm, "Vai chover amanhã?")


def test_assistente_manda_pergunta_de_valores_para_o_agente_de_valores(
    monkeypatch, embeddings_falso
):
    monkeypatch.setattr(
        ferramentas_de_valores, "manter_saude_humana", lambda llm, compras: compras
    )
    monkeypatch.setattr(
        ferramentas_de_valores,
        "buscar_compras_do_periodo",
        lambda cliente, inicio, fim: [
            {"objetoCompra": "Aquisição de medicamentos", "valorTotalEstimado": 40_000}
        ],
    )
    llm = LLMFalso(
        destino={"agente": "valores"},
        messages=iter(
            [
                pedido_de_ferramenta(
                    "resumir_valores_de_saude",
                    {"inicio": "2026-11-10", "fim": "2026-11-18"},
                ),
                AIMessage(content="O total estimado foi de R$ 40.000,00."),
            ]
        ),
    )

    resultado = roteador.criar_assistente(llm, embeddings_falso).invoke(
        {"messages": [HumanMessage("Quanto foi gasto de 10 a 18/11/2026?")]}
    )

    ferramenta = resultado["messages"][2]
    assert isinstance(ferramenta, ToolMessage)
    assert ferramenta.name == "resumir_valores_de_saude"
    assert resultado["messages"][-1].text == "O total estimado foi de R$ 40.000,00."


def test_assistente_manda_pergunta_de_compras_para_o_agente_de_compras(
    monkeypatch, embeddings_falso
):
    monkeypatch.setattr(
        ferramentas_de_compras, "buscar_compras_do_dia", lambda cliente, dia: []
    )
    llm = LLMFalso(
        destino={"agente": "compras"},
        messages=iter(
            [
                pedido_de_ferramenta("buscar_compras_de_saude", {"dia": "2026-11-18"}),
                AIMessage(content="Não houve compras de saúde nesse dia."),
            ]
        ),
    )

    resultado = roteador.criar_assistente(llm, embeddings_falso).invoke(
        {"messages": [HumanMessage("Teve compra de saúde no dia 18/11/2026?")]}
    )

    ferramenta = resultado["messages"][2]
    assert isinstance(ferramenta, ToolMessage)
    assert ferramenta.text == ferramentas_de_compras.AVISO_NENHUMA_COMPRA
    assert len(resultado["messages"]) == 4


def test_assistente_manda_pergunta_de_item_para_o_agente_de_busca(
    monkeypatch, compra, embeddings_falso
):
    monkeypatch.setattr(
        ferramentas_de_busca,
        "buscar_compras_do_periodo",
        lambda cliente, inicio, fim: [compra("Aquisição de losartana")],
    )
    llm = LLMFalso(
        destino={"agente": "busca"},
        messages=iter(
            [
                pedido_de_ferramenta(
                    "buscar_compras_parecidas",
                    {
                        "assunto": "losartana",
                        "inicio": "2026-11-18",
                        "fim": "2026-11-18",
                    },
                ),
                AIMessage(content="Sim, houve uma compra de losartana."),
            ]
        ),
    )

    resultado = roteador.criar_assistente(llm, embeddings_falso).invoke(
        {"messages": [HumanMessage("Teve compra de losartana em 18/11/2026?")]}
    )

    ferramenta = resultado["messages"][2]
    assert isinstance(ferramenta, ToolMessage)
    assert ferramenta.name == "buscar_compras_parecidas"
    assert "Aquisição de losartana" in ferramenta.text


def test_assistente_com_memoria_lembra_a_conversa_da_mesma_thread(embeddings_falso):
    llm = LLMFalso(
        destino={"agente": "compras"},
        messages=iter(
            [
                AIMessage(content="Olá! Pergunte sobre compras de saúde."),
                AIMessage(content="Você disse oi."),
            ]
        ),
    )
    assistente = roteador.criar_assistente(
        llm, embeddings_falso, memoria=InMemorySaver()
    )
    conversa: RunnableConfig = {"configurable": {"thread_id": "conversa-1"}}

    assistente.invoke({"messages": [HumanMessage("Oi")]}, conversa)
    resultado = assistente.invoke(
        {"messages": [HumanMessage("O que eu disse?")]}, conversa
    )

    textos = [mensagem.text for mensagem in resultado["messages"]]
    assert textos == [
        "Oi",
        "Olá! Pergunte sobre compras de saúde.",
        "O que eu disse?",
        "Você disse oi.",
    ]


def test_assistente_com_memoria_separa_conversas_diferentes(embeddings_falso):
    llm = LLMFalso(
        destino={"agente": "compras"},
        messages=iter(
            [AIMessage(content="Resposta 1"), AIMessage(content="Resposta 2")]
        ),
    )
    assistente = roteador.criar_assistente(
        llm, embeddings_falso, memoria=InMemorySaver()
    )

    assistente.invoke(
        {"messages": [HumanMessage("Oi")]}, {"configurable": {"thread_id": "pessoa-a"}}
    )
    resultado = assistente.invoke(
        {"messages": [HumanMessage("Oi")]}, {"configurable": {"thread_id": "pessoa-b"}}
    )

    assert len(resultado["messages"]) == 2
