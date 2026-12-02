"""Dublês compartilhados pelos testes de ia/ (comum, busca...)."""

import pytest
from langchain_core.embeddings import Embeddings

# Cada posição do vetor falso conta as palavras de um assunto
ASSUNTOS = [
    {"losartana", "pressão", "hipertensão"},
    {"papel", "a4", "escritório"},
    {"arroz", "feijão", "merenda"},
]


class EmbeddingsFalso(Embeddings):
    """Vetor de 3 números: quantas palavras de cada assunto o texto tem."""

    def embed_query(self, text: str) -> list[float]:
        palavras = text.lower().split()
        # o 0.1 evita vetor só de zeros, que não tem direção
        return [sum(p in assunto for p in palavras) + 0.1 for assunto in ASSUNTOS]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self.embed_query(texto) for texto in texts]


@pytest.fixture
def embeddings_falso() -> Embeddings:
    """Embeddings sem modelo, sem internet e sem custo."""
    return EmbeddingsFalso()


@pytest.fixture
def compra():
    """Fábrica de compras no formato do PNCP, com os campos usados no Document."""

    def criar(objeto: str) -> dict:
        return {
            "objetoCompra": objeto,
            "orgaoEntidade": {"razaoSocial": "PREFEITURA DE BELO HORIZONTE"},
            "valorTotalEstimado": 10_000.0,
            "dataPublicacaoPncp": "2026-11-18T04:00:23",
            "numeroControlePNCP": "18715383000140-1-000001/2026",
            "usuarioNome": "Nome de um servidor",
        }

    return criar
