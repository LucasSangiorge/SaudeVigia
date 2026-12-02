from langchain_google_genai import ChatGoogleGenerativeAI

from app.core.config import settings

# Trocado em 02/12/2026: o gemini-4-hydrogen deu 503 (sobrecarga) por dois dias.
# O 3.5-flash-lite respondeu rápido e deu conta do roteador e das ferramentas.
# Antes de trocar de novo, testar com uma chamada só (a cota grátis é pequena).
MODELO = "gemini-3.5-flash-lite"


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
