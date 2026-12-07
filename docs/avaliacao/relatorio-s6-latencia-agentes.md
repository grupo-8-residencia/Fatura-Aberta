# Relatório S6: latência dos agentes em `/analisar`

Em 07/12/2026, medimos o fluxo de análise com Ollama local em CPU e GPU Metal no mesmo Apple M4.
O código e o script da rodada estão no commit `ce34ce742f637dcdadadebaf9f59f6aa7e9a8aa9`.

## 1. Protocolo

- O script sobe uma API Uvicorn em loopback, envia a fatura sintética com divergência controlada
  de `fatura_divergente()` e repete a mesma entrada. Cada rodada tem duas requisições de
  aquecimento, seguidas de 20 medições com uma requisição por vez.
- A análise completa é medida do envio de `POST /analisar` à leitura da resposta HTTP. As
  durações dos agentes vêm dos eventos estruturados da API, correlacionados por UUID. O script
  usa o posto `ceil(n × p)` para p50 e p95 e imprime somente métricas agregadas e metadados.
- A taxa por agente divide o número de eventos com timeout pelas invocações registradas daquele
  agente. A taxa da análise conta uma vez cada requisição com timeout de cliente, fila, execução
  ou LLM, inclusive quando o fallback entrega uma resposta HTTP 200.
- O script consulta `/api/ps` após o aquecimento e ao final da rodada. O modo CPU exige zero
  bytes alocados em VRAM. O modo GPU exige alocação positiva e grava a alocação para inspeção.

| Ambiente | Configuração |
| --- | --- |
| Host | Apple M4, 10 núcleos lógicos, 24 GiB de RAM, arm64 |
| GPU e driver | Apple M4 integrada, 10 núcleos, Metal 4 no macOS 27.0.1 (26A434) |
| Runtime | Python 3.12.14, Ollama 0.32.5 |
| API | `FA_AGENTES_TIMEOUT_S=15`, `FA_AGENTES_FILA_TIMEOUT_S=2`, `FA_AGENTES_CONCORRENCIA=1` |
| LLM | `FA_LLM_PROVEDOR=ollama`, `FA_LLM_TIMEOUT_S=15`, `FA_LLM_CONTEXTO=4096`, `FA_LLM_MAX_TOKENS=220`, `FA_LLM_KEEP_ALIVE=30s` |
| Geração e recuperação | Qwen 2.5 1.5B Q4_K_M, temperatura 0, semente 42, `think=false`, `FA_RAG_EMBEDDER=hash` |

A execução usou o teto explícito de 15 s. O cliente recebe o menor valor entre o timeout HTTP
configurado e o tempo restante da execução, que reserva até 1 s para o retorno extrativo T5.

## 2. Resultados medidos

Todos os percentis estão em milissegundos.

| Modo | Etapa | Amostras | p50 (ms) | p95 (ms) | Timeouts |
| --- | --- | ---: | ---: | ---: | ---: |
| GPU Metal | Análise completa | 20 | 3.382,775 | 3.512,078 | 0/20 (0%) |
| GPU Metal | Pesquisador | 20 | 3,56 | 3,86 | 0/20 (0%) |
| GPU Metal | Analista | 20 | 3.372,27 | 3.501,88 | 0/20 (0%) |
| GPU Metal | Auditor | 20 | 0,03 | 0,05 | 0/20 (0%) |
| GPU Metal | Comunicador | 20 | 1,02 | 1,26 | 0/20 (0%) |
| CPU | Análise completa | 20 | 7.147,896 | 7.338,618 | 0/20 (0%) |
| CPU | Pesquisador | 20 | 2,12 | 3,48 | 0/20 (0%) |
| CPU | Analista | 20 | 7.141,87 | 7.331,33 | 0/20 (0%) |
| CPU | Auditor | 20 | 0,01 | 0,02 | 0/20 (0%) |
| CPU | Comunicador | 20 | 0,66 | 0,84 | 0/20 (0%) |

| Modo | Modelo no Ollama | Digest do manifesto | Alocação de VRAM |
| --- | --- | --- | ---: |
| GPU Metal | `qwen2.5:1.5b` | `65ec06548149b04c096a120e4a6da9d4017ea809c91734ea5631e89f96ddc57b` | 1.163.080.498 bytes (100%) |
| CPU | `fa-benchmark-188-cpu:latest` | `0b8afc98a6a511eb0052b175d113a86cfa725299c3ce3928d689fff5102e0bf6` | 0 bytes (0%) |

As rodadas GPU e CPU terminaram às 09h09min50s e 09h12min30s (Brasília), respectivamente.
Cada uma teve 20 respostas HTTP 200, todas com `agentes=concluido`. Nas duas, as 20 invocações
do Analista usaram `llm`. Pesquisador, Auditor e Comunicador operaram no caminho determinístico
`fallback_t5`. A variante CPU usa os mesmos pesos e adiciona `num_gpu=0` ao manifesto.

## 3. Reproduzir

Execute na raiz do repositório no SHA da rodada, com Ollama local e o modelo `qwen2.5:1.5b`
instalado. A rodada GPU usou o Ollama ativo na porta 11434. Para isolar a rodada CPU, inicie
outro servidor no mesmo host, em um terminal separado.

```bash
OLLAMA_HOST=127.0.0.1:11444 OLLAMA_NOPRUNE=true OLLAMA_NO_CLOUD=1 ollama serve
```

Crie a variante CPU a partir do mesmo modelo e execute as rodadas em sequência.

```bash
printf 'FROM qwen2.5:1.5b\nPARAMETER num_gpu 0\n' \
  | OLLAMA_HOST=127.0.0.1:11444 ollama create fa-benchmark-188-cpu -f /dev/stdin

export FA_AGENTES_TIMEOUT_S=15 FA_AGENTES_FILA_TIMEOUT_S=2 FA_AGENTES_CONCORRENCIA=1
export FA_LLM_TIMEOUT_S=15 FA_LLM_CONTEXTO=4096 FA_LLM_MAX_TOKENS=220 FA_LLM_KEEP_ALIVE=30s

uv run python scripts/medir_latencia_agentes.py \
  --modo gpu --modelo qwen2.5:1.5b --url-ollama http://127.0.0.1:11434 \
  --requisicoes 20 --concorrencia 1 --aquecimento 2 > /tmp/fa-188-gpu.json

uv run python scripts/medir_latencia_agentes.py \
  --modo cpu --modelo fa-benchmark-188-cpu:latest --url-ollama http://127.0.0.1:11444 \
  --requisicoes 20 --concorrencia 1 --aquecimento 2 > /tmp/fa-188-cpu.json
```

## 4. Proposta de metas de latência (para aprovação da equipe)

Para repetir este ensaio, a proposta é arredondar o p95 observado da análise completa para cima
ao décimo de segundo e acompanhar a taxa de timeout com o mesmo tamanho de amostra.

| Modo | p95 observado | p95 proposto | Timeouts observados e referência para a repetição |
| --- | ---: | ---: | ---: |
| GPU Metal | 3,512078 s | ≤ 3,6 s | 0/20 |
| CPU | 7,338618 s | ≤ 7,4 s | 0/20 |

As metas propostas valem para `qwen2.5:1.5b` aquecido no Apple M4, com uma entrada sintética
repetida e uma requisição por vez. O perfil `qwen2.5:3b` validado na demonstração requer uma
medição própria. Metas para outros perfis dependem de medições com concorrência, partida a frio,
outras entradas e o hardware de cada perfil.
