# Fatura Aberta

[![CI](https://github.com/grupo-8-residencia/Fatura-Aberta/actions/workflows/ci.yml/badge.svg)](https://github.com/grupo-8-residencia/Fatura-Aberta/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

Verificador **aberto e auditável** de faturas de energia elétrica residencial (grupo B1) da Neoenergia Brasília (DF). A pessoa envia um PDF ou uma foto, ou digita os dados da fatura. Depois de confirmar os campos, recebe os cartões de decisão com os cálculos e pode fazer uma pergunta sobre a cobrança. A resposta mostra o dispositivo da norma vigente quando há fundamentação.

[Abrir o Fatura Aberta](https://fatura-aberta.onrender.com/) · [Documentação](https://grupo-8-residencia.github.io/Fatura-Aberta/) · [Resultados e pendências da Sprint 7](docs/sprints/s7.md)

## Níveis de evidência

| Nível | O que é | Emitido |
|---|---|---|
| **A** | Checagem determinística com dados da própria fatura (leituras, somas, linhas, ICMS com a alíquota impressa, parcela até 80 kWh) | Automaticamente |
| **B** | Divergência contra a tabela oficial ANEEL versionada. Sai sempre como "difere da tabela oficial consultada", com fonte e data | Com fonte e data da tabela |
| **C** | Indício que não dá para confirmar; vira pedido de esclarecimento à distribuidora | Como pedido de esclarecimento |

Nenhum nível diz "ilegal" nem estima restituição. O encaminhamento é para o Procon-DF ou a Defensoria.

## Como rodar

Na raiz do repositório, com Docker e Compose v2 em execução:

```bash
docker compose up --build --wait
curl -fsS http://127.0.0.1:3000/api/ready
```

Abra <http://127.0.0.1:3000>, na primeira visita clique em **Começar**, marque a concordância com o processamento dos dados e escolha a [fatura sintética de demonstração](docs/assets/demo-s5/fatura-sintetica-demo.pdf). Selecione **Enviar arquivo para leitura**. Confira os campos, faça uma pergunta e selecione **Confirmar e conferir**. Use **Voltar** e **Avançar** do navegador para revisitar as telas abertas nessa aba. O perfil padrão usa o Tesseract em português para fotos e PDFs digitalizados, o motor para conferir valores e o RAG para responder com trechos das normas. Para encerrar, execute `docker compose down`.

- Para demonstrar **geração com LLM**, leitura de fotos e recarga do banco vetorial, siga o [roteiro com Ollama, pelo Compose ou em execução nativa](docs/operacao/ollama-local.md).
- Para reproduzir a jornada e gravar vídeo, relatório e respostas da API, siga a [demonstração ponta a ponta](docs/operacao/demo-s6.md).
- Consulte a [arquitetura](docs/arquitetura/index.md), a [stack tecnológica](docs/arquitetura/stack.md) e os [comandos de desenvolvimento e testes](docs/contribuir/como-rodar.md).
- Para implantar com HTTPS ou no Render com OCR em português e OpenRouter opcional para perguntas avulsas, siga o [guia de operação](docs/operacao/deploy-observabilidade-carga.md).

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

Acompanhe o trabalho no [quadro e roadmap](https://github.com/orgs/grupo-8-residencia/projects/1). Leia o [CONTRIBUTING.md](CONTRIBUTING.md). Em resumo (gitflow): branch `tipo/numero-da-issue-descricao` criada a partir da `dev`, Conventional Commits em português, PR pequeno para a `dev` vinculado à issue e revisão do par da frente. A `main` é a branch padrão e recebe releases da `dev` ou correções urgentes de `hotfix/*`.

## Licença

Distribuído sob a licença **MIT** (`Copyright (c) 2026 Fatura Aberta Contributors`). Veja o arquivo [LICENSE](LICENSE) para o texto integral.

- As bibliotecas e pacotes de terceiros declarados em `uv.lock` e `apps/web/package-lock.json` permanecem regidos por suas respectivas licenças originais de código aberto.
- Os textos normativos e resoluções oficiais (ANEEL, PRODIST e legislação tributária do DF) referenciados ou indexados em `dados/` constituem atos públicos oficiais e não são objeto de apropriação autoral.
