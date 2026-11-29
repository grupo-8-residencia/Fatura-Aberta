# ADR-001 — Escopo do MVP e concorrentes

| Campo | Informação |
|---|---|
| Status | Proposta — aguardando deliberação em reunião |
| Data de elaboração | 29/11/2026 |
| Responsável | Natália — Frente F1, Produto, Pesquisa e Conformidade |
| Decisores previstos | F1 e Tech Lead, em alinhamento com as demais frentes |
| Issue | #5 — S1 |

## 1. Contexto

O Fatura Aberta surge da necessidade de facilitar a compreensão e a conferência das faturas de energia elétrica por consumidores residenciais, especialmente aqueles que apresentam dificuldades na interpretação de tarifas, tributos, consumo e composição dos valores cobrados.

A proposta consiste em disponibilizar uma ferramenta acessível que combine extração automatizada de informações, cálculos determinísticos, recuperação de informações regulatórias e inteligência artificial para explicação dos resultados.

O projeto considera as restrições de desenvolvimento em sete sprints, a disponibilidade de dados, a Lei Geral de Proteção de Dados (LGPD), a política de retenção zero e os limites de atuação estabelecidos na documentação de fronteira jurídica.

## 2. Decisão proposta

Desenvolver um MVP voltado à conferência de faturas residenciais do Grupo B1 da Neoenergia Brasília.

### 2.1. Funcionalidades incluídas

- Recebimento de faturas em PDF ou imagem.
- Extração automatizada das informações necessárias à conferência.
- Nível A: verificações aritméticas dos dados da fatura.
- Nível B: comparação com parâmetros tarifários e fontes regulatórias aplicáveis.
- Nível C: apresentação de limitações e situações que necessitam de esclarecimentos adicionais.
- Explicações em linguagem acessível.
- Apresentação das evidências e fontes utilizadas.
- Abstenção explícita quando os dados forem insuficientes.
- Apoio à elaboração de pedidos administrativos de esclarecimentos.
- Tratamento de dados conforme os requisitos de privacidade do projeto.

### 2.2. Funcionalidades fora do escopo

- Consultoria jurídica individualizada.
- Declaração de ilegalidade ou fraude.
- Estimativa de restituição ou indenização.
- Protocolo automático de solicitações em nome do consumidor.
- Armazenamento permanente das faturas.
- Atendimento a todas as distribuidoras nacionais.
- Faturas do Grupo A e de micro ou minigeração distribuída.

## 3. Alternativas consideradas

| Alternativa | Vantagens | Desvantagens |
|---|---|---|
| Idec — Entenda sua Conta de Luz | Simulação do valor da conta, tributos e bandeiras; apresentação gráfica | Entrada manual, parâmetros de setembro de 2021 e ausência de conferência individualizada dos itens |
| Conta de Luz Justa | Comparação de tarifas e bandeiras, referências normativas, alertas e abstenção quando faltam dados | Entrada manual, ausência de conferência aritmética dos itens e dos tributos |
| Não construir uma nova solução | Menor custo e esforço de desenvolvimento | Permanência das limitações identificadas nas ferramentas avaliadas |
| Desenvolver o Fatura Aberta | Integração entre extração, conferência matemática, análise tarifária e explicação acessível | Maior complexidade técnica, necessidade de validação regulatória e controles de conformidade |

## 4. Metodologia do benchmarking

A avaliação comparativa foi realizada em 29/11/2026, utilizando cinco faturas sintéticas provenientes do arquivo `dados/benchmark/sinteticas/faturas_v0.jsonl`.

Foi selecionada uma fatura sem erro intencionalmente injetado e quatro faturas com diferentes divergências aritméticas.

As mesmas cinco faturas foram utilizadas nas duas ferramentas concorrentes, totalizando dez testes por combinação de fatura e ferramenta.

Os dados foram inseridos manualmente, respeitando os campos disponibilizados por cada solução. Os resultados observados foram registrados por meio de capturas de tela.

Nenhuma fatura real ou informação pessoal de consumidores foi utilizada nesses testes.

### 4.1. Faturas selecionadas

| Identificador | Consumo (kWh) | Referência | Total (R$) | Cenário |
|---|---:|---|---:|---|
| FA-SINT-001 | 74 | 03/2026 | 93,40 | Sem erro injetado |
| FA-SINT-016 | 304 | 01/2026 | 252,13 | Leituras divergentes do consumo |
| FA-SINT-017 | 116 | 07/2026 | 136,36 | Soma dos itens divergente do total |
| FA-SINT-018 | 294 | 05/2026 | 299,97 | Multiplicação incorreta em um item |
| FA-SINT-019 | 268 | 10/2026 | 320,74 | Divergência no cálculo do ICMS |

### 4.2. Referências matemáticas dos cenários

