# Fatura Aberta

[![CI](https://github.com/grupo-8-residencia/Fatura-Aberta/actions/workflows/ci.yml/badge.svg)](https://github.com/grupo-8-residencia/Fatura-Aberta/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

Verificador **aberto e auditável** de faturas de energia elétrica residencial (grupo B1) da Neoenergia Brasília (DF). O usuário envia o PDF da fatura ou digita os dados (a leitura de foto foi medida só com fotos sintéticas) e recebe um cartão de decisão que mostra, item por item, se a cobrança confere com as regras e tarifas vigentes, com a citação exata da norma (ato, artigo ou inciso, vigência).

📖 **Documentação:** <https://grupo-8-residencia.github.io/Fatura-Aberta/>

## Níveis de evidência

| Nível | O que é | Emitido |
|---|---|---|
| **A** | Checagem determinística com dados da própria fatura (leituras, somas, linhas, ICMS com a alíquota impressa, parcela até 80 kWh) | Automaticamente |
| **B** | Divergência contra a tabela oficial ANEEL versionada. Sai sempre como "difere da tabela oficial consultada", com fonte e data | Com fonte e data da tabela |
| **C** | Indício que não dá para confirmar; vira pedido de esclarecimento à distribuidora | Como pedido de esclarecimento |

Nenhum nível diz "ilegal" nem estima restituição. O encaminhamento é para o Procon-DF ou a Defensoria.

## Como rodar

Requisitos: [uv](https://docs.astral.sh/uv/) e, opcionalmente, Docker.

```bash
uv sync                      # instala o workspace (Python 3.12)
uv run pytest                # testes
uv run pre-commit install    # ativa os hooks (ruff, gitleaks, bloqueio de binários)
uv run mkdocs serve          # documentação em http://127.0.0.1:8000/Fatura-Aberta/
docker compose up --build  # app em http://127.0.0.1:3000
```

Consulte o [guia de operação](docs/operacao/deploy-observabilidade-carga.md) para habilitar a leitura de imagens, configurar HTTPS, ajustar os prazos dos agentes e verificar uma entrega.

Para publicar no Render, use OpenRouter gratuito para perguntas avulsas e Tesseract para OCR. Configure a chave de servidor seguindo o [guia de produção](docs/operacao/deploy-observabilidade-carga.md#ativar-openrouter-gratuito-no-render).

Para testar com um modelo local, siga o [roteiro com Ollama](docs/operacao/ollama-local.md).

## Estrutura

```text
packages/   contratos, rag, motor, extracao, agentes
apps/       API FastAPI e aplicativo web instalável em Next.js
avaliacao/  harness B1 a B5
dados/      sintéticos e anonimizados apenas
docs/       site MkDocs Material
infra/      Dockerfile e docker-compose
planejamento/  sprints.yaml e issues.yaml (fonte da verdade do backlog)
scripts/    automação (GitHub, geração de páginas, hooks)
```

## Privacidade

> **Fatura real nunca entra no Git.** Ela contém nome, endereço e número da instalação. No repositório só entram faturas sintéticas ou anonimizadas.

Um hook de pre-commit bloqueia PDF e imagens fora de `docs/assets/` e de `dados/benchmark/sinteticas/` (o CI repete a checagem em todo PR), e o gitleaks procura segredos em todo commit e PR. Nunca commite `.env`: use o `.env.example`.

## Contribuir

Acompanhe o trabalho no [quadro e roadmap](https://github.com/orgs/grupo-8-residencia/projects/1). Leia o [CONTRIBUTING.md](CONTRIBUTING.md). Em resumo (gitflow): branch `tipo/numero-da-issue-descricao` criada a partir da `dev`, Conventional Commits em português, PR pequeno para a `dev` que fecha a issue, revisão do par da frente. A `main` só recebe releases da `dev`.

## Licença

Distribuído sob a licença **MIT** (`Copyright (c) 2026 Fatura Aberta Contributors`). Veja o arquivo [LICENSE](LICENSE) para o texto integral.

- As bibliotecas e pacotes de terceiros declarados em `uv.lock` e `apps/web/package-lock.json` permanecem regidos por suas respectivas licenças originais de código aberto.
- Os textos normativos e resoluções oficiais (ANEEL, PRODIST e legislação tributária do DF) referenciados ou indexados em `dados/` constituem atos públicos oficiais e não são objeto de apropriação autoral.
