# Stack tecnológica

Esta página reúne, por camada, as tecnologias da aplicação funcional da S6 e o motivo de cada escolha.
As versões são as fixadas em `pyproject.toml`, `uv.lock`, `apps/web/package.json` e nos Dockerfiles
de `infra/`. A arquitetura está na [visão geral](index.md) e a execução em
[Como rodar](../contribuir/como-rodar.md) e em [Deploy, observabilidade e carga](../operacao/deploy-observabilidade-carga.md).

## Componentes da aplicação

| Componente | Tecnologia | Onde está | Por quê |
|---|---|---|---|
| **Interface** | Next.js 16, React 19, TypeScript 5, fonte Atkinson Hyperlegible, PWA (manifesto e service worker) | `apps/web` | Uma tela responsiva com envio de PDF ou foto, confirmação dos campos, cartões de decisão e pergunta em linguagem natural. A fonte foi escolhida pela legibilidade para baixa visão. |
| **API** | Python 3.12, FastAPI, Uvicorn, Pydantic | `apps/api` | Rotas `/extrair`, `/extrair-foto`, `/analisar` e `/perguntar`, mais `/saude`, `/ready` e `/metricas`. Os contratos Pydantic são compartilhados por todos os pacotes. |
| **Contratos** | Pydantic (contrato `Achado` v1.1, com 5 categorias e registro auditável) | `packages/contratos` | Um único formato de dados entre extração, motor, agentes, API e tela. Um teste do CI detecta divergência entre o Pydantic e os tipos TypeScript (#234). |
| **Extração (multimodal)** | pypdf para PDF com texto; Tesseract (português) e Poppler (`pdftoppm`) para foto e PDF digitalizado; opcional: VLM local `qwen2.5vl:3b` pelo Ollama | `packages/extracao` | Os campos lidos sempre passam pela confirmação da pessoa antes da análise. Nenhuma leitura de documento chama serviço externo. |
| **Motor de regras** | Python puro, com tabela tarifária ANEEL versionada em `dados/tarifas/` | `packages/motor` | Os níveis A (contas com a própria fatura) e B (comparação com a tabela oficial) são determinísticos: o veredito nunca depende de LLM. |
| **Pipeline RAG** | Corpus normativo curado (39 dispositivos conferidos), chunking por dispositivo, busca híbrida (vetorial e léxica) com filtro de vigência e de subgrupo | `packages/rag`, `dados/normas/` | Cada resposta cita ato, dispositivo e vigência; sem citação, o sistema se abstém. Detalhes em [RAG normativo](rag.md). |
| **Banco vetorial** | `IndiceHibrido`: índice vetorial próprio, com vetores L2-normalizados e persistência opcional em JSON (gravação atômica, invalidação por assinatura do corpus e do embedder). Embedder padrão `EmbedderHash`, determinístico e offline; modelo de embeddings em português opcional (`FA_RAG_EMBEDDER`) | `packages/rag/src/fa_rag/vector_store.py` | O parâmetro `arquivo_vetores` permite recarregar os vetores do disco. O Compose define `FA_RAG_ARQUIVO_VETORES` e monta o volume `vetores`. Ao reiniciar, a API reutiliza o arquivo se a assinatura conferir. A busca por similaridade consulta os vetores em memória. |
| **Integração com LLM** | Cliente **Ollama** local que implementa `ClienteLLM`, configurável por `FA_LLM_PROVEDOR=ollama` e `FA_LLM_MODELO`. O redator `RedatorCorpusOpenRouter` atende perguntas avulsas quando `FA_LLM_PROVEDOR=openrouter` é configurado. O CI também usa um cliente de teste determinístico. | `packages/agentes/src/fa_agentes/llm.py`, `openrouter.py` | O Ollama pode redigir a explicação da fatura a partir do achado do motor e das normas. Ao OpenRouter seguem apenas um trecho público e instruções fixas. O Auditor verifica o rascunho. A rejeição do rascunho permite usar as citações recuperadas. A indisponibilidade do serviço Ollama produz uma abstenção com os achados do motor. Decisões em [ADR-002](decisoes/adr-002-llm-local.md) e [ADR-003](decisoes/adr-003-modelo-produto.md). |
| **Workflow multiagente** | Orquestrador com quatro agentes: Pesquisador, Analista Normativo, Auditor e Comunicador | `packages/agentes` | O Auditor confere cada afirmação contra as citações; o Comunicador adapta o texto à persona. Tempo máximo e vagas limitadas por análise. Detalhes em [Agentes](agentes.md) e [Multimodal](multimodal.md). |
| **Logs e monitoramento** | Logging do Python com request-id (cabeçalho `X-Request-ID`), `/metricas` e `/metricas/processamento` (p95 por rota), `/ready` por capacidade | `apps/api` | Os logs registram tipo do erro, request-id e pilha, nunca a mensagem da exceção nem dados da fatura (#231). |
| **Tratamento de erros** | Barreira final no middleware (500 com corpo e request-id), status dos agentes (`concluido`, `tempo_esgotado`, `indisponivel`) na resposta, limites de corpo, de páginas e de concorrência | `apps/api` | Se os agentes falham ou demoram, a análise determinística é entregue com um aviso na tela; a falha da IA nunca derruba a resposta. |

## Implantação e qualidade

| Área | Tecnologia | Observação |
|---|---|---|
| **Contêineres** | Docker; `infra/Dockerfile.render` (web, API, Tesseract e Poppler num único serviço); `infra/docker-compose.yml` para rodar localmente | Imagem sem root (usuário `aplicacao`) e com `tini`. |
| **Hospedagem** | Render, plano gratuito, serviço único em [fatura-aberta.onrender.com](https://fatura-aberta.onrender.com/) | A interface chama a API pela mesma origem (`/api`). A instância hiberna após inatividade; a primeira requisição pode demorar. Segredos só no painel do Render. |
| **CI** | GitHub Actions: lint, tipos, testes unitários e de integração, segurança (`pip-audit`, `npm audit`, gitleaks), build dos contêineres, testes de ponta a ponta com Playwright (Chromium e WebKit) e um job no Windows | A integração por squash em `dev` exige revisão de CODEOWNERS e os checks `ci-verde` e `contratos-aprovacoes`. |
| **Testes** | pytest, Vitest, Playwright, axe-core (acessibilidade WCAG 2.2 AA) | Cinco cenários de ponta a ponta cobrem consumo, total, ICMS, parcela de 80 kWh e nível B (#45). |
| **Qualidade de código** | Ruff, mypy, ESLint, pre-commit | Um hook bloqueia PDF e imagens fora das pastas permitidas (fatura real nunca entra no Git). |
| **Gerenciadores** | uv (Python), npm com `package-lock.json` (web) | Instalação reproduzível com `uv sync` e `npm ci`. |
| **Documentação** | MkDocs Material, publicada no GitHub Pages | Este site. |

## Sistemas suportados

Linux, macOS e Windows para desenvolvimento e testes; Linux (contêineres) para a implantação. Ver
[Sistemas suportados](../operacao/sistemas-suportados.md).
