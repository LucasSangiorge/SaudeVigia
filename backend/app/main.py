from fastapi import FastAPI

from app.perguntas.rota import router as perguntas_router

app = FastAPI(title="SaudeVigia")
app.include_router(perguntas_router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
