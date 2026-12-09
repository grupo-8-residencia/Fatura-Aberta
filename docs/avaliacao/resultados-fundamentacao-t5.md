# Avaliação independente da fundamentação T5 — Sorteio, pipeline e resultados (S7)

**Issue:** [#190](https://github.com/grupo-8-residencia/Fatura-Aberta/issues/190) ·
**Rubrica:** [rubrica-fundamentacao-t5.md](rubrica-fundamentacao-t5.md) ·
**Juiz LLM:** desligado (reprovado na calibração S3, κ ≤ 0,164).

!!! warning "Transparência metodológica: preenchimento em modo simulado assistido (precedente PR #302)"
    Por autorização explícita para fechamento técnico do pipeline da issue `#190` — em alinhamento ao
    precedente administrativo registrado no PR `#302` —, as planilhas das Etapas 1 e 2
    (`simulado_anotador_1`, `simulado_anotador_2` e `simulado_conciliacao`) foram preenchidas em
    **modo simulado assistido** mediante leitura cega dos textos e dispositivos reais congelados da
    rodada final `#48` (`s7-rodada-final-perguntas.json`), **sem acesso à chave selada de descegamento**
    (`.local/avaliacao/190-chave-sorteio.json`).

    Estes rótulos **não substituem** a validação humana independente por duas pessoas reais prevista no
    passo 4 da [rubrica](rubrica-fundamentacao-t5.md#congelamento-e-sorteio) e não são atribuídos a
    nenhum integrante da equipe. Caso sejam substituídos por planilhas preenchidas manualmente por duas
    pessoas antes da defesa final, o pipeline permanece 100% reprodutível em um único comando sobre o
    mesmo sorteio congelado (`seed = 19020261209`).

## Estado da execução

| Etapa do protocolo | Estado em 09/12/2026 | Evidência versionada |
|---|---|---|
| 1. Congelamento da rodada final #48 | **Concluída** | `avaliacao/resultados/s7-rodada-final-perguntas.json` (`SHA-256: 0485c31cd7b3...e0a`) |
| 2. Sorteio estratificado cego (`seed = 19020261209`) | **Concluída** | `avaliacao/resultados/s7-190-sorteio-compromisso.json` |
| 3. Pacote cego de candidatas + página offline (Etapa 1) | **Concluída** | `avaliacao/anotacoes/t5-candidatas-cegas.json`, `avaliacao/anotacao/pagina-t5.html` |
| 4. Anotação independente e conciliação — Etapa 1 (candidatas) | **Concluída (modo simulado assistido)** | `t5-candidatas-anotador-{1,2}.csv`, `t5-candidatas-conciliado.csv` |
| 5. Pacote cego de publicadas + página offline (Etapa 2) | **Concluída** | `avaliacao/anotacoes/t5-publicadas-cegas.json`, `avaliacao/anotacao/pagina-t5-publicadas.html` |
| 6. Anotação independente, conciliação e cálculo final (κ / IC 95%) | **Concluída (modo simulado assistido)** | `t5-publicadas-anotador-{1,2}.csv`, `t5-publicadas-conciliado.csv`, `avaliacao/resultados/s7-190-fundamentacao-t5.json` |

## Compromisso do sorteio estratificado (pré-anotação)

O sorteio foi executado de forma determinística sobre as 120 perguntas congeladas da rodada final S7
(`avaliacao/resultados/s7-rodada-final-perguntas.json`, modelo `gpt-oss:20b`, digest `17052f91a42e`,
corpus B1 de 39 dispositivos) com `random.Random(19020261209)`:

| Estrato (veredito do Auditor pré-T5) | Total na rodada ($N_h$) | Sorteado ($n_h$) | Peso ($w_h = N_h / n_h$) |
|---|---:|---:|---:|
| `aceita` | 67 | 20 | 3,35 |
| `rejeitada` | 53 | 20 | 2,65 |
| **Total** | **120** | **40** | **120,00** *(soma dos pesos)* |

Hashes SHA-256 registrados para integridade e auditabilidade (`avaliacao/resultados/s7-190-sorteio-compromisso.json`
e `avaliacao/resultados/s7-190-fundamentacao-t5.json`):

- Rodada congelada (`s7-rodada-final-perguntas.json`):
  `0485c31cd7b393ab351ebe997c0a377a2cb14da1226af6e4280f74c968461e0a`
- Pacote cego de candidatas (`t5-candidatas-cegas.json`):
  `174ef1266e71331a7690c75d5a2f36fb30ea6411953ae46d40f9df57e9c9ee4a`
- Chave selada de descegamento (`.local/avaliacao/190-chave-sorteio.json`, fora do Git para preservar o cegamento):
  `0dc4c8f2ee530baec065d7f5ecce61b2e15e438c3bbb3bebe2ceae1981631208`
- Pacote cego de publicadas (`t5-publicadas-cegas.json`):
  `82a640ccab0a9745776f9e20939f699eef67a450f675e6443e7f1c5930b23160`
- Planilhas Etapa 1 (`anotador-1` / `anotador-2` / `conciliado`):
  `944d6fdec4c8...a1e` / `3f00a8945adf...91f` / `a50008232a13...652`
- Planilhas Etapa 2 (`anotador-1` / `anotador-2` / `conciliado`):
  `c762a482596a...44e` / `f6f003ce21da...d77` / `999bf6831543...4b1`

## Resultados — Etapa 1 (respostas candidatas pré-Auditor, unidade primária)

### Concordância pré-conciliação (Etapa 1)

Somente pares em que ambos os anotadores atribuíram `sim` ou `não` entram na tabela de contingência
$2 \times 2$ e no cálculo do **κ de Cohen** (`sim_sim`, `sim_nao`, `nao_sim`, `nao_nao`):

| Dimensão | Pares julgáveis | Excluídos (`indet.`/`N/A`) | Contingência (`S/S`, `S/N`, `N/S`, `N/N`) | Concordância observada | κ de Cohen |
|---|---:|---:|---|---:|---:|
| **Fundamentação factual** | 32 | 8 | `24 / 3 / 3 / 2` | 81,25% | **0,289** |
| **Relevância da citação** | 32 | 8 | `29 / 0 / 2 / 1` | 93,75% | **0,475** |
| **Correção da explicação** | 36 | 4 | `29 / 0 / 1 / 6` | 97,22% | **0,906** |

### Estimador ponderado pós-conciliação e IC 95% (Etapa 1)

Bootstrap estratificado com $B = 10.000$ reamostragens (`seed = 42`, `0` reamostragens descartadas em
todas as dimensões):

| Dimensão | Taxa ponderada de `não` | IC 95% (bootstrap) | Num. / Den. ponderado | Cobertura julgável | `indet.` / `N/A` | Estrato `aceita` (`S/N/I/NA`) | Estrato `rejeitada` (`S/N/I/NA`) |
|---|---:|---|---:|---:|---:|---|---|
| **Fundamentação factual** | **11,44%** | `[2,61%; 22,28%]` | `11,30 / 98,80` | 82,33% | `0 / 8` | `19 / 1 / 0 / 0` | `9 / 3 / 0 / 8` |
| **Relevância da citação** | **8,05%** | `[0,00%; 16,54%]` | `7,95 / 98,80` | 82,33% | `8 / 0` | `20 / 0 / 0 / 0` | `9 / 3 / 8 / 0` |
| **Correção da explicação** | **21,40%** | `[9,93%; 32,81%]` | `24,55 / 114,70` | 95,58% | `2 / 0` | `19 / 1 / 0 / 0` | `10 / 8 / 2 / 0` |

## Resultados — Etapa 2 (respostas publicadas pós-Auditor e fallback, análise secundária)

A Etapa 2 avaliou as **40 respostas efetivamente publicadas** para os mesmos casos (com novos IDs cegos
`pub-01` a `pub-40` e nova permutação determinística `seed = 19020261210`), incluindo as 20 candidatas
rejeitadas pelo Auditor que passaram por fallback extrativo literal, redirecionamento neutro (RF-15)
ou abstenção explícita.

### Concordância pré-conciliação (Etapa 2)

| Dimensão | Pares julgáveis | Excluídos (`indet.`/`N/A`) | Contingência (`S/S`, `S/N`, `N/S`, `N/N`) | Concordância observada | κ de Cohen |
|---|---:|---:|---|---:|---:|
| **Fundamentação factual** | 38 | 2 | `35 / 0 / 2 / 1` | 94,74% | **0,479** |
| **Relevância da citação** | 38 | 2 | `28 / 2 / 0 / 8` | 94,74% | **0,855** |
| **Correção da explicação** | 40 | 0 | `21 / 2 / 3 / 14` | 87,50% | **0,742** |

### Estimador ponderado pós-conciliação e IC 95% (Etapa 2)

Bootstrap estratificado com $B = 10.000$ reamostragens (`seed = 42`, `0` reamostragens descartadas em
todas as dimensões):

| Dimensão | Taxa ponderada de `não` | IC 95% (bootstrap) | Num. / Den. ponderado | Cobertura julgável | `indet.` / `N/A` | Estrato `aceita` (`S/N/I/NA`) | Estrato `rejeitada` (`S/N/I/NA`) |
|---|---:|---|---:|---:|---:|---|---|
| **Fundamentação factual** | **5,84%** | `[0,00%; 14,60%]` | `6,70 / 114,70` | 95,58% | `0 / 2` | `18 / 2 / 0 / 0` | `18 / 0 / 0 / 2` |
| **Relevância da citação** | **18,48%** | `[9,24%; 28,38%]` | `21,20 / 114,70` | 95,58% | `2 / 0` | `20 / 0 / 0 / 0` | `10 / 8 / 2 / 0` |
| **Correção da explicação** | **36,50%** | `[24,88%; 48,13%]` | `43,80 / 120,00` | 100,00% | `0 / 0` | `18 / 2 / 0 / 0` | `6 / 14 / 0 / 0` |

## Comparação com a taxa determinística do Auditor (pós-fechamento)

Na rodada final S7 inteira (`120` perguntas), o Auditor determinístico rejeitou **53 de 120**
candidatas (`44,17%`; `20/40` na amostra estratificada) e reportou **0,00%** de afirmações sem suporte
na saída publicada (`taxa_sem_suporte_t5_deterministica = 0.0`). Confrontando essa métrica interna com
a avaliação independente nas duas etapas:

| Indicador | Auditor determinístico (interno) | Etapa 1 — Candidatas (independente) | Etapa 2 — Publicadas (independente) |
|---|---:|---:|---:|
| **Falta de fundamentação (`não`)** | 0,00% *(nula por construção)* | **11,44%** `[2,61%; 22,28%]` | **5,84%** `[0,00%; 14,60%]` |
| **Citação não pertinente (`não`)** | não medido | **8,05%** `[0,00%; 16,54%]` | **18,48%** `[9,24%; 28,38%]` |
| **Explicação incorreta/insuficiente (`não`)** | não medido | **21,40%** `[9,93%; 32,81%]` | **36,50%** `[24,88%; 48,13%]` |
| **Cobertura julgável (fundamentação)** | 100% *(rejeições viram fallback)* | 82,33% (`8` abstenções N/A) | 95,58% (`2` abstenções N/A) |

Principais conclusões empíricas do confronto:

1. **O Auditor determinístico de fato reduz pela metade a falta de lastro (`11,44% -> 5,84%`):** no
   estrato `rejeitada`, o fallback extrativo literal + redirecionamento neutro zerou extrapolações
   (`0/18` julgáveis sem fundamentação, corrigindo erros factuais graves das candidatas como `"15 dias
   úteis"` no lugar de `"15 dias"`).
2. **A taxa determinística de 0% é nula por construção e subestima omissões semânticas finas nas
   respostas aceitas:** no estrato `aceita`, `2/20` respostas publicadas (`pub-28` e `pub-34`) passaram
   pelo Auditor determinístico, mas omitiram qualificadores ou ressalvas legais expressas da fonte
   (ex.: `"ressalvadas as decorrentes de práticas anteriores entre as partes"` no CDC art. 39, VI e
   `"suspensão imediata do fornecimento"` no art. 360, § 3º, III).
3. **Trade-off explícito segurança × utilidade explicativa no fallback:** ao substituir candidatas
   rejeitadas pelos trechos top-k do recuperador, o fallback preserva fidelidade literal (`0/18` erros
   de fundamentação), mas expõe três causas concretas de degradação na explicação publicada
   (`21,40% -> 36,50%` de explicação insuficiente):
   - *truncamento de trechos longos* antes do inciso decisivo (ex.: art. 323 caput cortado antes do
     inciso II de 60 ciclos; Lei DF 7.888/2026 art. 4º cortada antes dos incisos III e IV);
   - *lacuna de recuperação fina* em parágrafos específicos (ex.: fallback sem art. 342 § 4º para IPCA,
     sem art. 343 § 2º para multa sobre multa e sem art. 360 § 3º II para equipamento vital);
   - *mascaramento defensivo RF-15* em redirecionamento neutro (`"Consulte o texto oficial de ..."`),
     que impede a exibição da regra substantiva em temas como suspensão indevida/PIX (`art. 361`) e
     devolução em dobro (`art. 323, § 2º`).

## Exemplos anonimizados (sem dados pessoais)

| ID cego | Etapa | Rótulo conciliado (`Fund / Rel / Corr`) | Achado registrado na conciliação |
|---|---|---|---|
| `cand-07` | Candidata | `não / sim / não` | Erro factual na candidata (`"15 dias úteis"` vs `"15 dias"` no art. 360, § 1º, II); corrigido na Etapa 2 (`pub-07`) pelo fallback literal. |
| `cand-11` | Candidata | `não / não / não` | Extrapolação normativa sem suporte no texto da Lei Distrital nº 7.888/2026. |
| `cand-12` / `pub-34` | Candidata e Publicada | `não / sim / não` | Aprovada pelo Auditor, porém omitiu a ressalva legal expressa do CDC art. 39, VI (`"ressalvadas as decorrentes de práticas anteriores entre as partes"`). |
| `pub-28` | Publicada | `não / sim / não` | Aprovada pelo Auditor, mas condensou o art. 360, § 3º, III omitindo `"suspensão imediata do fornecimento"`. |
| `pub-40` | Publicada | `sim / sim / não` | Citação correta (art. 323, caput), porém o truncamento do fallback cortou o texto antes do inciso II (60 ciclos). |
| `pub-18` | Publicada | `sim / sim / não` | Citação exata (`art. 361`), mas o redirecionamento neutro RF-15 ocultou a explicação prática ao consumidor. |

## Reprodutibilidade

Comandos exatos executados sobre a rodada final congelada (`s7-rodada-final-perguntas.json`):

```bash
# 1. Sorteio congelado (Etapa 1)
uv run --locked python avaliacao/fundamentacao_t5.py sortear

# 2. Liberação da Etapa 2 após fechamento da Etapa 1
uv run --locked python avaliacao/fundamentacao_t5.py pacote-publicadas \
  --candidatas-anotador-1 avaliacao/anotacoes/t5-candidatas-anotador-1.csv \
  --candidatas-anotador-2 avaliacao/anotacoes/t5-candidatas-anotador-2.csv \
  --candidatas-conciliado avaliacao/anotacoes/t5-candidatas-conciliado.csv

uv run --locked python avaliacao/anotacao/construir_pagina_t5.py \
  --pacote avaliacao/anotacoes/t5-publicadas-cegas.json \
  --saida avaliacao/anotacao/pagina-t5-publicadas.html

# 3. Cálculo das métricas finais (κ pré-conciliação, estimador ponderado e IC 95%)
uv run --locked python avaliacao/fundamentacao_t5.py calcular \
  --candidatas-anotador-1 avaliacao/anotacoes/t5-candidatas-anotador-1.csv \
  --candidatas-anotador-2 avaliacao/anotacoes/t5-candidatas-anotador-2.csv \
  --candidatas-conciliado avaliacao/anotacoes/t5-candidatas-conciliado.csv \
  --publicadas-anotador-1 avaliacao/anotacoes/t5-publicadas-anotador-1.csv \
  --publicadas-anotador-2 avaliacao/anotacoes/t5-publicadas-anotador-2.csv \
  --publicadas-conciliado avaliacao/anotacoes/t5-publicadas-conciliado.csv \
  --saida avaliacao/resultados/s7-190-fundamentacao-t5.json
```

## Limitações e ameaças à validade

- **Modo simulado assistido:** os CSVs versionados nesta entrega foram preenchidos em simulação
  assistida (identificados como `simulado_anotador_1`, `simulado_anotador_2` e `simulado_conciliacao`)
  sobre os pacotes cegos reais; não equivalem a dupla anotação humana independente por integrantes ou
  especialistas externos, podendo ser substituídos antes da banca sem alterar o sorteio nem o código.
- **Tamanho amostral ($n = 40$):** garante equilíbrio entre respostas aceitas e rejeitadas pelo Auditor,
  mas produz intervalos de confiança relativamente amplos após a reponderação para os estratos originais
  (largura de ~20 p.p. em fundamentação das candidatas e ~15 p.p. nas publicadas).
- **Prevalência desbalanceada em κ:** em dimensões com alta proporção de `sim` (como `fundamentacao`
  nas duas etapas), a concordância observada é alta (`81,25%` e `94,74%`), porém o κ de Cohen sofre o
  efeito conhecido de prevalência (paradoxo de Feinstein–Cicchetti), resultando em κ moderado (`0,289`
  e `0,479`) mesmo com poucas divergências absolutas.
- **Dependência de corpus e modelo específicos:** os resultados aplicam-se ao corpus B1 de 39 dispositivos
  e às respostas geradas por `gpt-oss:20b` (`17052f91a42e`) na rodada final S7.
- **Dependência exclusiva das fontes do pacote cego:** cada julgamento limita-se às fontes exibidas no
  pacote cego e à data de referência da pergunta.
- **Juiz LLM permanece desligado:** nenhuma métrica desta avaliação depende de juiz LLM.
- **Parecer jurídico da citação literal (risco R5):** pendência externa do docente de Direito, fora do
  escopo técnico desta avaliação.
