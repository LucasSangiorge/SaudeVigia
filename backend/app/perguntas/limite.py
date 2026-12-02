"""Limite de perguntas por dia: protege a cota grátis do Gemini.

A API está no ar, e cada pergunta gasta várias chamadas ao LLM (roteador,
agente e, nas compras, uma por candidata). Sem limite, qualquer pessoa
esgota a cota do dia em minutos.
"""

from collections import Counter
from datetime import date
from threading import Lock


class LimiteDiario:
    """Conta as perguntas do dia por pessoa e no total.

    Fica na memória: zera quando a API reinicia ou quando o dia muda.
    Para uma API com vários servidores, a contagem iria para o banco ou Redis.
    """

    def __init__(self, por_pessoa: int, total: int):
        self.por_pessoa = por_pessoa
        self.total = total
        self._dia: date | None = None
        self._contagem: Counter[str] = Counter()
        # Rotas síncronas rodam em várias threads ao mesmo tempo: o Lock evita
        # que duas perguntas simultâneas leiam a mesma contagem
        self._trava = Lock()

    def registrar(self, pessoa: str, hoje: date) -> bool:
        """Conta mais uma pergunta e devolve True; ou False se passou do limite."""
        with self._trava:
            if hoje != self._dia:
                self._dia = hoje
                self._contagem.clear()
            if (
                self._contagem[pessoa] >= self.por_pessoa
                or self._contagem.total() >= self.total
            ):
                return False
            self._contagem[pessoa] += 1
            return True
