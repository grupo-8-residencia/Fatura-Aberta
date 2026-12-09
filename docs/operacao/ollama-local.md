# Demonstração local com Ollama

Use o commit integrado em `dev` e a fatura sintética de [demonstração](../assets/demo-s5/fatura-sintetica-demo.pdf). A pergunta sobre a fatura percorre o motor, a busca normativa, o Ollama local e a auditoria. A interface também aceita foto, com extração pelo modelo de visão e confirmação dos campos pelo usuário.

```mermaid
flowchart LR
    U[Interface web] --> A[API]
    A --> E[Extração de PDF ou foto]
    E --> U
    A --> M[Motor de conferência]
    M --> P[Pesquisador RAG]
    C[Corpus de normas públicas] --> V[(Índice vetorial persistente)]
    P <--> V
    P --> N[Analista]
    N <--> O[Ollama local]
    N --> D[Auditor]
    D --> B[Comunicador]
    B --> U
    A -. requisição .-> L[Logs JSON]
    P -. consulta .-> L
    N -. modelo e latência .-> L
    D -. resultado .-> L
```

A API usa Python 3.12 e FastAPI. A interface usa Next.js, React e TypeScript. O RAG indexa o corpus versionado, combina busca lexical e similaridade vetorial e guarda os vetores em JSON. O motor calcula a conferência e o Auditor decide se a fundamentação gerada pode aparecer na resposta.

## Preparar os modelos

O Compose já lê fotos e PDFs digitalizados com Tesseract. Para demonstrar os modelos locais de texto e visão juntos, inicie o serviço Ollama no computador e prepare os dois modelos. O modelo textual fundamenta a pergunta sobre a fatura. O modelo de visão transcreve os campos para revisão.

```bash
ollama pull qwen2.5:3b
ollama pull qwen2.5vl:3b
ollama list
```

### Com Docker Compose

Para combinar OCR em português com geração local, basta instalar `qwen2.5:3b` e definir `FA_LLM_PROVEDOR=ollama` no `.env`. Nesse perfil, o Tesseract lê os documentos e o Qwen redige a fundamentação. O teste de foto e PDF digitalizado pode ser repetido na raiz com `FA_API_BASE_URL=http://127.0.0.1:3000/api uv run python scripts/smoke_api_container.py --ocr`.

