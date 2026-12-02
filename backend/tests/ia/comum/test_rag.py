"""Testes do RAG com embeddings falsos: sem modelo, sem internet e sem custo."""

from ia.comum.rag import buscar_parecidas, compra_para_documento, montar_indice


def test_compra_para_documento_separa_texto_e_etiqueta(compra):
    documento = compra_para_documento(compra("Aquisição de losartana"))

    assert documento.page_content == "Aquisição de losartana"
    assert documento.metadata == {
        "orgao": "PREFEITURA DE BELO HORIZONTE",
        "valor_estimado": 10_000.0,
        "publicada_em": "2026-11-18",
        "numero_pncp": "18715383000140-1-000001/2026",
    }


def test_compra_para_documento_nao_guarda_nome_de_servidor(compra):
    documento = compra_para_documento(compra("Aquisição de losartana"))

    assert "Nome de um servidor" not in str(documento)


def test_buscar_parecidas_traz_primeiro_a_compra_de_mesmo_assunto(
    compra, embeddings_falso
):
    compras = [
        compra("Aquisição de papel a4 para escritório"),
        compra("Aquisição de losartana para hipertensão"),
        compra("Aquisição de arroz e feijão para merenda"),
    ]
    indice = montar_indice(compras, embeddings_falso)

    resultado = buscar_parecidas(indice, "remédio para pressão", k=2)

    assert len(resultado) == 2
    assert resultado[0].page_content == "Aquisição de losartana para hipertensão"
