# Avaliação independente da fundamentação T5 — Sorteio, pipeline e resultados (S7)

**Issue:** [#190](https://github.com/grupo-8-residencia/Fatura-Aberta/issues/190) ·
**Rubrica:** [rubrica-fundamentacao-t5.md](rubrica-fundamentacao-t5.md) ·
**Juiz LLM:** desligado (reprovado na calibração S3, κ ≤ 0,164).

## Estado da execução

| Etapa do protocolo | Estado em 09/12/2026 | Evidência versionada |
|---|---|---|
| 1. Congelamento da rodada final #48 | **Concluída** | `avaliacao/resultados/s7-rodada-final-perguntas.json` (`SHA-256: 0485c31cd7b3...e0a`) |
| 2. Sorteio estratificado cego (`seed = 19020261209`) | **Concluída** | `avaliacao/resultados/s7-190-sorteio-compromisso.json` |
| 3. Pacote cego de candidatas + planilhas em branco + página offline | **Concluída** | `avaliacao/anotacoes/t5-candidatas-cegas.json`, `t5-candidatas-anotador-{1,2}.csv`, `avaliacao/anotacao/pagina-t5.html` |
| 4. Anotação humana independente por duas pessoas (Etapa 1 — candidatas) | **Pendente de anotação humana real** | As duas planilhas permanecem vazias: *nenhuma IA gera ou substitui anotações humanas* |
| 5. Conciliação, Etapa 2 (publicadas) e cálculo final de κ / IC 95% | **Pronto para execução em 1 comando** | `avaliacao/fundamentacao_t5.py` (`pacote-publicadas` e `calcular`) |

!!! info "Integridade científica"
    Conforme o passo 4 da [rubrica pré-registrada](rubrica-fundamentacao-t5.md#congelamento-e-sorteio),
    nenhuma IA gera ou substitui as anotações humanas. Todos os artefatos de sorteio, cegamento,
    validação e estatística ponderada estão congelados e verificados por testes automatizados,
    aguardando apenas as duas planilhas preenchidas por pessoas independentes para publicar os
    números definitivos de κ e da taxa ponderada de afirmações sem lastro.

## Compromisso do sorteio estratificado (pré-anotação)

O sorteio foi executado de forma determinística sobre as 120 perguntas congeladas da rodada final S7
(`avaliacao/resultados/s7-rodada-final-perguntas.json`) com `random.Random(19020261209)`:

| Estrato (veredito do Auditor pré-T5) | Total na rodada ($N_h$) | Sorteado ($n_h$) | Peso ($w_h = N_h / n_h$) |
|---|---:|---:|---:|
| `aceita` | 67 | 20 | 3,35 |
| `rejeitada` | 53 | 20 | 2,65 |
| **Total** | **120** | **40** | **120,00** *(soma dos pesos)* |

Hashes SHA-256 registrados antes de qualquer anotação (`avaliacao/resultados/s7-190-sorteio-compromisso.json`):

- Rodada congelada (`s7-rodada-final-perguntas.json`):
  `0485c31cd7b393ab351ebe997c0a377a2cb14da1226af6e4280f74c968461e0a`
- Pacote cego de candidatas (`t5-candidatas-cegas.json`):
  `174ef1266e71331a7690c75d5a2f36fb30ea6411953ae46d40f9df57e9c9ee4a`
- Chave selada de descegamento (`.local/avaliacao/190-chave-sorteio.json`, fora do Git para preservar o cegamento):
  `0dc4c8f2ee530baec065d7f5ecce61b2e15e438c3bbb3bebe2ceae1981631208`

## Como concluir a anotação e calcular as métricas

### 1. Anotação independente da Etapa 1 (40 candidatas pré-Auditor)

Cada uma das duas pessoas anotadoras abre `avaliacao/anotacao/pagina-t5.html` localmente no navegador
(ou edita diretamente `avaliacao/anotacoes/t5-candidatas-anotador-1.csv` /
`t5-candidatas-anotador-2.csv`), sem consultar o veredito do Auditor e sem trocar respostas. Após
salvar os dois CSVs originais e gerar o arquivo `t5-candidatas-conciliado.csv` com justificativa escrita
das divergências:

### 2. Geração do pacote cego da Etapa 2 (respostas publicadas)

O comando abaixo só libera a Etapa 2 depois que as três planilhas da Etapa 1 passarem na validação de
esquema e vocabulário fechado:

```bash
uv run --locked python avaliacao/fundamentacao_t5.py pacote-publicadas \
  --candidatas-anotador-1 avaliacao/anotacoes/t5-candidatas-anotador-1.csv \
  --candidatas-anotador-2 avaliacao/anotacoes/t5-candidatas-anotador-2.csv \
  --candidatas-conciliado avaliacao/anotacoes/t5-candidatas-conciliado.csv

uv run --locked python avaliacao/anotacao/construir_pagina_t5.py \
  --pacote avaliacao/anotacoes/t5-publicadas-cegas.json \
  --saida avaliacao/anotacao/pagina-t5-publicadas.html
```

### 3. Cálculo reprodutível de κ, estimador ponderado e bootstrap estratificado (IC 95%)

```bash
uv run --locked python avaliacao/fundamentacao_t5.py calcular \
  --candidatas-anotador-1 avaliacao/anotacoes/t5-candidatas-anotador-1.csv \
  --candidatas-anotador-2 avaliacao/anotacoes/t5-candidatas-anotador-2.csv \
  --candidatas-conciliado avaliacao/anotacoes/t5-candidatas-conciliado.csv \
  --publicadas-anotador-1 avaliacao/anotacoes/t5-publicadas-anotador-1.csv \
  --publicadas-anotador-2 avaliacao/anotacoes/t5-publicadas-anotador-2.csv \
  --publicadas-conciliado avaliacao/anotacoes/t5-publicadas-conciliado.csv \
  --saida avaliacao/resultados/s7-190-fundamentacao-t5.json
```

O script reconstrói a chave a partir de `s7-rodada-final-perguntas.json` e `seed = 19020261209`, confere
o hash `sha256_chave_selada` no manifesto de compromisso e calcula, para cada uma das três dimensões
(`fundamentacao`, `relevancia_citacao` e `correcao_explicacao`):

- tabela de contingência $2 \times 2$ (`sim`/`não`) e **κ de Cohen** pré-conciliação (informando casos
  excluídos e concordância observada caso κ seja indefinido);
- proporção ponderada ($w_h = N_h / n_h$) de `não` entre os casos julgáveis, cobertura julgável e
  contagens separadas de `indeterminado` e `não aplicável`;
- **IC 95%** por bootstrap estratificado (`B = 10.000`, `seed = 42`), descartando e contabilizando
  eventuais reamostragens com denominador zero;
- confronto final com a taxa determinística (`0%` por construção) somente após o fechamento das anotações.

## Limitações e ameaças à validade

- **Tamanho amostral ($n = 40$):** garante equilíbrio entre respostas aceitas e rejeitadas pelo Auditor,
  mas produz intervalos de confiança relativamente amplos após a reponderação para os estratos originais.
- **Dependência de corpus e modelo específicos:** os resultados aplicam-se ao corpus B1 de 39 dispositivos
  e às respostas geradas por `gpt-oss:20b` (`17052f91a42e`) na rodada final S7.
- **Possível desacordo entre anotadores humanos** em casos limítrofes de interpretação normativa e
  dependência exclusiva das fontes fornecidas no pacote cego.
- **Juiz LLM permanece desligado:** nenhuma métrica desta avaliação depende de juiz LLM.
- **Parecer jurídico da citação literal (risco R5):** pendência externa do docente de Direito, fora do
  escopo técnico desta avaliação.
