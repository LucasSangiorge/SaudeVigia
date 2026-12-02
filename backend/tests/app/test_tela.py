"""Teste da tela de chat servida pela API."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_raiz_entrega_a_tela_de_chat():
    response = client.get("/")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert "SaudeVigia" in response.text
    assert 'fetch("/perguntar"' in response.text


def test_tela_nao_esconde_as_rotas_da_api():
    assert client.get("/health").json() == {"status": "ok"}
    assert client.get("/docs").status_code == 200