Na raiz, usando Docker com Compose v2, configure o arquivo local `.env` com estes valores. O Ollama do host precisa aceitar conexões da rede do contêiner pelo endereço `http://host.docker.internal:11434`. Para executar o serviço de visão em um contêiner privado, consulte o [guia de operação](deploy-observabilidade-carga.md#leitor-de-imagens-e-pdf-digitalizado).

```dotenv
FA_LLM_PROVEDOR=ollama
FA_LLM_MODELO=qwen2.5:3b
FA_LEITOR_IMAGEM=ollama
FA_VLM_MODELO=qwen2.5vl:3b
FA_PRONTIDAO_EXIGE_VISAO=1
```

```bash
docker compose up --build --wait
curl -fsS http://127.0.0.1:3000/api/ready
docker compose logs -f api
```

Abra <http://127.0.0.1:3000>. A resposta de prontidão deve mostrar `tarifas`, `corpus`, `foto` e `pdf_digitalizado` com valor `true`. No Compose, o Poppler já vem instalado, o OCR do PDF está ativo e o volume `vetores` guarda o índice entre reinícios. Para encerrar os serviços e conservar o volume, use `docker compose down`.

### Sem Docker

Instale uv, Node.js 24 e Poppler com o executável `pdftoppm` no PATH. Com o Ollama já em execução, abra dois terminais na raiz do repositório. No primeiro, inicie a API com o índice persistente e a leitura de PDF digitalizado. Os comandos a seguir usam a sintaxe de shell do Linux e do macOS.

```bash
uv sync --all-packages --locked
FA_LLM_PROVEDOR=ollama FA_LLM_MODELO=qwen2.5:3b \
  FA_LEITOR_IMAGEM=ollama FA_VLM_MODELO=qwen2.5vl:3b \
  FA_OCR_PDF=1 FA_PRONTIDAO_EXIGE_VISAO=1 \
  FA_RAG_ARQUIVO_VETORES=.cache/fatura-aberta/vetores.json \
  uv run uvicorn fa_api.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

No segundo, prepare e sirva a versão de produção da interface. O navegador acessa `/api` na porta 3000. O servidor web encaminha a chamada à API em `127.0.0.1:8000`.

```bash
cd apps/web
npm ci
npm run build
HOSTNAME=127.0.0.1 PORT=3000 npm run start
```

Confirme as quatro capacidades em <http://127.0.0.1:3000/api/ready>. Se `pdf_digitalizado` estiver desativado, confira se `pdftoppm` está disponível no terminal da API. Se `foto` estiver desativado, confira o serviço e o modelo de visão com `ollama list`. No Windows, defina as variáveis no terminal do processo com `$env:NOME = 'valor'`.

## Apresentar a jornada

1. Envie o PDF sintético e confirme as leituras de 1.000 e 1.120 kWh. Pergunte “Como o consumo desta fatura deve ser ajustado se o intervalo entre leituras passar de 33 dias?”.
2. Mostre a diferença de 120 kWh calculada pelo motor, a fundamentação normativa e a citação exibida na interface. Na resposta da API, confira `modo=fatura` e `origem=analista_auditado`.
3. Copie o cabeçalho `X-Request-ID` do `POST /perguntar`. Nos logs da API, filtre pelo identificador e mostre a consulta ao RAG, os agentes, a chamada concluída ao Ollama com `do_cache=false` e a origem da resposta. A origem `pesquisador_extrativo` identifica a resposta do Pesquisador com as referências recuperadas.
4. Abra o registro de um cartão para mostrar a regra e o cálculo. Use **Baixar relatório** para exportar. Em **Mais ações → Editar dados**, carregue a foto sintética `dados/benchmark/sinteticas/fotos/foto-01.jpg`. Confira os campos lidos e complete os que a tela indicar.
5. Reinicie apenas a API com `docker compose restart api` ou reinicie o processo nativo com o mesmo comando. Acesse `/api/ready` e repita a pergunta. Procure `evento=rag.indice.disponivel origem_indice=recarregado` no log da API e confira o novo identificador de requisição. Consulte `/api/metricas/processamento` para o p95 por rota e `/api/metricas` para os tempos por etapa e agente.

### Conferir as falhas recuperáveis

| Situação | Resposta esperada |
|---|---|
| O Auditor rejeita o rascunho ou só a chamada ao LLM esgota seu prazo, ainda com tempo para concluir o fluxo | O Pesquisador pode entregar a resposta extrativa com referências. Confira a origem e o rastro. |
| O Ollama textual está fora do ar | A pergunta retorna `origem=llm_indisponivel`, `abstencao=true` e citações vazias. Os achados do motor para a fatura continuam disponíveis. |
| A fila ou a execução dos agentes excede o prazo total | A pergunta retorna `agentes_tempo_esgotado` com aviso. A análise devolve os achados determinísticos com o status dos agentes. |
| O serviço do modelo de visão está fora do ar no perfil `FA_LEITOR_IMAGEM=ollama` | A leitura de foto retorna HTTP 503. A pessoa pode enviar um PDF com texto ou digitar os dados. |

## Repetir o smoke automatizado

Com a aplicação em execução, rode na pasta `apps/web`:

```bash
npm ci
npx playwright install chromium
FA_E2E_OLLAMA=1 npm run test:e2e -- --project=chromium e2e/ollama.spec.ts
```

No PowerShell, defina `$env:FA_E2E_OLLAMA = '1'` antes do mesmo comando. Configure `PLAYWRIGHT_BASE_URL` se a interface estiver em outra porta. O teste imprime o identificador da pergunta, que permite conferir a chamada real ao modelo nos logs da API.
