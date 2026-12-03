# Roadmap — SaudeVigia

Organização: Jira (espaço SV, Scrum, sprints de 2 semanas). Uma branch e um Pull Request por tarefa, com CI verde antes do merge.

## Fase 1 — Infraestrutura (walking skeleton)

### Sprint 1 (10/11 a 23/11/2026): código versionado e protegido por CI
- [x] SV-1 Configurar Git no WSL e criar repositório no GitHub
- [x] SV-4 Criar esqueleto do projeto (venv, requirements, .gitignore, .env.example)
- [x] SV-5 Configurar Ruff com pyproject.toml e format on save
- [x] SV-6 Criar API mínima com rota /health e primeiro teste
- [x] SV-7 Criar pipeline de CI no GitHub Actions (Ruff + pytest)
- [x] SV-8 Proteger a branch main (PR obrigatório com CI verde)

### Sprint 2 (24/11 a 07/12/2026): ambiente em Docker e API no ar
- [x] SV-9 Configurar Docker Compose com PostgreSQL, settings e Alembic
- [x] SV-10 Criar Dockerfile da API e adicionar a API ao Docker Compose
- [x] SV-11 Configurar settings, conexão com o banco e Alembic (entregue junto com a SV-9)
- [x] SV-12 Rodar testes no container e validar build do Docker no CI
- [x] SV-13 Configurar deploy automático (CD) no Render com banco no Neon
- [x] SV-21 Usar 127.0.0.1 no DATABASE_URL do .env.example

### Sprint 3 (08/12 a 21/12/2026): coleta mínima para alimentar a IA
Objetivo: ter itens de saúde com preço real no banco, o suficiente para a Fase 2.
- [x] SV-14 Explorar a API de consulta do PNCP e documentar os endpoints.
- [x] SV-15 Adicionar Airflow ao Docker Compose
- [x] SV-16 Criar DAG que coleta compras de saúde do PNCP (com retries; absorve a SV-18)
- ~~SV-18 Configurar retries e analisar logs de uma falha proposital~~ (retries entram na SV-16)
- [x] SV-20 Documentar no README como subir o ambiente (entregue no README final da versão 1, em 03/12/2026)

**Pausado em 24/11/2026** (ver "Decisões tomadas"): a coleta continua funcionando, mas ainda não grava no banco. A DAG fica pausada no Airflow até a retomada.
- [ ] SV-17 Gravar os dados coletados no PostgreSQL
- [ ] Coletar os itens e os resultados (preço homologado) de cada compra de saúde
- [ ] SV-19 Testar o carregamento das DAGs no pytest e no CI

## Fase 2 — Camada de IA (foco atual)
Decisão de 18/11/2026: o projeto passa a focar em IA generativa. Em 24/11/2026, a ordem mudou: a camada de IA vem antes de gravar os dados, e os agentes consultam a API do PNCP diretamente.
Cada etapa começa pelo conceito, termina com teste (LLM falso: sem internet, sem chave, sem custo) e entra pelo mesmo fluxo de PR e CI.

- [x] SV-22 Padronizar a descrição das compras com LLM (LangChain + saída estruturada). O LLM classifica o `objetoCompra` em categoria, saúde humana (sim/não) e produtos citados, validado com Pydantic. A regra por palavra-chave acha os candidatos e o LLM confirma: ela deixava passar compras de "medicamentos veterinários".
- [x] SV-23 Agente de compras com tool calling e LangGraph: a ferramenta busca as compras de saúde do dia no PNCP.
- [x] SV-24 Segundo agente (valores, com as contas em Python), roteador entre os dois e memória da conversa (estado do LangGraph).
- [x] SV-25 RAG sobre as descrições das compras: embeddings do Gemini, vector store em memória e um terceiro agente (busca) que acha as compras pelo significado ("remédio para pressão" encontra "losartana") e cita o número PNCP de cada uma.
- [x] SV-26 Rota `POST /perguntar` na API, com limite de uso (a API está no ar e cada pergunta gasta a cota do Gemini), memória da conversa pelo `conversa_id` e resposta amigável (503) quando o LLM estiver fora do ar.
- [x] SV-27 Tela de chat para as perguntas, servida pela própria API na raiz do site (`/`).
- [x] SV-28 A ferramenta de compras confirma cada candidata com o LLM (classificação da SV-22) e descarta o que não é saúde humana, como "medicamentos veterinários". Se nada sobrar, devolve um aviso explícito em vez de uma lista vazia, que o LLM interpretava como falha e tentava de novo.
**Versão 1 de portfólio** (combinada em 01/12/2026): SV-24 → SV-25 (RAG) → SV-26 → SV-27 → README final (SV-20), vídeo e post. **Concluída em 03/12/2026.** Ela responde perguntas sobre compras públicas de saúde em BH com dados reais do PNCP. A comparação de preços entre órgãos precisa do preço por item e fica para a versão 2, junto com o resto da lista "Depois".

### Depois (sujeito a ajustes)
- Gravar os dados (SV-17) e trocar as ferramentas dos agentes para ler do banco.
- Comparação de preços: mínimo, médio e máximo por produto e por órgão, calculados com SQL/pandas (o LLM não faz conta).
- pgvector no PostgreSQL e RAG sobre os arquivos de edital, com respostas citando a fonte.
- Conjunto de avaliação (evals) com perguntas e respostas esperadas.
- Servidor MCP expondo as ferramentas.

