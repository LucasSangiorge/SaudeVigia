"""Testes do limite de perguntas por dia (Python puro, sem API)."""

from datetime import date

from app.perguntas.limite import LimiteDiario

HOJE = date(2026, 12, 2)
AMANHA = date(2026, 12, 3)


def test_limite_bloqueia_a_pessoa_que_passou_do_limite():
    limite = LimiteDiario(por_pessoa=2, total=10)

    respostas = [limite.registrar("ip-a", HOJE) for _ in range(3)]

    assert respostas == [True, True, False]


def test_limite_de_uma_pessoa_nao_bloqueia_outra():
    limite = LimiteDiario(por_pessoa=1, total=10)
    limite.registrar("ip-a", HOJE)

    assert limite.registrar("ip-b", HOJE) is True


def test_limite_total_bloqueia_todo_mundo():
    limite = LimiteDiario(por_pessoa=5, total=2)
    limite.registrar("ip-a", HOJE)
    limite.registrar("ip-b", HOJE)

    assert limite.registrar("ip-c", HOJE) is False


def test_limite_zera_quando_o_dia_muda():
    limite = LimiteDiario(por_pessoa=1, total=10)
    limite.registrar("ip-a", HOJE)

    assert limite.registrar("ip-a", AMANHA) is True
