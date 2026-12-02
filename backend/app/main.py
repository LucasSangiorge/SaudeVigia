from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.perguntas.rota import router as perguntas_router

# Tela de chat (SV-27): HTML, CSS e JS puros, servidos pela própria API.
# Mesmo endereço da API: sem servidor separado e sem configurar CORS.
PASTA_DA_TELA = Path(__file__).parent / "static"

app = FastAPI(title="SaudeVigia")
app.include_router(perguntas_router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


# Por último: o "/" pega tudo o que nenhuma rota acima pegou.
# html=True entrega o index.html quando alguém abre a raiz do site.
app.mount("/", StaticFiles(directory=PASTA_DA_TELA, html=True), name="tela")
