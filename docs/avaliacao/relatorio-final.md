# Relatório técnico final (S7)

!!! warning "Rascunho de estrutura (07/12/2026)"
    Esta página organiza o relatório final da S7 ([#48](https://github.com/grupo-8-residencia/Fatura-Aberta/issues/48)).
    Os números já publicados nas sprints anteriores aparecem com a página de origem. A #48 segue
    aberta até a execução da rodada final B1–B5 e a conclusão do relatório. Outras seções pendentes
    dependem do estudo com usuários ([#47](https://github.com/grupo-8-residencia/Fatura-Aberta/issues/47))
    ou de decisões da equipe.

## Resumo

!!! note "Pendente: escrever por último"
    Até 200 palavras: o problema, a abordagem (níveis de evidência, motor determinístico, RAG com
    vigência e agentes), os três resultados principais com intervalo de confiança e o limite principal.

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

O RF-15 restringe a linguagem de conclusão automática. O verificador reduz o risco de emitir
qualificações jurídicas ou estimativas de valor a receber. A seção 5.8 registra as limitações
observadas.

!!! note "Pendente"
    Uma figura da jornada (envio, confirmação, conferência e pergunta), reaproveitando as capturas da
    [demonstração da S6](../operacao/demo-s6.md) depois da gravação final da S7.

## 3. Arquitetura

Resumo da [visão geral](../arquitetura/index.md) e da [stack](../arquitetura/stack.md): leitura do PDF
ou da foto, confirmação dos campos pela pessoa usuária, motor de regras (níveis A e B), RAG com filtro
de vigência e quatro agentes (Pesquisador, Analista, Auditor e Comunicador) para a parte normativa.

| Decisão | Status em 07/12/2026 |
|---|---|
| [ADR-001](../arquitetura/decisoes/adr-001-escopo-mvp-concorrentes.md) Escopo do MVP | proposta |
| [ADR-002](../arquitetura/decisoes/adr-002-llm-local.md) LLM local (Ollama) | aceita para a S3 |
| [ADR-003](../arquitetura/decisoes/adr-003-modelo-produto.md) Modelo do produto | proposta |
| ADR-004 Leitura de foto ([#271](https://github.com/grupo-8-residencia/Fatura-Aberta/pull/271)) | proposta, em revisão |

O perfil padrão da imagem do Render é o extrativo. O OpenRouter é opcional e pode ser ativado
para perguntas avulsas sobre normas públicas.
[Configuração do Render](../operacao/deploy-observabilidade-carga.md#ativar-openrouter-gratuito-no-render)

!!! note "Pendente"
    Atualizar o status das ADRs depois da reunião da equipe.

## 4. Protocolo experimental

O protocolo completo está em [Avaliação: protocolo B1–B5](index.md) e [Métricas](metricas.md).

- **Dados:** golden set congelado com 120 perguntas regulatórias e 200 faturas sintéticas, com
  manifesto SHA-256 registrado a cada rodada.
- **Estatística:** IC de 95% por bootstrap percentil (B = 10.000, semente 42) e teste de McNemar nas
  comparações pareadas (α = 0,05).
- **Juiz LLM:** só vale se o Kappa de Cohen contra anotação humana for ≥ 0,75.

O protocolo B1–B5 define o B1 como motor determinístico e o B2 como LLM com RAG sem filtro de
vigência. O B3 filtra a vigência na busca RAG e passa as saídas do motor ao LLM. O B4 redige com o
Analista e o B5 acrescenta o Auditor. [Definições do protocolo](index.md)

Na primeira rodada da S3, a tabela histórica chama de B2 e B3 duas variantes de recuperação sem
LLM gerador, respectivamente sem e com filtro de vigência. Na rodada final da S3, T3 e T4
usaram geração e correspondem a B2 e B3 no protocolo. T1 usou apenas o LLM, e T2 usou RAG
extrativo. Na S4, T5 combinou os quatro agentes e usou o extrato do Pesquisador como reserva quando
o Auditor barrou o rascunho. Os resultados abaixo mantêm os rótulos de cada rodada.
[Primeira rodada da S3](resultados.md#s3-b1-b2-e-b3) ·
[Rodada final da S3](relatorio-s3-final.md#os-quatro-testes) ·
[T5 na S4](relatorio-s4.md#rodada-t5-sistema-multiagentes-corpus-de-39-dispositivos)

## 5. Resultados

### 5.1 Motor de nível A (S2)

Nenhum falso alarme nas 118 faturas corretas, e 112 de 112 erros injetados detectados
([resultados da S2](resultados.md)). Os tipos de erro injetados são os que o próprio motor checa, então a
detecção é alta por construção. O que o gate mede é a ausência de falso alarme.

### 5.2 Recuperação da norma vigente (S2 e S3)

recall@5 de 1,000 [1,000; 1,000] nas 30 perguntas do gate da S2 ([resultados](resultados.md)). No
conjunto de 103 perguntas, os números foram obtidos depois de ajustes guiados pelos erros do mesmo
conjunto. O relatório deve trazer junto a checagem fora da amostra publicada na mesma página.

### 5.3 LLM × RAG (S3)

Fonte: [Relatório S3](relatorio-s3-final.md).

| Braço | Perguntas (n = 120), acerto [IC 95%] |
|---|---|
| T1, LLM sem RAG | 13,3% [7,5; 20,0] |
| T2, RAG sem LLM (extrativo) | **83,3% [76,7; 90,0]** |
| T4, LLM + RAG com vigência | 78,3% [70,8; 85,8], com 16 respostas inválidas |

Nas 200 faturas, o motor determinístico acerta 100% (com a ressalva do item 5.1). Entre os braços com
LLM, o T3 acerta 79,0%, o T1 75,5% e o T4 53,5%, porque se abstém em 93 faturas.

### 5.4 Agente único × Auditor (S4)

Fonte: [Relatório S4](relatorio-s4.md).

| | B4 | B5 |
|---|---|---|
| Acerto [IC 95%] | **91,7% [86,7; 95,8]** | 77,5% [70,0; 85,0] |
| Respostas com afirmação sem suporte | 15,0% [9,2; 21,7] | 0% (por construção) |

McNemar: 17 perguntas só o B4 acerta e 0 só o B5; p exato = 1,5×10⁻⁵. O gate exigia reduzir afirmações
sem suporte sem perder correção. **O B5 foi reprovado**, e esse resultado negativo entra no relatório.

### 5.5 Sistema multiagentes do produto (T5, S4)

| Braço | Acerto [IC 95%] | Abstenção |
|---|---|---|
| B4 | 90,0% [84,2; 95,0] | 20,0% |
| B5 | 76,7% [69,2; 84,2] | 34,2% |
| T2 | 91,7% [86,7; 96,7] | 11,7% |
| **T5** | **93,3% [88,3; 97,5]** | 11,7% |

O T5 supera o B5 (p = 8,8×10⁻⁵), mas não difere de forma significativa do B4 (p = 0,34) nem do T2
(p = 0,50). Fonte: [Relatório S4](relatorio-s4.md), rodada de 18/11/2026 com corpus de 39 dispositivos.

### 5.6 Rodada final B1–B5 (S7)

!!! warning "Pendente: rodada final (#48)"
    | Baseline | Acerto [IC 95%] | Sem suporte | Abstenção | Fora de vigência | RF-15 | Latência p50/p95 |
    |---|---|---|---|---|---|---|
    | B1 | | | | | | |
    | B2 | | | | | | |
    | B3 | | | | | | |
    | B4 | | | | | | |
    | B5 | | | | | | |

    Registrar também: commit, hash do golden set, modelo e digest, data, máquina e o comando único de
    reprodução (critério de aceite da #48). Comparações pareadas com McNemar: B3 × B2 e B5 × B4.

### 5.7 Leitura de documentos (S5)

- **Foto sintética:** os 6 campos-chave lidos em 40 de 40 fotos com `qwen2.5vl:3b` e `qwen2.5vl:7b`
  ([acurácia da leitura de foto](acuracia-fotos.md)). As fotos são sintéticas e mais limpas que uma foto
  de celular, então 100% não prova acerto em foto real.
- **Foto real:** medição exploratória registrada na proposta da ADR-004 (#271).

!!! note "Pendente"
    Resultado da decisão da ADR-004 e da #41, e os números do PDF (relatório da S5).

### 5.8 Linguagem (RF-15)

O [#272](https://github.com/grupo-8-residencia/Fatura-Aberta/pull/272) integrou os três níveis de
classificação contextual (permitido, exige revisão e proibido). O Auditor rejeita os rascunhos nos
dois últimos níveis. Na checagem de 18 frases sintéticas, o classificador acertou as seis de cada
nível. O replay do T5 na S4 registrou 112 acertos em 120 perguntas e zero violações de RF-15
detectadas pelo verificador.

Em uma sondagem de revisão do commit `3b98dbf` com frases novas, o classificador marcou como
permitidas sete das 12 conclusões vedadas. O teste avaliou a classificação das frases, sem medir
quantas chegariam à resposta final. O RF-15 automático reduz o risco e ainda deixa passar
paráfrases vedadas.
[Sondagem da revisão](https://github.com/grupo-8-residencia/Fatura-Aberta/pull/272#pullrequestreview-6222349475)

!!! note "Pendente"
    A [#195](https://github.com/grupo-8-residencia/Fatura-Aberta/issues/195) segue aberta para medir
    falsos negativos em uma nova amostra cega, escrita e rotulada por outra pessoa. O aceite
    exige conferir as saídas públicas e registrar zero violações nas conclusões automáticas.
    A revisão de par pela Raissa foi dispensada para este fechamento.

### 5.9 Calibração do juiz LLM

O critério de κ ≥ 0,75 **não foi atingido**: κ = 0,029 em 39 itens (13/11) e κ = 0,164 depois da
recalibração (18/11) ([resultados](resultados.md)). Por isso, a medida de afirmações sem suporte usa
regras determinísticas, e não o juiz.

### 5.10 Desempenho e custo

- **Custo:** as chamadas ao OpenRouter gratuito custaram US$ 0,00, com teto de preço zero
  ([deploy, observabilidade e carga](../operacao/deploy-observabilidade-carga.md)).
- Na **jornada local da S6**, em uma máquina com `qwen2.5:3b`, a API registrou 12,75 s no primeiro
  `POST /perguntar` e 3,85 s na repetição com o modelo já carregado. As chamadas ao Ollama levaram
  12,74 s e 3,84 s, respectivamente, ambas sem cache de resposta. A demonstração está no
  [#279, pendente de integração](https://github.com/grupo-8-residencia/Fatura-Aberta/pull/279).
  [Log da primeira execução](https://github.com/grupo-8-residencia/Fatura-Aberta/blob/e0e2acde42ddb96199d90a85e1830cbed697af49/docs/assets/demo-s6/ollama-local/logs/api-1-primeira-subida.log) ·
  [Log após o reinício](https://github.com/grupo-8-residencia/Fatura-Aberta/blob/e0e2acde42ddb96199d90a85e1830cbed697af49/docs/assets/demo-s6/ollama-local/logs/api-2-depois-do-reinicio.log)
- O [#270](https://github.com/grupo-8-residencia/Fatura-Aberta/pull/270) publicou o **benchmark de
  latência** de `POST /analisar` com `qwen2.5:1.5b` aquecido. Em um Apple M4, o p95 foi de 3,512 s
  na GPU Metal e 7,339 s na CPU, com zero timeouts em 20 requisições por modo.
  [Relatório de latência da S6](relatorio-s6-latencia-agentes.md)

!!! note "Pendente"
    A equipe ainda precisa aprovar os limites de p95 propostos para repetir o benchmark, de até
    3,6 s na GPU Metal e 7,4 s na CPU.

### 5.11 Estudo com usuários (S7)

!!! warning "Pendente: estudo com 8 a 12 pessoas (#47)"
    Perfil das pessoas participantes, tarefas, taxa de conclusão, tempo, dificuldades observadas e o que
    mudou no produto por causa delas. Seguir o protocolo e o termo de consentimento da #47.

## 6. Discussão

!!! note "Pendente: escrever depois dos itens 5.6 e 5.11"
    Perguntas que esta seção precisa responder com os resultados:

    - O que o motor determinístico e o RAG extrativo resolvem sozinhos, e o que o LLM acrescenta como
      redator.
    - Por que o Auditor estrito reduziu o acerto (B5) e como o T5 recuperou isso com a resposta
      extrativa como reserva.
    - O que o estudo com usuários confirmou ou contrariou da pesquisa inicial.

## 7. Limitações e ameaças à validade

- **Dados sintéticos:** as faturas e as fotos do benchmark são sintéticas, e os erros injetados são os
  que o motor checa.
- **Golden set da própria equipe:** as perguntas foram escritas pela equipe a partir do corpus, e parte
  dos ajustes da recuperação usou os erros do mesmo conjunto.
- **Juiz LLM não calibrado** (item 5.9).
- **Afirmações sem suporte "por construção":** o B5 e o T5 só emitem o que passou nas mesmas regras que
  definem "sem suporte"; erros que passam nessas regras não são vistos pela métrica.
- **Foto real sem homologação** com um lote independente (#41).
- Na sondagem do **RF-15 contextual** (seção 5.8), conclusões vedadas escaparam quando apareceram
  em novas formulações.
- **Pesquisa inicial com amostra de conveniência** (21 pessoas).
- **Latência medida em poucas máquinas.**

## 8. Conformidade, privacidade e segurança

- [RIPD](../conformidade/ripd.md) e [política de dados](../conformidade/politica-de-dados.md): fatura
  real nunca entra no Git, e o repositório só tem faturas sintéticas ou anonimizadas. As 15 faturas
  reais coletadas para desenvolvimento ficam numa pasta privada, com acesso restrito.
- [Recomendações jurídico-regulatórias](../conformidade/recomendacoes-juridico-regulatorias.md) aplicadas
  nas categorias, na redação dos níveis A e B e no RF-15.
- [Injeção de prompt por documento e pergunta](../seguranca/injecao-por-imagem.md): bateria de 10 casos.
- Limites de entrada, de taxa e cabeçalhos de segurança (#181).

## 9. Trabalhos futuros

!!! note "Pendente: priorizar com a equipe"
    Candidatos: homologação de fotos reais, rateio da bandeira por ciclo, vencimento e histórico de
    consumo (#166), juiz LLM calibrado ou anotação humana completa, e outras distribuidoras além da
    Neoenergia Brasília.

## 10. Reprodutibilidade

Comandos já publicados:

```bash
uv run python avaliacao/medir_falso_alarme_s2.py    # 5.1
uv run python avaliacao/medir_recall_s2.py          # 5.2
FA_LLM_PROVEDOR=ollama uv run python avaliacao/rodada_s3.py --etapa completa --paralelo 2 \
    --limite-faturas-llm-puro 200                    # 5.3
```

!!! note "Pendente"
    O comando único da rodada final (#48) e os comandos da S4 e da S5.

## Quem escreve cada parte

Proposta para a reunião de 07/12/2026; prazos a confirmar com a equipe.

| Seção | Responsável | Prazo |
|---|---|---|
| 5.6 Rodada final B1–B5 e 10 Reprodutibilidade | F5 (#48) | qua 09/12 |
| 5.11 Estudo com usuários | F1 (#47) | qua 09/12 |
| 5.7 Leitura de documentos | F4 | qua 09/12 |
| 5.8 Linguagem (RF-15) | F5 (#195) | qua 09/12 |
| 5.10 Deliberação sobre as metas de latência | F5 e F6 (#188) | qua 09/12 |
| 3 e 9 (ADRs e trabalhos futuros) | equipe | qui 10/12 |
| Resumo e 6 Discussão | F5, com revisão de todas as frentes | qui 10/12 |
