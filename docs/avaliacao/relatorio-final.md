# Relatório técnico final (S7)

**Data de consolidação:** 09/12/2026 · **Issue:** [#48](https://github.com/grupo-8-residencia/Fatura-Aberta/issues/48) · **Escopo:** experimento científico B1–B5 (+ políticas T2 e T5) e consolidação técnica das sprints S1–S7.

## Resumo

O Fatura Aberta é um verificador aberto e auditável de faturas residenciais de energia elétrica (grupo B1, Neoenergia Brasília), concebido para reduzir a opacidade da conta de luz sem ultrapassar a fronteira de aconselhamento jurídico. A arquitetura combina extração documental com confirmação humana obrigatória, motor determinístico de regras (níveis A e B), busca normativa híbrida com filtro de vigência e pipeline multiagente (Pesquisador, Analista, Auditor e Comunicador) sujeito ao filtro contextual RF-15. Na rodada final congelada sobre 200 faturas sintéticas e 120 perguntas regulatórias (corpus de 39 dispositivos, `gpt-oss:20b`), o motor determinístico (**B1**) obteve **100,0% [100,0%; 100,0%]** de acerto com zero falsos alarmes nas 118 faturas corretas; o filtro temporal (**B3**) eliminou 100% das 11 citações fora de vigência do **B2**; e a política do produto (**T5**) alcançou **93,3% [88,3%; 97,5%]** de acerto com zero violações detectadas de RF-15, superando o **B5** estrito (68,3%; McNemar $p = 6{,}0 \times 10^{-7}$) e o **B3** (80,8%; $p = 0{,}0041$). A principal limitação é o uso de benchmark sintético e métricas determinísticas para fundamentação — a validação humana independente da T5 (#190) e o estudo com usuários (#47) permanecem em trilhas dedicadas.

## 1. Problema e público

A pesquisa da F1, com 21 respondentes, mostra a dificuldade de conferir a conta de luz
([síntese da pesquisa](../produto/sintese-pesquisa-usuarios.md)):

- 57,1% não conseguem compreender facilmente como os valores foram calculados;
- 90,5% comparam a fatura atual com contas anteriores quando têm dúvida;
- 85,7% usariam um aplicativo gratuito que apresentasse possíveis divergências com explicações e fontes
  oficiais.

A amostra é de conveniência e concentrada no Distrito Federal e no Entorno, então esses números indicam
o problema, sem representatividade estatística.

O Fatura Aberta é uma ferramenta acadêmica e informativa. Ele confere a conta e cita a norma, e
encaminha as dúvidas para a distribuidora, o Procon-DF ou a Defensoria Pública
([fronteira jurídica](../conformidade/fronteira-juridica.md)).

## 2. Proposta: conferência com nível de evidência

| Nível | O que sustenta o achado |
|---|---|
| **A** | Conta feita com os dados da própria fatura (motor determinístico) |
| **B** | Comparação com a tabela oficial da ANEEL vigente no mês |
| **C** | Referência normativa citada, ou abstenção quando não há dispositivo vigente |

O contrato `Achado` v1.1 prevê cinco categorias e um registro auditável. O motor registra a regra
aplicada, o cálculo quando houver valores comparáveis e as limitações dos níveis A e B. No nível B,
registra também a data de obtenção da tabela. Após a integração do
[#272](https://github.com/grupo-8-residencia/Fatura-Aberta/pull/272), os achados gerados no nível C
trazem categoria, regra, data da consulta ao corpus e limitações nos caminhos auditado, extrativo
e de abstenção. O campo de cálculo fica vazio no nível C.

O RF-15 restringe a linguagem de conclusão automática. O verificador contextual em três níveis
(permitido, exige revisão e proibido) reduz o risco de emitir qualificações jurídicas, instruções de
inadimplemento, chancela integral da conta ou estimativas de valor a receber. A seção 5.8 registra os
resultados e as limitações observadas.

A jornada completa — envio do PDF ou foto, confirmação humana dos campos extraídos, conferência com
cartões por nível de evidência e perguntas normativas — está ilustrada nas capturas versionadas da
[demonstração da S6](../operacao/demo-s6.md) e no
[roteiro de apresentação da S7](../operacao/roteiro-apresentacao-s7.md).

## 3. Arquitetura

Resumo da [visão geral](../arquitetura/index.md) e da [stack](../arquitetura/stack.md): leitura do PDF
ou da foto, confirmação dos campos pela pessoa usuária, motor de regras (níveis A e B), RAG com filtro
de vigência e quatro agentes (Pesquisador, Analista, Auditor e Comunicador) para a parte normativa.

| Decisão | Status em 09/12/2026 |
|---|---|
| [ADR-001](../arquitetura/decisoes/adr-001-escopo-mvp-concorrentes.md) Escopo do MVP | proposta consolidada para o MVP B1 Neoenergia Brasília |
| [ADR-002](../arquitetura/decisoes/adr-002-llm-local.md) LLM local (Ollama) | aceita (S3–S7) |
| [ADR-003](../arquitetura/decisoes/adr-003-modelo-produto.md) Modelo do produto | proposta consolidada (serviço público extrativo + LLM local opcional) |
| [ADR-004](../arquitetura/decisoes/adr-004-leitura-de-foto.md) Leitura de foto ([#294](https://github.com/grupo-8-residencia/Fatura-Aberta/pull/294)) | No-Go na homologação real (9 candidatas < 40); OCR Tesseract + confirmação obrigatória em operação; `qwen2.5vl:3b` preservado como opção local |

O perfil padrão da imagem do Render é o extrativo. O OpenRouter gratuito é opcional e pode ser ativado
para perguntas avulsas sobre normas públicas sem enviar dados pessoais de faturas.
[Configuração do Render](../operacao/deploy-observabilidade-carga.md#ativar-openrouter-gratuito-no-render)

## 4. Protocolo experimental

O protocolo completo está em [Avaliação: protocolo B1–B5](index.md) e [Métricas](metricas.md).

- **Dados:** golden set congelado com 120 perguntas regulatórias e 200 faturas sintéticas, com
  manifesto SHA-256 (`dados/golden-set/checksums.sha256`) verificado antes de cada rodada.
- **Estatística:** IC de 95% por bootstrap percentil (B = 10.000, semente 42) e teste de McNemar nas
  comparações pareadas (α = 0,05, reportando qui-quadrado de Edwards e p-valor exato binomial).
- **Juiz LLM:** só vale se o Kappa de Cohen contra anotação humana for ≥ 0,75; permaneceu desligado
  após reprovação na S3 (seção 5.9).

O protocolo B1–B5 define o **B1** como motor determinístico e o **B2** como LLM com RAG sem filtro de
vigência. O **B3** filtra a vigência na busca RAG e passa as saídas do motor ao LLM. O **B4** redige
com o Analista Normativo e o **B5** acrescenta o Auditor determinístico com abstenção forçada.
[Definições do protocolo](index.md)

Na evolução entre as sprints:

- Na primeira rodada da S3, B2 e B3 designavam variantes de recuperação sem LLM; na rodada final da S3,
  **T1** correspondeu a LLM sem RAG, **T2** a RAG extrativo sem LLM, **T3** a B2 e **T4** a B3
  ([Relatório S3](relatorio-s3-final.md#os-quatro-testes)).
- Na S4 e na rodada final da S7, **T5** combina os quatro agentes do produto e aciona o extrato do
  Pesquisador (**T2**) como reserva sempre que o Auditor barra o rascunho do Analista
  ([Relatório S4](relatorio-s4.md#rodada-t5-sistema-multiagentes-corpus-de-39-dispositivos)).

## 5. Resultados

### 5.1 Motor de nível A (S2)

Nenhum falso alarme nas 118 faturas corretas, e 112 de 112 erros injetados detectados
([resultados da S2](resultados.md)). Os tipos de erro injetados são os que o próprio motor checa, então a
detecção é alta por construção. O que o gate mede é a ausência de falso alarme.

### 5.2 Recuperação da norma vigente (S2 e S3)

`recall@5` de 1,000 [1,000; 1,000] nas 30 perguntas do gate da S2 ([resultados](resultados.md)). No
conjunto de 103 perguntas respondíveis, parte dos ajustes da recuperação usou os erros do próprio
conjunto; a checagem complementar fora da amostra (`avaliacao/resultados/s3-perguntas-novas-out-of-sample.json`)
e o [fechamento dos débitos S2/S3](fechamento-debitos-s2-s3.md) acompanham esses números para separar
desempenho ajustado de generalização.

### 5.3 LLM × RAG (S3)

Fonte: [Relatório S3](relatorio-s3-final.md) (corpus de 28 dispositivos).

| Braço | Perguntas (n = 120), acerto [IC 95%] |
|---|---|
| T1, LLM sem RAG | 13,3% [7,5; 20,0] |
| T2, RAG sem LLM (extrativo) | **83,3% [76,7; 90,0]** |
| T4 (B3), LLM + RAG com vigência | 78,3% [70,8; 85,8], com 16 respostas inválidas |

Nas 200 faturas da S3, o motor determinístico (**B1**) acertou 100,0% (com a ressalva do item 5.1).
Entre os braços com LLM, o T3 (B2) acertou 79,0%, o T1 75,5% e o T4 (B3) 53,5%, porque se absteve em
93 faturas.

### 5.4 Agente único × Auditor (S4)

Fonte: [Relatório S4](relatorio-s4.md) (corpus de 28 dispositivos).

| | B4 | B5 |
|---|---|---|
| Acerto [IC 95%] | **91,7% [86,7; 95,8]** | 77,5% [70,0; 85,0] |
| Respostas com afirmação sem suporte | 15,0% [9,2; 21,7] | 0% (por construção) |

McNemar: 17 perguntas só o B4 acerta e 0 só o B5; p exato = 1,5×10⁻⁵. O gate exigia reduzir afirmações
sem suporte sem perder correção. **O B5 foi reprovado**, e esse resultado negativo entra no relatório.

### 5.5 Sistema multiagentes do produto (T5, S4)

Fonte: [Relatório S4](relatorio-s4.md), rodada de 18/11/2026 com corpus de 39 dispositivos (antes do
endurecimento do RF-15 contextual e da verificação de lastro por frase da S6).

| Braço | Acerto [IC 95%] | Abstenção |
|---|---|---|
| B4 | 90,0% [84,2; 95,0] | 20,0% |
| B5 | 76,7% [69,2; 84,2] | 34,2% |
| T2 | 91,7% [86,7; 96,7] | 11,7% |
| **T5** | **93,3% [88,3; 97,5]** | 11,7% |

O T5 superou o B5 (p = 8,8×10⁻⁵), sem diferença estatisticamente significativa frente ao B4 (p = 0,34)
nem ao T2 (p = 0,50). Nas 200 faturas sintéticas da S4 (`avaliacao/resultados/s4-t5-faturas.json`), o
T5 preservou **100,0% [100,0%; 100,0%]** de acerto de veredito, **0,0%** de falso alarme, **0**
alterações de veredito do motor e **0** violações de RF-15 em 284 itens explicados (18 `analista_auditado`,
66 `pesquisador_extrativo`, 200 `abstencao`).

### 5.6 Rodada final B1–B5 (S7)

A rodada final da S7 consolidou **todos os cinco baselines do protocolo (B1–B5)** e as duas políticas do
produto (**T2** extrativa e **T5** multiagente) sobre o **mesmo corpus congelado de 39 dispositivos
(78 trechos)**, o **mesmo golden set congelado** e o **código endurecido da S6/S7** (classificador
contextual RF-15 em três níveis dos PRs #272/#280/#300 e checagem de lastro por frase no Auditor).

Artefatos versionados: `avaliacao/resultados/s7-comparacao-final.json`,
`avaliacao/resultados/s7-rodada-final-perguntas.json` e
`avaliacao/resultados/s7-rodada-final-faturas.json`.

#### Tabela principal — Perguntas regulatórias (n = 120) e Motor determinístico (B1, n = 200 faturas)

| Baseline | Escopo | Acerto [IC 95%] | Sem suporte [IC 95%] | Abstenção [IC 95%] | Fora de vigência | RF-15 | Latência p50 / p95 |
|---|---|---|---|---|---|---|---|
| **B1** (Motor determinístico) | 200 faturas | **100,0% [100,0; 100,0]** | 0,0% *(determinístico)* | 0,0% [0,0; 0,0] | 0 | 0 | 0,0001 s / 0,0003 s |
| **B2** (LLM + RAG s/ vigência) | 120 perguntas | 76,7% [69,2; 84,2] | 60,8% [51,7; 69,2] | 2,5% [0,0; 5,8] | **11** (9,2%) | 16 (13,3%) | 40,11 s / 84,95 s |
| **B3** (LLM + RAG c/ vigência) | 120 perguntas | 80,8% [73,3; 87,5] | 52,5% [43,3; 61,7] | 6,7% [2,5; 11,7] | **0** (0,0%) | 17 (14,2%) | 40,11 s / 84,95 s |
| **B4** (Analista s/ Auditor) | 120 perguntas | 90,0% [84,2; 95,0] | 24,2% [16,7; 32,5] | 20,0% [13,3; 27,5] | 0 (0,0%) | 18 (15,0%) | 13,81 s / 25,54 s |
| **B5** (Analista + Auditor estrito) | 120 perguntas | 68,3% [60,0; 76,7] | 0,0% *(por construção)* | 44,2% [35,0; 53,3] | 0 (0,0%) | 0 (0,0%) | 13,81 s / 25,54 s |
| **T2** (Pesquisador extrativo) | 120 perguntas | 91,7% [86,7; 96,7] | 0,0% *(extrativo)* | 11,7% [6,7; 17,5] | 0 (0,0%) | 0 (0,0%) | 0,0035 s / 0,0045 s |
| **T5** (Produto multiagentes) | 120 perguntas | **93,3% [88,3; 97,5]** | 0,0% *(por construção)* | 11,7% [6,7; 17,5] | 0 (0,0%) | **0** (0,0%) | 13,81 s / 25,54 s |

Notas de leitura da tabela:

- **B1** aplica-se apenas à conferência aritmética das 200 faturas sintéticas (`100,0%` de detecção nas
  faturas com anomalia e `0,0%` de falso alarme nas 118 faturas corretas); não responde perguntas
  regulatórias abertas. Nas 200 faturas sintéticas com agentes, a rodada congelada da S4
  (`avaliacao/resultados/s4-t5-faturas.json`) manteve 100,0% [100,0; 100,0] de acerto de veredito e
  zero violações de RF-15; `avaliacao/rodada_s7_final.py --etapa completa` permite reexecutar também
  B2, B3 e T5 sobre as 200 faturas no mesmo comando.
- A coluna **Sem suporte** foi avaliada com o **mesmo Auditor determinístico** (`COBERTURA_MINIMA = 0,60`,
  lastro por frase, números, vigência e RF-15 contextual) em todos os braços de perguntas. Em B2 e B3,
  além da ausência de lastro literal (60 e 55 casos), ocorreram 9 e 14 respostas com JSON inválido,
  respectivamente.
- A taxa **0,0% por construção** em B5 e T5 decorre do fato de o próprio Auditor filtrar as saídas com
  as mesmas regras determinísticas; a avaliação independente dessa taxa é tratada na rubrica da
  [#190](rubrica-fundamentacao-t5.md).
- Em **B4/B5/T5**, o Analista foi chamado em 106 das 120 perguntas (14 ficaram abaixo do limiar de
  recuperação `0,30` e abstiveram-se sem chamar o LLM). Considerando apenas as 106 chamadas ao LLM,
  a latência de geração registrada pelo `gpt-oss:20b` foi `p50 = 15,28 s` e `p95 = 25,87 s`. No **T5**,
  das 120 perguntas, **67** saíram de `analista_auditado`, **39** de `pesquisador_extrativo` e **14** de
  `abstencao`.

!!! warning "Todas as respostas do LLM desta rodada vieram do cache"
    O JSON bruto registra `do_cache = true` em 120 de 120 respostas do **B2**, 120 de 120 do **B3** e
    nas 106 chamadas do **Analista** (as outras 14 perguntas abstiveram-se antes do LLM). Portanto:

    - as latências do LLM são as durações gravadas quando cada resposta foi gerada, não medidas na
      execução de 09/12;
    - **B2** e **B3** compartilham 108 das 120 chamadas (mesmo contexto), e por isso têm latências
      idênticas;
    - **B4**, **B5** e **T5** compartilham as mesmas chamadas do Analista, e por isso têm latências
      idênticas.

#### Comparações pareadas (McNemar e diferença bootstrap, n = 120 perguntas)

| Comparação | Diferença de acerto [IC 95%] | Discordantes (só o 1º acerta / só o 2º acerta) | χ² Edwards | p exato | Significativo (α = 0,05)? |
|---|---|---|---|---|---|
| **B3 × B2** | +4,2 p.p. [0,0; +8,3] | 6 / 1 | 2,29 | 0,125 | Não (mas zera citações fora de vigência: 11 → 0) |
| **B5 × B4** | −21,7 p.p. [−29,2; −14,2] | 1 / 27 | 22,32 | 2,2×10⁻⁷ | **Sim** (queda de acerto por abstenção forçada) |
| **T5 × B5** | +25,0 p.p. [+15,8; +34,2] | 34 / 4 | 22,13 | 6,0×10⁻⁷ | **Sim** (reserva extrativa recupera o acerto) |
| **T5 × B3** | +12,5 p.p. [+4,2; +20,8] | 20 / 5 | 7,84 | 0,0041 | **Sim** (T5 supera LLM + RAG com vigência) |
| **T5 × B4** | +3,3 p.p. [−1,7; +8,3] | 7 / 3 | 0,90 | 0,344 | Não (mesmo acerto, eliminando 18 violações RF-15) |
| **T5 × T2** | +1,7 p.p. [0,0; +4,2] | 2 / 0 | 0,50 | 0,500 | Não (diferença não significativa; clareza redacional não é medida nesta rodada e fica para a [#190](rubrica-fundamentacao-t5.md) e a [#47](https://github.com/grupo-8-residencia/Fatura-Aberta/issues/47)) |

#### Proveniência e metadados da rodada final S7

| Campo | Valor registrado em `s7-comparacao-final.json` |
|---|---|
| Data UTC | `2026-12-09T19:10:49Z` |
| Commit base | `f4f150e` (branch `feat/48-s7-rodada-final-relatorio` a partir de `origin/dev`) |
| Modelo gerador e digest | Ollama `gpt-oss:20b` (`17052f91a42e`), temperatura `0,0`, semente `42`, `think=low` |
| Juiz LLM | desligado (reprovado na calibração S3, κ ≤ 0,164) |
| Manifesto do golden set (`checksums.sha256`) | `87aae5275aad9c9f3a73ea4e33abe5dbea3cd6800431cf1ca094db32bd40f453` |
| Corpus normativo (`corpus_b1.json`, 39 dispositivos / 78 trechos) | `a1007db1395797654060b88a4584f09baebe2cf7528c4edd8eda65ce30e4141b` |
| SHA-256 de `s7-rodada-final-perguntas.json` | `0485c31cd7b393ab351ebe997c0a377a2cb14da1226af6e4280f74c968461e0a` |
| SHA-256 de `s7-rodada-final-faturas.json` | `75e46c20618e91f49730fd4923b4bb02b54d7bbf7dc05697af9e41292de4ed39` |
| Máquina | Apple M4 (arm64), 24,0 GB RAM, macOS Darwin 27.0.0, Python 3.12.14 |
| Reamostragem | Bootstrap percentil `B = 10.000`, `seed = 42` |

### 5.7 Leitura de documentos (S5)

- **PDF digital:** parser determinístico (`packages/extracao/src/fa_extracao/parser.py`) validado na
  bateria de PDFs sintéticos e estruturado sobre 1 PDF real mapeado na F4; limitações de layout (apenas
  Neoenergia Brasília, grupo B1) e limites de entrada (5 MB, 5 páginas, 30 s) registrados no
  [Relatório S5](relatorio-s5.md).
- **Foto sintética:** os 6 campos-chave foram lidos em 40 de 40 fotos com `qwen2.5vl:3b` e `qwen2.5vl:7b`
  ([acurácia da leitura de foto](acuracia-fotos.md)). Como as fotos são sintéticas e mais limpas que
  fotos de celular, 100% não comprova desempenho em fotos reais. Os 40 de 40 são da medição de 27/11; a remedição de
  09/12 com o prompt atual da `dev` está registrada na [#294](https://github.com/grupo-8-residencia/Fatura-Aberta/pull/294) e na [#41](https://github.com/grupo-8-residencia/Fatura-Aberta/issues/41) e pode divergir em campos como o ICMS.
- **Foto real na rodada de 02/12 e decisão do gate (#40, #41, #294):** o ensaio exploratório com até 9 fotos reais
  candidatas ficou abaixo do mínimo de 40 fotos exigido pelo gate — o Tesseract não obteve leitura
  completa em nenhuma das 9 fotos e o `qwen2.5vl:3b` acertou o mês em 5/7 e o total em 4/7 (mediana
  42,25 s). A [ADR-004](../arquitetura/decisoes/adr-004-leitura-de-foto.md) registrou **No-Go para
  homologação** da leitura de foto por amostra insuficiente, mantendo no serviço público o OCR Tesseract
  com confirmação humana obrigatória e preservando o `qwen2.5vl:3b` como opção local.

Na S7, o reteste das mesmas nove fotos recuperou sete meses e sete totais corretos.
O consumo foi preenchido em três fotos, e outras tantas forneceram a linha completa do
ICMS. Os dois novos consumos e os nove valores tributários foram conferidos com o impresso.
Uma fatura seguiu à análise e oito devolveram campos parciais. A meta de produção depende
de um lote independente de 40 fotos com gabarito.
[Reteste do OCR na S7](relatorio-s5.md#rodada-s7-nas-mesmas-nove-fotos) · [Critérios de homologação](acuracia-fotos.md#amostra-de-homologacao)

### 5.8 Linguagem (RF-15)

A evolução do verificador RF-15 avançou em três ciclos integrados à `dev`:

1. [#272](https://github.com/grupo-8-residencia/Fatura-Aberta/pull/272) introduziu a classificação
   contextual em três níveis (permitido, exige revisão e proibido) e o registro auditável nos achados de
   nível C.
2. [#280](https://github.com/grupo-8-residencia/Fatura-Aberta/pull/280) ampliou a cobertura contra
   paráfrases vedadas, incorporou 176 casos de regressão (cinco rodadas de 152 casos + lote retido de
   24 casos) e passou a exigir cobertura de lastro **por frase** no Auditor.
3. [#300](https://github.com/grupo-8-residencia/Fatura-Aberta/pull/300) corrigiu os dois escapes finais
   da revisão do #280 e entregou o avaliador determinístico `avaliacao/avaliar_rf15_retida.py` para
   auditar em um comando qualquer amostra humana congelada por SHA-256.

Na rodada final S7 (seção 5.6), o verificador atualizado identificou **18 violações de RF-15** nos
rascunhos livres do **B4** (antes eram apenas 2 com o filtro léxico da S4), e o Auditor + política **T5**
mantiveram **0 violações** nas 120 perguntas com `112/120 = 93,3%` de acerto (o T5 errou 3 perguntas que o B4 acertou e acertou 7 que o B4 errou). O aceite
final da [#195](https://github.com/grupo-8-residencia/Fatura-Aberta/issues/195) depende ainda da
execução e conferência sobre uma amostra inédita de autoria e rotulagem exclusivamente humanas
(`avaliacao/anotacao/coleta-rf15.txt`).

### 5.9 Calibração do juiz LLM

O critério de κ ≥ 0,75 **não foi atingido**: κ = 0,029 em 39 itens (13/11) e κ = 0,164 depois da
recalibração (18/11) ([resultados](resultados.md)). Por isso, o juiz LLM permaneceu **desligado** na S4
e na rodada final da S7, e a taxa de afirmações sem suporte nos baselines usa verificações
determinísticas do Auditor (com avaliação humana independente especificada na
[rubrica da #190](rubrica-fundamentacao-t5.md)).

### 5.10 Desempenho e custo

- **Custo:** as chamadas ao OpenRouter gratuito custaram US$ 0,00, com teto de preço zero
  ([deploy, observabilidade e carga](../operacao/deploy-observabilidade-carga.md)).
- **Jornada local da S6 ([#279](https://github.com/grupo-8-residencia/Fatura-Aberta/pull/279),
  integrado):** com `qwen2.5:3b` local, a API registrou 12,75 s no primeiro `POST /perguntar` (carga a
  frio) e 3,85 s na repetição com o modelo aquecido, sem cache de resposta.
- **Benchmark de latência dos agentes ([#270](https://github.com/grupo-8-residencia/Fatura-Aberta/pull/270),
  integrado):** em `POST /analisar` com `qwen2.5:1.5b` aquecido em um Apple M4, o p95 foi de 3,512 s na
  GPU Metal e 7,339 s na CPU, com zero timeouts em 20 requisições por modo
  ([Relatório de latência da S6](relatorio-s6-latencia-agentes.md)).
- **Rodada final (S7, Ollama local):** com `gpt-oss:20b`, o modo extrativo **T2** respondeu em `p50 = 3,5 ms` /
  `p95 = 4,5 ms`, enquanto **B4/B5/T5** registraram `p50 = 13,81 s` / `p95 = 25,54 s` (redução de ~65%
  na mediana frente a **B2/B3** em `40,11 s`). A causa da diferença não foi isolada nesta rodada; as 14
  abstenções por limiar do Pesquisador não chamam o LLM e o prompt do Analista é menor, mas nenhum dos
  dois efeitos foi medido separadamente. Todas as latências vêm do cache (ver nota na seção 5.6).

### 5.11 Estudo com usuários (S7)

!!! note "Escopo da frente F1 (#47)"
    O protocolo, o termo de consentimento e a validação técnica do estudo com 8 a 12 participantes
    estão conduzidos separadamente pela frente F1 na
    [#47](https://github.com/grupo-8-residencia/Fatura-Aberta/issues/47) (PR #301). Os achados
    empíricos com usuários não foram inventados neste relatório técnico e serão incorporados ao
    documento assim que a coleta da #47 for concluída.

## 6. Discussão

Os resultados da rodada final S7 respondem diretamente às perguntas de pesquisa do projeto:

1. **O que o motor determinístico (B1) e o RAG extrativo (T2) resolvem sozinhos, e o que o LLM acrescenta?**
   Nos cálculos objetivos da conta (nível A), o motor determinístico **B1** resolve 100% das 200 faturas
   sintéticas em menos de 1 ms e com zero falsos alarmes — enquanto o uso direto de LLM sobre faturas (S3)
   degradou o acerto para 53,5%–79,0%. Nas 120 perguntas regulatórias, o **T2** (RAG híbrido extrativo
   com filtro de vigência, sem LLM) já atinge **91,7% [86,7; 96,7]** de acerto em `3,5 ms` e com zero
   violações de RF-15. O LLM auditado (**T5**) não altera significativamente o acerto estatístico sobre o
   T2 (`93,3%` vs `91,7%`, McNemar $p = 0{,}50$), mas acrescenta redação contextualizada e adaptada à
   persona em **67 das 120 perguntas** (`55,8%`) mantendo a rastreabilidade de citações. Isso justifica
   a decisão arquitetural da ADR-003: operar o serviço público gratuito em modo extrativo (**T2**) por
   padrão e oferecer a redação por LLM (**T5**) como camada opcional.

2. **Por que o filtro temporal (B3) e o endurecimento do Auditor (B5) têm efeitos opostos na cobertura — e como o T5 resolve o dilema?**
   Entre **B2** e **B3**, filtrar por vigência eliminou integralmente as **11 citações a normas
   revogadas** (como a REN 414/2010), elevando o acerto em perguntas de vigência de `8,3%` para `50,0%`
   (e o acerto global de `76,7%` para `80,8%`). Já entre **B4** e **B5**, o endurecimento do Auditor na
   S6/S7 (RF-15 contextual + cobertura por frase) expôs **24,2%** de respostas problemáticas no B4
   (incluindo **18 violações de RF-15**, frente a 3 detectadas na S4, conforme o [relatório da S4](relatorio-s4.md)). Quando o Auditor estrito
   força abstenção total (**B5**), a taxa de abstenção salta para `44,2%` e o acerto cai drasticamente
   para **68,3%** ($p = 2{,}2 \times 10^{-7}$). A política **T5** quebra esse trade-off: ao acionar o
   extrato fiel do Pesquisador como reserva para os 39 rascunhos barrados (em vez de silenciar), ela
   recupera **+25,0 pontos percentuais** sobre o B5 ($p = 6{,}0 \times 10^{-7}$), supera significativamente
   o B3 (+12,5 p.p., $p = 0{,}0041$) e mantém **93,3%** de acerto com zero violações detectadas de RF-15.

3. **Alinhamento com o problema inicial e fronteiras pendentes:**
   A arquitetura entrega explicação normativa auditável e conferência matemática sem custo de API,
   endereçando a dificuldade relatada por 57,1% dos respondentes da pesquisa inicial. A validação final
   com consumidores reais permanece dependente do fechamento do estudo de usabilidade (#47), da amostra
   humana inédita do RF-15 (#195) e da anotação humana dupla da fundamentação da T5 (#190).

## 7. Limitações e ameaças à validade

- **Dados sintéticos:** as 200 faturas e as 40 fotos do benchmark são sintéticas, e os erros injetados
  são os mesmos verificados pelo motor determinístico.
- **Golden set da própria equipe:** as 120 perguntas foram elaboradas pela equipe a partir do corpus, e
  parte dos ajustes de recuperação da S2/S3 utilizou erros observados no mesmo conjunto (mitigado
  parcialmente pela bateria *out-of-sample* da S3).
- **Juiz LLM não calibrado** (seção 5.9, κ ≤ 0,164) — permanece desligado.
- **Afirmações sem suporte "por construção":** o B5 e o T5 só publicam texto aprovado pelas mesmas
  regras determinísticas que medem "sem suporte"; erros factuais que passem por essas regras exigem
  avaliação humana independente ([rubrica #190](rubrica-fundamentacao-t5.md)).
- **Foto real sem homologação:** resultado No-Go na S5 por amostra real insuficiente (#41 / #294).
- **RF-15 automático não é garantia absoluta:** paráfrases inéditas podem escapar ao classificador
  baseado em regras; a validação final exige amostra humana cega (#195).
- **Estudo com usuários (#47) ainda em condução pela F1** e pesquisa inicial baseada em amostra de
  conveniência (21 respondentes).
- **Modelo da rodada × modelo da demonstração:** os 93,3% do T5 foram medidos com `gpt-oss:20b`
  (ADR-002). A jornada local e o plano offline usam `qwen2.5:3b` e o Render usa o modo extrativo, e o
  acerto medido aqui não se transfere automaticamente para esses modelos.
- **Latência medida em hardware restrito** (Apple M4 / ambiente local de desenvolvimento).

## 8. Conformidade, privacidade e segurança

- [RIPD](../conformidade/ripd.md) e [política de dados](../conformidade/politica-de-dados.md): fatura
  real nunca entra no Git (barreira `scripts/bloquear_binarios.py` no CI e no pre-commit); o repositório
  contém apenas faturas sintéticas ou anonimizadas. As 15 faturas reais coletadas ficam em pasta privada
  com acesso restrito.
- [Recomendações jurídico-regulatórias](../conformidade/recomendacoes-juridico-regulatorias.md) aplicadas
  nas cinco categorias do contrato v1.1, na redação dos níveis A e B (#194) e no RF-15 contextual
  (#272, #280, #300).
- [Injeção de prompt por documento e pergunta](../seguranca/injecao-por-imagem.md): bateria adversarial
  de 10 casos verificada no CI.
- Limites de entrada, CSP, cabeçalhos de segurança e auditoria SCA (`pip-audit`, `npm audit`, `gitleaks`)
  executados a cada PR (#181).

## 9. Trabalhos futuros

1. **Coleta e homologação de fotos reais (#41):** reunir lote mínimo de 40 faturas reais fotografadas
   com consentimento formal para reavaliar o gate OCR × VLM em ambiente controlado.
2. **Regras tarifárias adicionais (#166):** rateio proporcional de bandeira tarifária em ciclos que
   cruzam dois meses, conferência de vencimento/juros/multa e análise de histórico de consumo impresso.
3. **Avaliação humana contínua (#190, #195, #47):** concluir a anotação dupla independente da política
   T5 sobre a amostra sorteada da rodada S7, executar a rodada humana cega do RF-15 e incorporar os
   achados do estudo de usabilidade.
4. **Expansão regulatória e multi-distribuidora:** estender parsers e tabelas ANEEL versionadas para
   outras concessionárias além da Neoenergia Brasília e avaliar modelos abertos leves com melhor
   desempenho em CPU.

## 10. Reprodutibilidade

### Comando único da rodada final S7 (#48)

```bash
# Reprodução completa (B1–B5, T2 e T5 no núcleo congelado: 200 faturas B1 + 120 perguntas B2–B5/T2/T5)
# Pré-requisito: Ollama em execução com `gpt-oss:20b` (digest 17052f91a42e)
FA_LLM_PROVEDOR=ollama uv run --locked python avaliacao/rodada_s7_final.py --etapa nucleo --paralelo 1

# Reprodução integral incluindo reexecução de B2, B3 e T5 também sobre as 200 faturas:
FA_LLM_PROVEDOR=ollama uv run --locked python avaliacao/rodada_s7_final.py --etapa completa --paralelo 1

# Recálculo determinístico offline (sem Ollama) de todas as métricas, ICs 95% e McNemar:
uv run --locked python avaliacao/rodada_s7_final.py --etapa metricas
```

### Comandos históricos das sprints anteriores (S2–S6)

```bash
# S2 — Motor de nível A e recuperação inicial (seções 5.1 e 5.2)
uv run --locked python avaliacao/medir_falso_alarme_s2.py
uv run --locked python avaliacao/medir_recall_s2.py

# S3 — LLM × RAG completo (seção 5.3)
FA_LLM_PROVEDOR=ollama uv run --locked python avaliacao/rodada_s3.py --etapa completa --paralelo 2 \
    --limite-faturas-llm-puro 200

# S4 — B4 × B5 × T5 em perguntas e faturas (seções 5.4 e 5.5)
FA_LLM_PROVEDOR=ollama uv run --locked python avaliacao/rodada_s4.py --etapa tudo
FA_LLM_PROVEDOR=ollama uv run --locked python avaliacao/rodada_s4_faturas.py

# S5 — Fotos sintéticas e bateria de injeção de prompt (seções 5.7 e 8)
uv run --locked pytest tests/seguranca/ -v

# S6 — Benchmark de latência dos agentes e validador de amostra RF-15 (seções 5.8 e 5.10)
uv run --locked python scripts/medir_latencia_agentes.py
uv run --locked python avaliacao/avaliar_rf15_retida.py avaliacao/fixtures/rf15-retida-s7.jsonl \
    --sha256 795f5be5d77bc609e3fda26cd2a59d308d1390092b91543fec2c9d67ff3faa8c \
    --data-referencia 2026-12-09 --saida /tmp/relatorio-rf15-regressao.md
```