| Fatura | Resultado de referência |
|---|---|
| FA-SINT-001 | Soma dos itens igual a R$ 93,40 |
| FA-SINT-016 | Diferença de 19 kWh entre consumo faturado e diferença das leituras |
| FA-SINT-017 | Soma dos itens de R$ 130,23, com diferença de R$ 6,13 em relação ao total informado |
| FA-SINT-018 | Multiplicação esperada de R$ 22,40, frente ao valor informado de R$ 42,12 |
| FA-SINT-019 | ICMS esperado de R$ 56,95, frente ao valor informado de R$ 80,94 |

A ausência de erro injetado não representa garantia de compatibilidade da fatura sintética com as tarifas oficiais.

## 5. Concorrente 1 — Idec

**Ferramenta:** Entenda sua Conta de Luz.

**Versão:** setembro de 2021.

**Formato:** planilha Excel.

**Fonte:** https://idec.org.br/ferramenta/calculadora-da-conta-de-luz

A ferramenta permite simular o valor da conta a partir do consumo mensal, tarifa com ICMS, alíquota do ICMS, contribuição para iluminação pública e bandeira tarifária.

Como as faturas sintéticas não apresentam diretamente a tarifa com ICMS solicitada pela ferramenta, foram utilizadas estimativas obtidas a partir das tarifas sintéticas, considerando as respectivas alíquotas. Para faturas com faixas de consumo, utilizou-se uma tarifa média ponderada.

### 5.1. Dados de entrada

| Fatura | Consumo | Tarifa estimada com ICMS | ICMS | CIP (R$) | Bandeira |
|---|---:|---:|---:|---:|---|
| FA-SINT-001 | 74 | 1,10666667 | 25% | 12,00 | Vermelha 1 |
| FA-SINT-016 | 304 | 0,77870813 | 12% | 12,00 | Amarela |
| FA-SINT-017 | 116 | 0,94318182 | 12% | 12,00 | Vermelha 2 |
| FA-SINT-018 | 294 | 0,85042517 | 20% | 12,00 | Vermelha 2 |
| FA-SINT-019 | 268 | 1,10666667 | 25% | 12,00 | Amarela |

### 5.2. Resultados observados

| Fatura | Total sintético (R$) | Idec (R$) | PIS/COFINS (R$) | Bandeira (R$) | ICMS (R$) | Diferença dos totais (R$) |
|---|---:|---:|---:|---:|---:|---:|
| FA-SINT-001 | 93,40 | 101,28 | 3,88 | 3,11 | 25,32 | 7,88 |
| FA-SINT-016 | 252,13 | 265,83 | 11,01 | 5,41 | 31,90 | 13,70 |
| FA-SINT-017 | 136,36 | 138,70 | 5,51 | 10,45 | 16,64 | 2,34 |
| FA-SINT-018 | 299,97 | 306,84 | 12,84 | 28,38 | 61,37 | 6,87 |
| FA-SINT-019 | 320,74 | 328,30 | 13,72 | 5,32 | 82,07 | 7,56 |
| Prazo original | 27/11/2026 — Go condicional da S1 |

### 5.3. Análise dos resultados

A ferramenta apresentou resultados de simulação para as cinco faturas.

Entretanto, não disponibiliza campos para inserir as leituras do medidor, os valores individuais dos itens, a base de cálculo do ICMS ou o total original da fatura para conferência automatizada.

Consequentemente, não foram identificados automaticamente os quatro erros intencionalmente inseridos nas faturas sintéticas.

As diferenças entre os valores simulados e os totais das faturas não constituem evidência de cobrança incorreta, considerando as diferenças metodológicas, as tarifas estimadas e a versão da planilha.

## 6. Concorrente 2 — Conta de Luz Justa

**Formato:** aplicação web.

**Fonte:** https://conta-de-luz.appzila.net/

A ferramenta permite consultar tarifas residenciais por distribuidora e período, calcular o custo da energia antes dos tributos e comparar a tarifa e a bandeira declaradas pelo consumidor.

Foram utilizados a distribuidora Neoenergia Brasília, os respectivos meses de referência, os consumos e os totais das cinco faturas.

Nos testes complementares, informou-se a tarifa de R$ 0,83/kWh e a bandeira declarada nas faturas. Para FA-SINT-016 e FA-SINT-018, esse valor representa a tarifa da parcela excedente, não a totalidade das faixas tarifárias.

As datas exatas das leituras não estavam disponíveis no conjunto sintético. Assim, a ferramenta considerou o mês completo.

### 6.1. Resultados observados

| Fatura | Tarifa de referência (R$/kWh) | Energia com bandeira, antes dos tributos (R$) | Bandeira declarada | Bandeira apresentada | Demais componentes (R$) |
|---|---:|---:|---|---|---:|
| FA-SINT-001 | 0,82672 | 61,18 | Vermelha 1 | Verde | 32,22 |
| FA-SINT-016 | 0,82672 | 251,32 | Amarela | Verde | 0,81 |
| FA-SINT-017 | 0,82672 | 98,09 | Vermelha 2 | Amarela | 38,27 |
| FA-SINT-018 | 0,82672 | 248,60 | Vermelha 2 | Amarela | 51,37 |
| FA-SINT-019 | Indisponível para todo o ciclo | Não calculado | Amarela | Indisponível | Não calculado |

