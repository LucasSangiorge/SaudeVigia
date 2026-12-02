"""Testes da rota POST /perguntar com um assistente falso: sem Gemini e sem custo."""

import pytest
from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage

from app.main import app
from app.perguntas import rota
from app.perguntas.limite import LimiteDiario


class AssistenteFalso:
    """Finge ser o grafo: guarda o que recebeu e devolve uma resposta pronta."""

    def __init__(self, falhar: bool = False):
        self.falhar = falhar
        self.conversas: list[str] = []

    def invoke(self, entrada, config):
        if self.falhar:
            raise RuntimeError("503 UNAVAILABLE")
        self.conversas.append(config["configurable"]["thread_id"])
        return {"messages": [*entrada["messages"], AIMessage("Resposta do teste.")]}


@pytest.fixture
def assistente():
    """Troca o assistente de verdade (Gemini) pelo falso em todas as rotas."""
    falso = AssistenteFalso()
    app.dependency_overrides[rota.obter_assistente] = lambda: falso
    # Um limite só para o teste inteiro: criado aqui fora, a contagem acumula
    limite = LimiteDiario(por_pessoa=2, total=10)
    app.dependency_overrides[rota.obter_limite] = lambda: limite
    yield falso
    app.dependency_overrides.clear()


client = TestClient(app)


def test_perguntar_devolve_a_resposta_e_um_id_de_conversa(assistente):
    response = client.post("/perguntar", json={"pergunta": "Teve compra de losartana?"})

    assert response.status_code == 200
    corpo = response.json()
    assert corpo["resposta"] == "Resposta do teste."
    assert corpo["conversa_id"] == assistente.conversas[0]


def test_perguntar_continua_a_mesma_conversa(assistente):
    primeira = client.post(
        "/perguntar", json={"pergunta": "Teve compra no dia 18?"}
    ).json()

    client.post(
        "/perguntar",
        json={"pergunta": "E no dia 19?", "conversa_id": primeira["conversa_id"]},
    )

    assert assistente.conversas == [primeira["conversa_id"]] * 2


def test_perguntar_recusa_pergunta_vazia(assistente):
    response = client.post("/perguntar", json={"pergunta": "   "})

    assert response.status_code == 422
    assert assistente.conversas == []


def test_perguntar_avisa_quando_passa_do_limite(assistente):
    for _ in range(2):
        client.post("/perguntar", json={"pergunta": "Teve compra de losartana?"})

    response = client.post("/perguntar", json={"pergunta": "Teve compra de seringa?"})

    assert response.status_code == 429
    assert response.json()["detail"] == rota.AVISO_LIMITE


def test_perguntar_avisa_quando_o_gemini_cai(assistente):
    app.dependency_overrides[rota.obter_assistente] = lambda: AssistenteFalso(
        falhar=True
    )

    response = client.post("/perguntar", json={"pergunta": "Teve compra de losartana?"})

    assert response.status_code == 503
    assert response.json()["detail"] == rota.AVISO_IA_FORA


def test_limite_conta_pelo_ip_que_vem_do_proxy(assistente):
    def perguntar_como(ip: str):
        return client.post(
            "/perguntar",
            json={"pergunta": "Teve compra de losartana?"},
            headers={"X-Forwarded-For": f"{ip}, 10.0.0.1"},
        )

    perguntar_como("200.1.1.1")
    perguntar_como("200.1.1.1")

    assert perguntar_como("200.1.1.1").status_code == 429
    assert perguntar_como("200.2.2.2").status_code == 200
