from langchain_google_genai import ChatGoogleGenerativeAI

from app.core.config import settings

MODELO = "gemini-4-hydrogen"


def criar_llm() -> ChatGoogleGenerativeAI:
    return ChatGoogleGenerativeAI(
        model=MODELO,
        api_key=settings.google_api_key,
        # O cliente já tenta de novo sozinho quando o Gemini falha (ex.: 503).
        # Poucas tentativas e um tempo máximo: na API, melhor avisar logo
        # do que deixar a pessoa esperando minutos por uma resposta.
        max_retries=2,
        timeout=60,
    )
