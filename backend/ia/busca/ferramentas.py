"""Ferramenta do agente de busca: o "R" do RAG.

Acha as compras do PNCP mais parecidas com o assunto pelo significado
(embeddings), e não por palavra: "remédio para pressão" encontra
"losartana" mesmo sem nenhuma palavra em comum.
"""

from datetime import date

import httpx
from langchain_core.embeddings import Embeddings
from langchain_core.tools import BaseTool, tool

from dados.pncp import buscar_compras_do_periodo
from ia.compras.ferramentas import AVISO_PNCP_FORA
from ia.comum.rag import buscar_parecidas, montar_indice
from ia.valores.ferramentas import validar_periodo

QUANTIDADE = 5  # quantas compras parecidas o LLM vai ler para responder

AVISO_SEM_COMPRAS = "Nenhuma compra publicada no PNCP nesse período."
AVISO_BUSCA_FORA = (
    "A busca por significado está fora do ar agora. Tente de novo em alguns minutos."
)


def criar_ferramentas(embeddings: Embeddings) -> list[BaseTool]:
    """Monta as ferramentas com os embeddings (o Gemini ou o falso dos testes)."""

    @tool
    def buscar_compras_parecidas(
        assunto: str, inicio: date, fim: date
    ) -> list[dict] | str:
        """Busca, pelo significado, as compras (pregão eletrônico de Belo Horizonte)
        publicadas no PNCP entre duas datas que mais combinam com um assunto,
        mesmo quando o texto da compra usa outras palavras. Use quando o usuário
        perguntar se houve compra de algo específico (ex.: "remédio para pressão").
        Devolve as mais parecidas, com órgão, valor estimado, data e número PNCP."""
        aviso = validar_periodo(inicio, fim, hoje=date.today())
        if aviso:
            return aviso
        try:
            with httpx.Client(timeout=60) as cliente:
                compras = buscar_compras_do_periodo(cliente, inicio, fim)
        except httpx.HTTPError:
            return AVISO_PNCP_FORA
        if not compras:
            return AVISO_SEM_COMPRAS

        try:
            indice = montar_indice(compras, embeddings)
            documentos = buscar_parecidas(indice, assunto, k=QUANTIDADE)
        except Exception:  # Gemini fora do ar ou cota esgotada: avisa em vez de quebrar
            return AVISO_BUSCA_FORA

        return [
            {"objeto": documento.page_content, **documento.metadata}
            for documento in documentos
        ]

    return [buscar_compras_parecidas]
