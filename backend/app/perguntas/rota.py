"""Rota POST /perguntar: leva a pergunta ao assistente (roteador + agentes).

Fluxo: confere o limite do dia -> chama o assistente com o thread_id da
conversa -> devolve a última mensagem. Se o Gemini falhar (ex.: 503 ou cota
esgotada), devolve um aviso amigável em vez de um erro 500.
"""

import logging
from datetime import date
from functools import lru_cache
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request, status
from langchain_core.messages import HumanMessage
from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph.state import CompiledStateGraph

from app.perguntas.limite import LimiteDiario
from app.perguntas.schemas import Pergunta, Resposta
from ia.roteador import criar_assistente

log = logging.getLogger(__name__)

# Gemini grátis: poucas chamadas por dia, e cada pergunta gasta várias
PERGUNTAS_POR_PESSOA_POR_DIA = 3
PERGUNTAS_POR_DIA = 10

AVISO_LIMITE = (
    "O limite de perguntas de hoje acabou (o projeto usa a cota grátis do Gemini). "
    "Tente de novo amanhã."
)
AVISO_IA_FORA = (
    "O assistente está sobrecarregado ou fora do ar agora. "
    "Tente de novo em alguns minutos."
)

router = APIRouter(tags=["perguntas"])


@lru_cache
def obter_assistente() -> CompiledStateGraph:
    """Monta o assistente uma vez só e reaproveita em todas as perguntas.

    O import fica aqui dentro: o Gemini exige a chave e as configurações do
    .env, e assim a API sobe (e os testes rodam) sem elas. Os testes trocam
    esta função por um assistente falso (dependency_overrides).
    """
    from ia.comum.embeddings import criar_embeddings
    from ia.comum.llm import criar_llm

    # InMemorySaver: a conversa some se a API reiniciar (decisão da versão 1)
    return criar_assistente(criar_llm(), criar_embeddings(), memoria=InMemorySaver())


@lru_cache
def obter_limite() -> LimiteDiario:
    """Um limite só para a API inteira (o lru_cache guarda a mesma instância)."""
    return LimiteDiario(
        por_pessoa=PERGUNTAS_POR_PESSOA_POR_DIA, total=PERGUNTAS_POR_DIA
    )


def identificar_pessoa(request: Request) -> str:
    """IP de quem perguntou.

    No Render a API fica atrás de um proxy, e o IP real chega no cabeçalho
    X-Forwarded-For. Ele pode ser falsificado, por isso também existe o
    limite total do dia, que não depende do IP.
    """
    encaminhado = request.headers.get("x-forwarded-for")
    if encaminhado:
        return encaminhado.split(",")[0].strip()
    return request.client.host if request.client else "desconhecido"


@router.post(
    "/perguntar",
    responses={
        status.HTTP_429_TOO_MANY_REQUESTS: {"description": "Limite do dia atingido"},
        status.HTTP_503_SERVICE_UNAVAILABLE: {"description": "Gemini fora do ar"},
    },
)
def perguntar(
    dados: Pergunta,
    request: Request,
    assistente: Annotated[CompiledStateGraph, Depends(obter_assistente)],
    limite: Annotated[LimiteDiario, Depends(obter_limite)],
) -> Resposta:
    """Responde perguntas sobre compras públicas de saúde em Belo Horizonte.

    Rota síncrona (def, sem async): o assistente demora e bloqueia, então o
    FastAPI roda cada pergunta numa thread separada.
    """
    if not limite.registrar(identificar_pessoa(request), hoje=date.today()):
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, AVISO_LIMITE)

    conversa_id = dados.conversa_id or str(uuid4())
    conversa: RunnableConfig = {"configurable": {"thread_id": conversa_id}}
    try:
        resultado = assistente.invoke(
            {"messages": [HumanMessage(dados.pergunta)]}, conversa
        )
    except Exception:  # Gemini fora do ar, cota esgotada, tempo esgotado...
        log.exception("Falha ao responder a pergunta")
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, AVISO_IA_FORA
        ) from None

    return Resposta(resposta=resultado["messages"][-1].text, conversa_id=conversa_id)
