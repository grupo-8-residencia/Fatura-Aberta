# Como contribuir

## Fluxo de trabalho (gitflow)

```mermaid
gitGraph
    commit id: "main (estável)"
    branch dev
    commit id: "dev (integração)"
    branch feat/12-motor-icms
    commit id: "feat"
    checkout dev
    merge feat/12-motor-icms id: "PR (squash)"
    checkout main
    merge dev id: "release: S2" tag: "sprint-2"
```

| Branch | Para quê | Sai de | Volta por PR para |
|---|---|---|---|
| `main` | Branch padrão e origem da publicação do site de documentação | | só recebe `dev` ou `hotfix/*` |
| `dev` | Integração do trabalho da sprint | | `main` (release) |
| `tipo/numero-da-issue-descricao` | Uma issue (ex.: `feat/12-motor-icms`) | `dev` | `dev` (squash) |
| `hotfix/numero-da-issue-descricao` | Correção urgente em algo já na `main` | `main` | `main` e depois `main` → `dev` |

### No dia a dia

1. Pegue uma **issue** do board (ou abra uma com o template `tarefa`, `experimento` ou `bug`).
2. Crie a branch **a partir da `dev`**: `git switch dev && git pull && git switch -c feat/12-motor-icms`.
3. Faça commits pequenos no padrão [Conventional Commits em português](convencoes.md).
4. Abra um **PR pequeno para a `dev`** e inclua `Refs #12` na descrição. Quando os critérios de aceite forem atendidos, inclua `Closes #12` no PR de release para a `main` para que o GitHub encerre a issue ao integrar a release.
5. O **par de revisão** da frente revisa. Um code owner precisa aprovar e o CI precisa estar verde.
6. Mudou `packages/contratos/`? Use a label `contrato` para classificação: o status check obrigatório `contratos-aprovacoes` exige **2 aprovações humanas distintas no `HEAD` atual**.
7. Merge com **squash** na `dev`. Nunca há push direto na `dev` nem na `main`.

### Release (fim da sprint)

Depois do gate, abra um PR `dev` → `main` com o título `release: S2`. Use **merge commit** (sem squash) e, depois do merge, crie a tag `sprint-2`. O CI recusa PR para a `main` que não venha da `dev` ou de `hotfix/*`.

## Antes do PR

```bash
uv run ruff check . && uv run ruff format --check .
uv run mypy
uv run pytest
uv run pip-audit --progress-spinner off
uv run pre-commit run --all-files
```

## Regras de ouro

!!! warning "Privacidade"
    Nunca commite fatura real, segredo, token ou `.env`. Veja a [política de dados](../conformidade/politica-de-dados.md).

- Não invente dados de pesquisa, números ou normas. Use `TODO:`.
- Linguagem de evidência: nada de "ilegal" nem estimativa de restituição.

Veja também [convenções](convencoes.md) e [como rodar](como-rodar.md).
