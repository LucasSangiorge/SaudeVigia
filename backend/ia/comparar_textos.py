"""Compara pares de textos pelo significado, com modelo de embedding real.

Uso (dentro da pasta backend, com o venv ativado):
    python -m ia.comparar_textos

Gera os vetores de todos os textos numa chamada só (economiza a cota)
e mostra a nota de similaridade de cada par. Edite PARES para testar outros
"""

from ia.comum.embeddings import criar_embeddings, similaridade

PARES = [
    ("losartana potássica 50 mg", "remédio para pressão alta"),
    ("losartana potássica 50 mg", "papel A4 para escritório"),
    ("o Cruzeiro fez dois gols", "o time de futebol venceu"),
    ("o Cruzeiro fez dois gols", "o time de basquete venceu"),
    ("comprei manga e banana na feira", "frutas"),
    ("a manga da camisa rasgou", "frutas"),
]

if __name__ == "__main__":
    textos = [texto for par in PARES for texto in par]
    vetores = criar_embeddings().embed_documents(textos)
    print(f"Cada texto virou um vetor com {len(vetores[0])} números.")
    print(f"Os 5 primeiros do primeiro texto: {vetores[0][:5]} \n")

    for i, (texto_a, texto_b) in enumerate(PARES):
        nota = similaridade(vetores[2 * i], vetores[2 * i + 1])
        print(f"{nota:.3f} {texto_a!r} x {texto_b!r}")