### Fora do escopo
- Alertas automáticos e análise de fornecedores
- Coleta de outras cidades e modalidades além de pregão eletrônico em BH

### Decisões tomadas
- 19/11/2026: o agente usa **LangGraph** com tool calling (é o framework pedido nas vagas de IA generativa). O MeuAnalista já tem orquestração feita à mão; aqui o objetivo é aprender o framework.
- 19/11/2026: LLM **Gemini** (plano gratuito do Google AI Studio) via LangChain; trocar de modelo muda só `ia/comum/llm.py`. No plano gratuito o Google pode usar os textos enviados, então só vão dados públicos do PNCP.
- 24/11/2026: a SV-22 classifica a compra em vez de extrair princípio ativo e dosagem, porque o `objetoCompra` descreve a compra inteira ("aquisição de medicamentos para a secretaria"). Princípio ativo e dosagem ficam para quando os itens forem coletados.
- 24/11/2026: a camada de IA vem antes de gravar os dados; a coleta no banco (SV-17) e a DAG ficam pausadas. Uma tela de chat simples volta ao escopo, para usar o agente.
- 25/11/2026: os testes espelham a estrutura do código (`tests/app`, `tests/dados`, `tests/ia/...`), com `--import-mode=importlib` no pytest e dublês compartilhados no `conftest.py`.
- 26/11/2026: o resultado de uma ferramenta é lido pelo LLM, então precisa ser explícito: lista vazia e falhas viram texto (avisos), nunca um vazio ambíguo.
- 26/11/2026: o SaudeVigia não guarda nem mostra nomes de servidores nem CPF de fornecedor pessoa física (LGPD vale também para dado público). "Fora do padrão" descreve o dado, não acusa ninguém.
- 01/12/2026: um grafo só para todos os agentes (`montar_agente`); cada agente muda apenas as ferramentas e as instruções.
- 01/12/2026: o roteador não responde: classifica a pergunta com saída estruturada (`Literal["compras", "valores", "busca"]`), porque a resposta dele vai para o código, que escolhe o caminho no grafo. Custa uma chamada a mais ao LLM por pergunta.
- 02/12/2026: embeddings com o `gemini-embedding-001` (modelo estável, pela API, sem instalar nada no Render). Os vetores ficam no `InMemoryVectorStore` do LangChain (usa numpy), montado a cada pergunta com as compras do período; pgvector fica para quando as compras forem gravadas no banco.
- 02/12/2026: sem divisão em trechos (chunking): cada compra é um documento curto. Ela entra quando houver editais (textos longos).
- 02/12/2026: limite de 3 perguntas por pessoa (IP) e 10 no total por dia, contado na memória da API. O IP vem do `X-Forwarded-For` (o Render é um proxy) e pode ser falsificado, por isso também existe o limite total. Com vários servidores, a contagem iria para o banco ou Redis.
- 02/12/2026: na versão 1, a memória da API continua no `InMemorySaver` (a conversa some se a API reiniciar); o checkpointer no PostgreSQL e a resposta em streaming ficam para depois. O cliente do Gemini já tenta de novo sozinho: ficou com 2 tentativas e 60 s de tempo máximo, e qualquer falha vira um aviso amigável em vez de erro 500.
- 02/12/2026: a tela de chat (SV-27) é HTML, CSS e JavaScript puros em `app/static`, servidos pela própria API: um endereço só no Render, sem build e sem CORS. React fica para um projeto com mais telas.
- 02/12/2026: as configurações (`settings`) são importadas só ao criar o LLM e os embeddings, para a API e os testes rodarem sem `.env` (o CI não tem o arquivo).
- 02/12/2026: o RAG indexa todas as compras do período, sem filtro por palavra-chave: filtrar antes faria "losartana" nunca ser encontrada. A busca sempre devolve as 5 mais parecidas, mesmo sem relação; quem confere se respondem a pergunta é o LLM, orientado a ignorar as que não combinam e a citar o número PNCP.
- 01/12/2026: memória com `InMemorySaver` no terminal e nos testes (some ao reiniciar); na API, checkpointer no PostgreSQL. O LLM não lembra de nada: o sistema reenvia o histórico a cada pergunta, então conversa longa custa mais tokens.

### Decisões em aberto
- Modelo de embedding: o do Gemini, por API, ou um local e gratuito (ex.: sentence-transformers multilíngue). O PC tem 4 núcleos e 16 GB.
- Onde o Airflow roda quando a coleta voltar: no notebook gravando no Neon, ou num servidor na nuvem.
- Imagem do banco com pgvector (a imagem `postgres` oficial não traz a extensão).
- O que significa `valorTotalEstimado = 0.0` no PNCP? Em 18/11/2026 foram 7 de 19 compras, sem relação com registro de preços nem orçamento sigiloso. Premissa atual: valor não informado, fora das contas.
- O roteador só lê a última mensagem. Uma pergunta de seguimento como "e no dia 19?" não diz se é sobre compras ou valores e pode ir para o agente errado. Opções: mandar as últimas mensagens para o roteador ou responder pelo último agente usado.
