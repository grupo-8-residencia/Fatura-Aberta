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

## Subir com Docker Compose

O modelo textual `qwen2.5:3b` é o perfil validado para a demonstração e o
smoke de fundamentação abaixo. Para testar latência com um modelo menor, use
`qwen2.5:1.5b` e siga o [benchmark em CPU e GPU](../avaliacao/relatorio-s6-latencia-agentes.md).

1. Instale Docker com Compose v2 e inicie o Ollama no host. Prepare os modelos com `ollama pull qwen2.5:3b` e, para a foto, `ollama pull qwen2.5vl:3b`. Confira os modelos com `ollama list`.
2. Configure `FA_LLM_PROVEDOR=ollama`, `FA_LLM_MODELO=qwen2.5:3b`, `FA_VLM_MODELO=qwen2.5vl:3b` e, se necessário, os limites de tempo de [`.env.example`](https://github.com/grupo-8-residencia/Fatura-Aberta/blob/dev/.env.example). No Compose, o endereço padrão é `http://host.docker.internal:11434`. O serviço Ollama precisa aceitar conexões a partir da rede do contêiner.
3. Na raiz, execute `docker compose up --build -d`. Abra <http://127.0.0.1:3000>. Veja a prontidão em <http://127.0.0.1:8000/ready> e acompanhe os eventos com `docker compose logs -f api`.

O Compose mantém `vetores.json` no volume `vetores`. Em uma instalação nativa, configure `FA_RAG_ARQUIVO_VETORES=.cache/fatura-aberta/vetores.json` em um diretório gravável pelo processo da API. Neste perfil, prepare o workspace com `uv sync --all-packages --locked` e suba a API com `uv run uvicorn fa_api.main:app --no-access-log`. Em `apps/web`, com Node 24, execute `npm ci` e `npm run dev`. Para PDFs digitalizados no perfil nativo, instale `pdftoppm` e habilite `FA_OCR_PDF=1`.

Para instalar em um host da equipe, siga o [guia de implantação com HTTPS](deploy-observabilidade-carga.md). Configure o acesso privado da API ao Ollama e mantenha o volume do índice em disco gravável. Deixe o arquivo de configuração local fora do Git.

## Apresentar a jornada

1. Envie o PDF sintético e confirme as leituras de 1.000 e 1.120 kWh. Pergunte “Como o consumo desta fatura deve ser ajustado se o intervalo entre leituras passar de 33 dias?”.
2. Mostre a diferença de 120 kWh calculada pelo motor, a fundamentação normativa e a citação exibida na interface. Na resposta da API, confira `modo=fatura` e `origem=analista_auditado`.
3. Copie o cabeçalho `X-Request-ID` do `POST /perguntar`. Nos logs da API, filtre pelo identificador e mostre a consulta ao RAG, os agentes, a chamada concluída ao Ollama com `do_cache=false` e a origem da resposta. Se o serviço cair ou se o Auditor rejeitar o texto, registre a mensagem e a origem exibida. As origens `pesquisador_extrativo` e `abstencao` identificam resultados sem fundamentação redigida e aprovada pelo modelo.
4. Reinicie apenas a API com `docker compose restart api` e repita a pergunta. Confira o evento de recarga dos vetores e a nova recuperação de norma.

## Repetir o smoke automatizado

Em `apps/web`, com a aplicação em execução e o Chromium do Playwright instalado, rode:

```bash
FA_E2E_OLLAMA=1 npm run test:e2e -- --project=chromium e2e/ollama.spec.ts
```

No PowerShell, defina `$env:FA_E2E_OLLAMA = '1'` antes do mesmo comando. Configure `PLAYWRIGHT_BASE_URL` se a interface estiver em outra porta. O teste imprime o identificador da pergunta, que permite conferir a chamada real ao modelo nos logs da API.
