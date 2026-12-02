"""Testes da similaridade com vetores pequenos, feitos à mão: sem modelo e sem custo."""

import pytest

from ia.comum.embeddings import similaridade


def test_vetores_na_mesma_direcao_tem_nota_1():
    assert similaridade([1, 2], [1, 2]) == pytest.approx(1)


def test_o_tamanho_nao_importa_so_a_direcao():
    assert similaridade([1, 2], [2, 4]) == pytest.approx(1)


def test_vetores_sem_relacao_tem_nota_0():
    assert similaridade([1, 0], [0, 1]) == pytest.approx(0)


def test_vetores_opostos_tem_nota_menos_1():
    assert similaridade([1, 2], [-1, -2]) == pytest.approx(-1)


def test_vetores_de_tamanhos_diferentes_dao_erro():
    with pytest.raises(ValueError):
        similaridade([1, 2, 3], [1, 2])
