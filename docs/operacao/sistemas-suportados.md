# Sistemas suportados

Decisão registrada em 02/12/2026 (#187): o Fatura Aberta é suportado em **Linux, macOS e Windows**
para desenvolvimento, testes e demonstração, e em **Linux (contêineres Docker)** para deploy.

## Matriz

| Sistema | Papel | Como é verificado |
|---|---|---|
| Linux (Ubuntu) | CI, contêineres da API e do web, deploy | Suíte completa no CI (`ubuntu-latest`) e smoke dos contêineres |
| Windows | Desenvolvimento e demonstração (parte da equipe usa Windows) | Job `Portabilidade (windows-latest)` no CI: trava de rodada e saída da demonstração |
| macOS | Desenvolvimento e rodadas com LLM local (Ollama) | Suíte rodada nas máquinas da equipe antes do PR; sem job dedicado no CI |

**Justificativa:**
- O CI e o deploy rodam em Linux, então ele é a referência.
- Parte da equipe desenvolve em Windows (há orientação de quebra de linha no `CONTRIBUTING.md`), e as duas falhas do #187 só apareciam lá. Por isso o Windows tem um job próprio, curto, com os testes que dependem do sistema.
- O macOS é a máquina das rodadas com o modelo local. O código que muda entre sistemas usa o mesmo caminho POSIX do Linux, que o CI já cobre. Um runner macOS no CI custaria minutos sem testar caminho novo.

## O que depende do sistema

### Trava de rodada (`avaliacao/rodada_s3.py`, `processo_existe`)

A rodada grava o próprio PID num arquivo de trava e, ao começar, confere se o PID da trava ainda
está vivo.

- **POSIX (Linux e macOS):** `os.kill(pid, 0)` só verifica, sem enviar sinal. `ProcessLookupError` quer
  dizer que o processo não existe; `PermissionError` quer dizer que existe, mas é de outro usuário.
- **Windows:** `os.kill` não pode ser usado. Para qualquer sinal diferente de `CTRL_C_EVENT` e
  `CTRL_BREAK_EVENT`, ele chama `TerminateProcess` e **encerra o processo**. A sonda usa
  `OpenProcess` e `WaitForSingleObject` com espera zero (via `ctypes`). A consulta distingue um
  processo vivo de um processo encerrado mesmo quando o código de saída é 259 (`STILL_ACTIVE`).
- **Erro do ambiente** (qualquer outro `OSError`) não é tratado como "processo morto": a rodada para
  com uma mensagem clara e a trava não é apagada.

**Causa-raiz do `WinError 87`:** o teste gravava o PID inexistente `999999999` e a sonda chamava
`os.kill(999999999, 0)`. No Windows, `os.kill` primeiro abre o processo com `OpenProcess`, que falha
com `ERROR_INVALID_PARAMETER` (código 87) quando o PID não existe, e o Python levanta `OSError` genérico,
não `ProcessLookupError`. O código só tratava `ValueError`, `ProcessLookupError` e `PermissionError`,
então o erro escapava. Com um PID **existente**, a mesma chamada teria encerrado o processo: uma segunda
rodada mataria a primeira.

**Testes** (`tests/avaliacao/test_rodada_s3.py`): processo filho real já encerrado (trava descartada),
PID inexistente, processo filho vivo (a rodada é bloqueada e o processo **continua vivo**), trava ilegível
e erro do ambiente. Os testes encerram e coletam os filhos que criam e conferem que nenhum fica órfão.

### Saída da demonstração (`scripts/demonstrar_multiagentes.py`)

O console padrão do Windows usa cp1252, que não codifica a seta "→" da demonstração; sem
`PYTHONUTF8=1`, o script parava com `UnicodeEncodeError`. Agora, quando a codificação da saída não
cobre esses caracteres, o script troca a saída para UTF-8 (`garantir_saida_utf8`), sem remover
nenhum caractere. O teste reproduz o console com `PYTHONIOENCODING=cp1252` e `PYTHONUTF8=0`, em
qualquer sistema.

## Para quem desenvolve no Windows

- Configure o Git para não converter quebras de linha (veja o `CONTRIBUTING.md`).
- Use o `uv` como no Linux: `uv sync --all-packages` e `uv run pytest`.
- A demonstração roda sem `PYTHONUTF8=1`. Se o terminal mostrar a seta como caracteres estranhos,
  é só a exibição: o texto sai em UTF-8. O Windows Terminal exibe corretamente.
