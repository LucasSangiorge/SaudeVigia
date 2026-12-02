"""Testes da ferramenta de busca: PNCP trocado por uma lista e embeddings falsos."""

from datetime import date, timedelta

import httpx
import pytest

from ia.busca import ferramentas

ONTEM = date.today() - timedelta(days=1)


@pytest.fixture
def buscar_compras_parecidas(embeddings_falso):
    """A ferramenta pronta, com os embeddings falsos."""
    [ferramenta] = ferramentas.criar_ferramentas(embeddings_falso)
    return ferramenta


def perguntar(ferramenta, assunto: str, inicio: date = ONTEM, fim: date = ONTEM):
    """Chama a ferramenta do jeito que o LLM chama: com um dicionário de argumentos."""
    return ferramenta.invoke({"assunto": assunto, "inicio": inicio, "fim": fim})


def test_ferramenta_devolve_a_compra_parecida_com_as_etiquetas(
    monkeypatch, compra, buscar_compras_parecidas
):
    compras = [
        compra("Aquisição de papel a4 para escritório"),
        compra("Aquisição de losartana para hipertensão"),
    ]
    monkeypatch.setattr(
        ferramentas, "buscar_compras_do_periodo", lambda cliente, inicio, fim: compras
    )

    resultado = perguntar(buscar_compras_parecidas, "remédio para pressão")

    assert resultado[0] == {
        "objeto": "Aquisição de losartana para hipertensão",
        "orgao": "PREFEITURA DE BELO HORIZONTE",
        "valor_estimado": 10_000.0,
        "publicada_em": "2026-11-18",
        "numero_pncp": "18715383000140-1-000001/2026",
    }


def test_ferramenta_devolve_no_maximo_a_quantidade_combinada(
    monkeypatch, compra, buscar_compras_parecidas
):
    compras = [compra(f"Aquisição de item {numero}") for numero in range(8)]
    monkeypatch.setattr(
        ferramentas, "buscar_compras_do_periodo", lambda cliente, inicio, fim: compras
    )

    resultado = perguntar(buscar_compras_parecidas, "remédio para pressão")

    assert len(resultado) == ferramentas.QUANTIDADE


def test_ferramenta_avisa_quando_o_periodo_nao_tem_compras(
    monkeypatch, buscar_compras_parecidas
):
    monkeypatch.setattr(
        ferramentas, "buscar_compras_do_periodo", lambda cliente, inicio, fim: []
    )

    resultado = perguntar(buscar_compras_parecidas, "remédio para pressão")

    assert resultado == ferramentas.AVISO_SEM_COMPRAS


def test_ferramenta_avisa_quando_o_pncp_cai(monkeypatch, buscar_compras_parecidas):
    def pncp_fora(cliente, inicio, fim):
        raise httpx.ConnectError("sem conexão")

    monkeypatch.setattr(ferramentas, "buscar_compras_do_periodo", pncp_fora)

    resultado = perguntar(buscar_compras_parecidas, "remédio para pressão")

    assert resultado == ferramentas.AVISO_PNCP_FORA


def test_ferramenta_avisa_quando_a_busca_cai(
    monkeypatch, compra, buscar_compras_parecidas
):
    compras = [compra("Aquisição de losartana")]
    monkeypatch.setattr(
        ferramentas, "buscar_compras_do_periodo", lambda cliente, inicio, fim: compras
    )

    def busca_fora(compras, embeddings):
        raise RuntimeError("503 UNAVAILABLE")

    monkeypatch.setattr(ferramentas, "montar_indice", busca_fora)

    resultado = perguntar(buscar_compras_parecidas, "remédio para pressão")

    assert resultado == ferramentas.AVISO_BUSCA_FORA


def test_ferramenta_nao_busca_no_pncp_com_periodo_invalido(
    monkeypatch, buscar_compras_parecidas
):
    def nao_pode_chamar(cliente, inicio, fim):
        raise AssertionError("não devia ir ao PNCP")

    monkeypatch.setattr(ferramentas, "buscar_compras_do_periodo", nao_pode_chamar)
    amanha = date.today() + timedelta(days=1)

    resultado = perguntar(buscar_compras_parecidas, "losartana", fim=amanha)

    assert resultado == ferramentas.validar_periodo(ONTEM, amanha, hoje=date.today())
