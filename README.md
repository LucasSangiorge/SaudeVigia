# SaudeVigia

Assistente de IA que responde perguntas sobre compras públicas de saúde em Belo Horizonte, com dados reais do PNCP (Portal Nacional de Contratações Públicas).

**Site:** https://saudevigia.onrender.com (a primeira abertura do dia pode levar até um minuto: o plano grátis do Render desliga a API quando ninguém usa)

Exemplos de perguntas:

- "Quais compras de medicamentos foram publicadas ontem?"
- "Quanto foi gasto em compras de saúde na última semana?"
- "Houve compra de remédio para pressão este mês?" (encontra "losartana", mesmo sem nenhuma palavra em comum)

## Como funciona

```mermaid
flowchart LR
    P[Pergunta] --> R{Roteador}
    R -->|o que foi comprado| C[Agente de compras]
    R -->|quanto foi gasto| V[Agente de valores]
    R -->|houve compra de X?| B[Agente de busca - RAG]
    C --> PNCP[(API do PNCP)]
    V --> PNCP
    B --> PNCP
    C --> Resp[Resposta]
    V --> Resp
    B --> Resp
```

1. **Roteador**: o LLM não responde a pergunta, só a classifica (saída estruturada com Pydantic, `Literal["compras", "valores", "busca"]`). O grafo do LangGraph usa essa classificação para escolher o agente.
2. **Agentes com tool calling**: cada agente tem as próprias ferramentas e instruções sobre um grafo comum. O LLM pede a ferramenta, o código executa e devolve o resultado para ele ler.
   - **Compras**: busca os pregões do dia no PNCP, separa os candidatos por palavra-chave e confirma cada um com o LLM. A palavra-chave sozinha deixava passar "medicamentos veterinários".
   - **Valores**: total, mínimo, mediana e máximo do valor estimado, calculados em **Python**. O LLM escolhe a conta e explica o resultado, mas não faz conta.
   - **Busca (RAG)**: transforma a descrição de cada compra em vetor (embeddings do Gemini) e devolve as 5 mais parecidas com a pergunta, citando o número PNCP de cada uma.
3. **Memória da conversa**: o estado do LangGraph guarda o histórico por `conversa_id`, então dá para fazer perguntas de seguimento.

## Stack

Python 3.14 · FastAPI · LangChain · LangGraph · Gemini (LLM e embeddings) · Pydantic · SQLAlchemy · Alembic · PostgreSQL · Airflow · Docker Compose · GitHub Actions · Pytest · Ruff · Render + Neon

## Decisões de projeto

As decisões completas, com data e motivo, estão em [docs/ROADMAP.md](docs/ROADMAP.md). As principais:

- **O LLM não calcula.** Contas feitas por LLM podem sair erradas sem aviso, então os números saem de funções Python testadas.
- **Ferramenta nunca devolve um vazio ambíguo.** Lista vazia e falha viram avisos em texto ("Nenhuma compra de saúde humana foi publicada nesse dia"). Antes disso, o LLM interpretava a lista vazia como erro e chamava a ferramenta de novo.
- **Proteção da cota.** O Gemini grátis tem poucas chamadas por dia, e cada pergunta gasta várias. A rota `POST /perguntar` limita a 3 perguntas por pessoa e 10 no total por dia, e quando o Gemini cai responde com um aviso (503) em vez de um erro 500.
- **RAG sem filtro prévio.** Todas as compras do período são indexadas: filtrar por palavra-chave antes faria "losartana" nunca aparecer numa busca por "remédio para pressão".
- **Vector store em memória na versão 1.** O pgvector entra quando as compras forem gravadas no banco.
- **Dados públicos com cuidado.** O projeto não guarda nem mostra nomes de servidores nem CPF de fornecedor pessoa física. Um valor "fora do padrão" descreve o dado, não acusa ninguém. Compras com valor estimado igual a 0,0 são tratadas como "não informado" e ficam fora das contas.

## Testes e qualidade

- **70 testes** com pytest, organizados no mesmo desenho do código (`tests/app`, `tests/dados`, `tests/ia/...`).
- Os testes da camada de IA usam um **LLM falso e embeddings falsos**: rodam sem internet, sem chave e sem custo, e testam o fluxo (roteamento, chamada de ferramenta, avisos de falha), não o texto do modelo.
- **CI no GitHub Actions** em todo Pull Request: Ruff (lint e formatação), pytest, testes dentro da imagem Docker e um teste de fumaça que sobe API e banco com o Compose e chama o `/health`.
- A `main` é protegida: só recebe código por Pull Request com o CI verde. Cada merge publica a versão nova no Render.
- Tarefas organizadas no Jira (espaço SV), com uma branch e um Pull Request por tarefa.

