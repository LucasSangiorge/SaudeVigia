"""Testes do RAG com embeddings falsos: sem modelo, sem internet e sem custo."""

from langchain_core.embeddings import Embeddings

from ia.comum.rag import buscar_parecidas, compra_para_documento, montar_indice

# Cada posição do vetor falso conta as palavras de um assunto
ASSUNTOS = [
    {"losartana", "pressão", "hipertensão"},
    {"papel", "a4", "escritório"},
    {"arroz", "feijão", "merenda"},
]


class EmbeddingsFalso(Embeddings):
    """Vetor de 3 números: quantas palavras de cada assunto o texto tem."""

    def embed_query(self, text: str) -> list[float]:
        palavras = text.lower().split()
        # o 0.1 evita vetor só de zeros, que não tem direção
        return [sum(p in assunto for p in palavras) + 0.1 for assunto in ASSUNTOS]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self.embed_query(texto) for texto in texts]


def compra(objeto: str) -> dict:
    """Compra no formato do PNCP, com os campos usados no Document."""
    return {
        "objetoCompra": objeto,
        "orgaoEntidade": {"razaoSocial": "PREFEITURA DE BELO HORIZONTE"},
        "valorTotalEstimado": 10_000.0,
        "dataPublicacaoPncp": "2026-11-18T04:00:23",
        "numeroControlePNCP": "18715383000140-1-000001/2026",
        "usuarioNome": "Nome de um servidor",
    }


def test_compra_para_documento_separa_texto_e_etiqueta():
    documento = compra_para_documento(compra("Aquisição de losartana"))

    assert documento.page_content == "Aquisição de losartana"
    assert documento.metadata == {
        "orgao": "PREFEITURA DE BELO HORIZONTE",
        "valor_estimado": 10_000.0,
        "publicada_em": "2026-11-18",
        "numero_pncp": "18715383000140-1-000001/2026",
    }


def test_compra_para_documento_nao_guarda_nome_de_servidor():
    documento = compra_para_documento(compra("Aquisição de losartana"))

    assert "Nome de um servidor" not in str(documento)


def test_buscar_parecidas_traz_primeiro_a_compra_de_mesmo_assunto():
    compras = [
        compra("Aquisição de papel a4 para escritório"),
        compra("Aquisição de losartana para hipertensão"),
        compra("Aquisição de arroz e feijão para merenda"),
    ]
    indice = montar_indice(compras, EmbeddingsFalso())

    resultado = buscar_parecidas(indice, "remédio para pressão", k=2)

    assert len(resultado) == 2
    assert resultado[0].page_content == "Aquisição de losartana para hipertensão"
