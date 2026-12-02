"""RAG: guarda as compras num vector store e busca as mais parecidas com a pergunta.

Cada compra vira um Document: o objeto da compra é o texto comparado;
o metadata (órgão, valor, data, número no PNCP) volta junto no resultado.
Sem nome de servidor nem CPF (regra de dados públicos, ver ROADMAP).
"""

from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_core.vectorstores import InMemoryVectorStore


def compra_para_documento(compra: dict) -> Document:
    """Transforma uma compra do PNCP em Document: texto + etiqueta."""
    return Document(
        page_content=compra["objetoCompra"],
        metadata={
            "orgao": compra["orgaoEntidade"]["razaoSocial"],
            "valor_estimado": compra.get("valorTotalEstimado"),
            "publicada_em": (compra.get("dataPublicacaoPncp") or "")[:10],
            "numero_pncp": compra.get("numeroControlePNCP"),
        },
    )


def montar_indice(compras: list[dict], embenddings: Embeddings) -> InMemoryVectorStore:
    """Gera o vetor de cada compra e guarda tudo no vector store em memória."""
    indice = InMemoryVectorStore(embenddings)
    indice.add_documents([compra_para_documento(compra) for compra in compras])
    return indice


def buscar_parecidas(
    indice: InMemoryVectorStore, pergunta: str, k: int = 5
) -> list[Document]:
    """Devolve as k compras com significado mais parecido com a pergunta."""
    return indice.similarity_search(pergunta, k=k)