### 6.2. Achados

- Nos quatro primeiros cenários, a ferramenta considerou compatível a tarifa de R$ 0,83/kWh informada e apresentou diferenças entre as bandeiras declaradas e as bandeiras de referência.
- Na FA-SINT-016, apresentou um alerta adicional sobre a parcela da fatura não correspondente à energia, equivalente a 0,3% do total.
- Nos quatro primeiros testes, apresentou a REH nº 3.542/2025 como referência tarifária.
- Na FA-SINT-019, apresentou abstenção, informando que dez dias do período não possuíam cobertura tarifária na sua base e que não havia informação de bandeira para a competência.
- Não identificou especificamente os erros aritméticos injetados nas faturas.

### 6.3. Limitações

A ferramenta não realiza conferência individualizada dos itens da fatura, da base de cálculo do ICMS ou dos valores das leituras do medidor.

Os valores apresentados representam principalmente o custo da energia antes dos tributos, não sendo diretamente equivalentes aos totais simulados pelo Idec.

A indisponibilidade de informações no último teste representa uma limitação da base consultada pela ferramenta, não uma comprovação de ausência dessas informações nas fontes oficiais.

## 7. Matriz comparativa

| Funcionalidade | Idec | Conta de Luz Justa | Escopo do Fatura Aberta |
|---|---|---|---|
| Entrada manual | Sim | Sim | Complementar |
| Upload de fatura | Não | Não observado | Sim |
| Extração automatizada | Não | Não observado | Sim |
| Simulação do valor | Sim | Parcial | Conferência dos valores |
| Conferência aritmética dos itens | Não | Não | Sim |
| Conferência das leituras | Não | Não | Sim |
| Comparação tarifária | Não diretamente | Sim | Sim |
| Identificação de diferenças de bandeira | Não | Sim | Sim |
| Simulação de tributos | Sim | Não | Verificações delimitadas pelo escopo |
| Referências regulatórias por período | Não observadas | Sim | Sim |
| Abstenção explícita | Não avaliada | Sim | Sim |
| Explicações por inteligência artificial | Não observadas | Não observadas | Sim |

As funcionalidades atribuídas ao Fatura Aberta representam o escopo proposto. A matriz não constitui comprovação de superioridade de desempenho nem de implementação integral.

## 8. Justificativa da decisão proposta

Os testes demonstraram que as ferramentas avaliadas oferecem recursos relevantes para a compreensão das contas de energia elétrica.

O Idec atua principalmente na simulação do faturamento, enquanto o Conta de Luz Justa apresenta recursos de comparação tarifária, rastreabilidade normativa e abstenção.

Entretanto, não foi observada, nessas ferramentas, a identificação automatizada e individualizada dos erros aritméticos selecionados para o benchmarking.

A proposta do Fatura Aberta consiste em integrar essas capacidades a mecanismos de extração de documentos, conferência matemática determinística e explicação acessível, mantendo a rastreabilidade das informações e a fronteira jurídica do produto.

## 9. Consequências

### Positivas

- Maior transparência na apresentação dos resultados.
- Apoio à compreensão das faturas pelo consumidor.
- Possibilidade de identificação de divergências aritméticas e tarifárias.
- Redução da necessidade de preenchimento manual.
- Integração entre cálculos determinísticos e explicações acessíveis.

### Negativas e riscos

- Dependência da qualidade da extração das informações.
- Necessidade de atualização das fontes tarifárias.
- Possibilidade de falsos positivos em situações complexas de faturamento.
- Necessidade de testes contínuos de conformidade textual.
- Riscos relacionados à privacidade e ao tratamento de documentos.
- Limitações de representatividade decorrentes da utilização de cinco faturas sintéticas.

### Impactos no código, nos dados e nos prazos

- Manutenção dos contratos estruturados de faturas e achados.
- Integração dos componentes de extração, motor, agentes e interface.
- Versionamento das fontes tarifárias e regulatórias.
- Utilização de dados sintéticos nos testes automatizados.
- Preservação dos requisitos de retenção zero e conformidade.
- Priorização das funcionalidades essenciais dentro do prazo do Challenge 2.

## 10. Evidências e rastreabilidade

- Base sintética: `dados/benchmark/sinteticas/faturas_v0.jsonl`.
- Cinco testes executados no Idec.
- Cinco testes executados no Conta de Luz Justa, incluindo um resultado de abstenção.
- Capturas de tela dos resultados, mantidas pela responsável da F1.
- Fronteira jurídica: `docs/conformidade/fronteira-juridica.md`.
- RIPD: `docs/conformidade/ripd.md`.
- Issues relacionadas: #3, #4, #5, #169 e #178.

## 11. Situação da decisão

O benchmarking com os dois concorrentes selecionados foi realizado em 29/11/2026.

A recomendação da F1 é pelo desenvolvimento e manutenção do MVP do Fatura Aberta, considerando os diferenciais identificados e as limitações documentadas.

O status permanece como proposta até a deliberação formal em reunião, quando deverão ser registrados a data, os participantes e a decisão final da equipe.
