"""Embeddings: transforma texto em vetores para a busca por significado.

Textos com significado parecido viram vetores que apontam para direções
parecidas. Trocar de modelo (ex.: um local) muda só este arquivo, como o llm.py.
"""

from math import sqrt

from langchain_google_genai import GoogleGenerativeAIEmbeddings

MODELO = "gemini-embedding-001"  # estável; os "preview" mudam sem aviso


def criar_embeddings() -> GoogleGenerativeAIEmbeddings:
    # Import aqui dentro: o settings exige o .env (banco e chave), e assim o
    # resto do arquivo (a similaridade) roda nos testes e no CI sem ele
    from app.core.config import settings

    return GoogleGenerativeAIEmbeddings(
        model=MODELO,
        api_key=settings.google_api_key,
    )


def similaridade(a: list[float], b: list[float]) -> float:
    """Nota de -1 a 1 para o quanto dois vetores apontam na mesma direção.

    1 = mesma direção (significado parecido), 0 = sem relação,
    -1 = direções opostas. É a "similaridade do cosseno".
    """
    produto = sum(x * y for x, y in zip(a, b, strict=True))
    tamanho_a = sqrt(sum(x * x for x in a))
    tamanho_b = sqrt(sum(y * y for y in b))
    return produto / (tamanho_a * tamanho_b)
