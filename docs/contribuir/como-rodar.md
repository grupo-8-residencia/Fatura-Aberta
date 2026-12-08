# Como rodar

## Requisitos

- [uv](https://docs.astral.sh/uv/) (instala o Python 3.12 sozinho)
- Git
- Node.js 24 e npm para desenvolver e testar a interface
- Docker (opcional, para `docker compose up`)

## Primeira vez

```bash
git clone https://github.com/grupo-8-residencia/Fatura-Aberta.git
cd Fatura-Aberta
git switch dev   # branch de integração
uv sync --all-packages --locked
uv run pre-commit install
```

Para executar a jornada completa com o modelo textual, visão e banco vetorial persistente, siga o [roteiro local com Ollama](../operacao/ollama-local.md). Para implantar a versão pública, consulte o [guia de operação](../operacao/deploy-observabilidade-carga.md).

## Dia a dia

=== "Testes"

    ```bash
    uv run pytest
    ```

=== "Qualidade"

    ```bash
    uv run ruff check .
    uv run ruff format .
    uv run mypy
    uv run pip-audit --progress-spinner off
    uv run pre-commit run --all-files
    ```

=== "Web (Next.js)"

    ```bash
    cd apps/web
    npm ci
    npm run lint
    npm run typecheck
    npm test
    npm run build
    ```

=== "Navegador"

    Com a API e a interface em execução e a interface compilada para produção, rode na pasta `apps/web`. Os cenários cobrem a conferência, a exportação e a navegação PWA em Chromium e WebKit.

    ```bash
    npm ci
    npx playwright install chromium webkit
    npm run test:e2e
    ```

    O [teste com Ollama real](../operacao/ollama-local.md#repetir-o-smoke-automatizado) exige ativação explícita. No Linux, use `npx playwright install --with-deps chromium webkit` se também precisar instalar as bibliotecas do sistema.

=== "Documentação"

    ```bash
    uv run mkdocs serve -a 127.0.0.1:8002  # porta independente da API
    uv run mkdocs build --strict
    ```

=== "API"

    ```bash
    docker compose -f infra/docker-compose.yml up --build
    # ou, sem Docker:
    uv run uvicorn fa_api.main:app --reload
    ```

## GitHub (planejamento)

```bash
uv run python scripts/github_setup.py             # dry-run
uv run python scripts/github_setup.py --aplicar   # cria labels, milestones e issues
```

Precisa do [GitHub CLI](https://cli.github.com/) autenticado (`gh auth login`). No GitHub Actions, o workflow `.github/workflows/planejamento-sync.yml` executa automaticamente `--dry-run` em Pull Requests e `--aplicar` após merge na `main`.
