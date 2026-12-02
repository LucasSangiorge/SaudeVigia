"""Formato da entrada e da saída da rota POST /perguntar."""

from pydantic import BaseModel, ConfigDict, Field


class Pergunta(BaseModel):
    """O que o usuário manda."""

    model_config = ConfigDict(str_strip_whitespace=True)

    pergunta: str = Field(
        min_length=3,
        max_length=500,  # pergunta gigante gasta tokens à toa
        examples=["Teve compra de losartana entre 10 e 18/11/2026?"],
    )
    conversa_id: str | None = Field(
        default=None,
        max_length=64,
        description=(
            "Vem na primeira resposta. Mande de volta nas próximas perguntas "
            "para o assistente lembrar da conversa."
        ),
    )


class Resposta(BaseModel):
    """O que a API devolve."""

    resposta: str
    conversa_id: str