## Estrutura

```
SaudeVigia/
├── backend/
│   ├── app/            # API FastAPI: rota /perguntar, limite de uso, tela de chat (static/)
│   ├── ia/             # LLM, embeddings, RAG, roteador e os três agentes (compras, valores, busca)
│   ├── dados/          # cliente da API do PNCP
│   ├── dags/           # DAG do Airflow para a coleta diária
│   ├── migrations/     # Alembic
│   └── tests/          # espelha app/, dados/ e ia/
├── docs/               # roadmap, arquitetura e notas sobre a API do PNCP
├── .github/workflows/  # CI
└── compose.yaml        # PostgreSQL, API e Airflow
```

## Rodando localmente

Pré-requisitos: Python 3.14, Docker Desktop aberto e uma chave grátis do Gemini (aistudio.google.com > Get API key, sem ativar cobrança).

Primeira vez (Git Bash no Windows):

```bash
cd backend
python -m venv .venv
source .venv/Scripts/activate   # no Linux/macOS: source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env            # troque a senha do banco e preencha GOOGLE_API_KEY
```

Rotina do dia (a partir da pasta `backend/`):

```bash
docker compose up -d db         # sobe só o PostgreSQL
alembic upgrade head            # aplica as migrations pendentes
uvicorn app.main:app --reload   # chat em http://127.0.0.1:8000 e docs em /docs
pytest                          # testes (não precisam da chave do Gemini)
ruff check . && ruff format .   # lint e formatação
docker compose down             # desliga tudo (os dados do banco ficam salvos)
```

Para conversar com o assistente pelo terminal, vendo cada ferramenta que o agente chama:

```bash
python -m ia.perguntar          # "sair" encerra
```

Para rodar a API dentro do Docker, do jeito que vai para produção:

```bash
docker compose up -d --build    # monta a imagem da API e sobe API + banco
docker compose logs -f api      # acompanha os logs (Ctrl+C para sair)
```

A API do contêiner e o `uvicorn` do venv usam a mesma porta 8000: rode um de cada vez.

Para rodar os testes dentro da imagem (o mesmo que o CI faz), a partir da raiz:

```bash
docker build --target dev -t saudevigia-api:dev backend
docker run --rm saudevigia-api:dev
```

## Deploy (produção)

A API roda no **Render** (imagem `prod` do `backend/Dockerfile`) e o banco no **Neon** (PostgreSQL gerenciado), os dois na região US East (Virgínia). Cada merge na `main` publica a versão nova; ao ligar, o contêiner roda `alembic upgrade head` antes de subir a API.

As credenciais ficam só nas *Environment Variables* do Render, nunca no Git:

| Variável | Valor |
|---|---|
| `APP_ENV` | `production` |
| `POSTGRES_USER` | usuário do Neon (ex.: `neondb_owner`) |
| `POSTGRES_PASSWORD` | senha do Neon |
| `POSTGRES_DB` | banco do Neon (ex.: `neondb`) |
| `DB_HOST` | host do Neon (ex.: `ep-xxxx.us-east-1.aws.neon.tech`) |
| `DB_PORT` | `5432` |
| `DB_SSLMODE` | `require` |
| `GOOGLE_API_KEY` | chave do Gemini |

## Limitações conhecidas

- Cobre só pregões eletrônicos de Belo Horizonte, consultados direto na API do PNCP a cada pergunta (até 31 dias por consulta).
- A memória da conversa e o limite de uso ficam na memória da API: zeram quando ela reinicia.
- O roteador lê só a última mensagem. Uma pergunta de seguimento como "e no dia 19?" pode ir para o agente errado.
- A coleta diária pelo Airflow funciona, mas ainda não grava no banco: está pausada até a versão 2.

## Próximos passos

- Gravar as compras no PostgreSQL e trocar as ferramentas dos agentes para ler do banco.
- Coletar os itens de cada compra e comparar preços entre órgãos (mínimo, médio e máximo por produto).
- pgvector no PostgreSQL e RAG sobre os editais, com respostas citando a fonte.
- Conjunto de avaliação (evals) com perguntas reais e respostas esperadas.
- Servidor MCP expondo as ferramentas.
