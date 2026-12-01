"""Testes das contas do agente de valores (Python puro, sem LLM e sem internet)."""

from datetime import date

import httpx
import pytest
from langchain_core.language_models.fake_chat_models import FakeListChatModel

from ia.valores import ferramentas

HOJE = date(2026, 11, 26)


def compra(valor: float | None, objeto: str = "Aquisição de medicamentos") -> dict:
    """Compra mínima para os testes: só o campo usado."""
    return {"objetoCompra": objeto, "valorTotalEstimado": valor}


@pytest.fixture
def resumir_valores_de_saude(monkeypatch):
    """A ferramenta pronta, com a confirmação do LLM trocada por "mantém todas"."""
    monkeypatch.setattr(
        ferramentas, "manter_saude_humana", lambda llm, compras: compras
    )
    [ferramenta] = ferramentas.criar_ferramentas(FakeListChatModel(responses=[]))
    return ferramenta


def test_resumir_valores_calcula_total_minimo_mediana_e_maximo():
    compras = [
        compra(10_000),
        compra(12_000),
        compra(15_000),
        compra(18_000),
        compra(2_000_000),
    ]

    resumo = ferramentas.resumir_valores(compras)

    assert resumo == {
        "compras": 5,
        "com_valor_informado": 5,
        "total": 2_055_000,
        "minimo": 10_000,
        "mediana": 15_000,
        "maximo": 2_000_000,
    }


def test_resumir_valores_ignora_valor_zero_e_ausente():
    compras = [compra(10_000), compra(0.0), compra(None), compra(20_000)]

    resumo = ferramentas.resumir_valores(compras)

    assert resumo is not None
    assert resumo["compras"] == 4
    assert resumo["com_valor_informado"] == 2
    assert resumo["mediana"] == 15_000


def test_resumir_valores_devolve_none_sem_valor_informado():
    assert ferramentas.resumir_valores([compra(0.0), compra(None)]) is None


@pytest.mark.parametrize(
    ("inicio", "fim", "aviso"),
    [
        (date(2026, 11, 18), date(2026, 11, 10), ferramentas.AVISO_PERIODO_INVERTIDO),
        (date(2026, 11, 20), date(2026, 11, 29), ferramentas.AVISO_DATA_FUTURA),
        (date(2026, 9, 1), date(2026, 11, 18), ferramentas.AVISO_PERIODO_LONGO),
        (date(2026, 11, 10), date(2026, 11, 18), None),
    ],
)
def test_validar_periodo(inicio, fim, aviso):
    assert ferramentas.validar_periodo(inicio, fim, hoje=HOJE) == aviso


def test_ferramenta_resume_so_as_compras_de_saude(
    monkeypatch, resumir_valores_de_saude
):
    def busca_falsa(cliente, inicio, fim):
        assert (inicio, fim) == (date(2026, 11, 10), date(2026, 11, 18))
        return [compra(10_000), compra(30_000), compra(999_999, "Papel A4")]

    monkeypatch.setattr(ferramentas, "buscar_compras_do_periodo", busca_falsa)

    resultado = resumir_valores_de_saude.invoke(
        {"inicio": "2026-11-10", "fim": "2026-11-18"}
    )

    assert resultado["total"] == 40_000
    assert resultado["mediana"] == 20_000


def test_ferramenta_avisa_periodo_invertido_sem_chamar_o_pncp(
    monkeypatch, resumir_valores_de_saude
):
    def busca_proibida(cliente, inicio, fim):
        raise AssertionError("com período inválido, o PNCP não deve ser chamado")

    monkeypatch.setattr(ferramentas, "buscar_compras_do_periodo", busca_proibida)

    resultado = resumir_valores_de_saude.invoke(
        {"inicio": "2026-11-18", "fim": "2026-11-10"}
    )

    assert resultado == ferramentas.AVISO_PERIODO_INVERTIDO


def test_ferramenta_avisa_quando_nao_ha_valor(monkeypatch, resumir_valores_de_saude):
    monkeypatch.setattr(
        ferramentas, "buscar_compras_do_periodo", lambda cliente, i, f: [compra(0.0)]
    )

    resultado = resumir_valores_de_saude.invoke(
        {"inicio": "2026-11-10", "fim": "2026-11-18"}
    )

    assert resultado == ferramentas.AVISO_SEM_VALOR


def test_ferramenta_avisa_quando_o_pncp_falha(monkeypatch, resumir_valores_de_saude):
    def busca_com_erro(cliente, inicio, fim):
        raise httpx.ConnectError("PNCP fora do ar")

    monkeypatch.setattr(ferramentas, "buscar_compras_do_periodo", busca_com_erro)

    resultado = resumir_valores_de_saude.invoke(
        {"inicio": "2026-11-10", "fim": "2026-11-18"}
    )

    assert resultado == ferramentas.AVISO_PNCP_FORA
