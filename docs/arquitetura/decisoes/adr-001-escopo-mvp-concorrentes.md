# ADR-001 — Escopo do MVP e concorrentes

| Campo | Informação |
|---|---|
| Status | Proposta — aguardando deliberação em reunião |
| Data de elaboração | 29/11/2026 |
| Prazo original | 27/11/2026 — fim da S5, conforme Go condicional da S1 |
| Responsável | Natália Evelyn Maria dos Santos — F1, Produto, Pesquisa e Conformidade |
| Decisores previstos | F1 e Pedro, como Tech Lead, em alinhamento com as demais frentes |
| Issue | #5 — S1 |

## 1. Contexto

O Fatura Aberta surge da necessidade de facilitar a compreensão e a conferência das faturas de energia elétrica por consumidores residenciais, especialmente aqueles que apresentam dificuldades na interpretação de tarifas, tributos, consumo e composição dos valores cobrados.

A proposta consiste em disponibilizar uma ferramenta acessível que combine extração automatizada de informações, cálculos determinísticos, recuperação de informações regulatórias e inteligência artificial para explicação dos resultados.

O projeto considera as restrições de desenvolvimento em sete sprints, a disponibilidade de dados, a Lei Geral de Proteção de Dados (LGPD), a política de retenção zero estabelecida no RNF-01 e os limites de atuação definidos na documentação de fronteira jurídica.

Como parte das atividades previstas na Sprint 1, foi realizado um benchmarking com ferramentas concorrentes, utilizando cinco faturas sintéticas para avaliar suas funcionalidades, limitações e possibilidades de diferenciação do Fatura Aberta.

## 2. Decisão proposta

Desenvolver um MVP voltado à conferência de faturas residenciais do Grupo B1 da Neoenergia Brasília, priorizando a compreensão das informações pelo consumidor, a rastreabilidade das verificações e a segurança das conclusões apresentadas.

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
- Tratamento de dados conforme os requisitos de privacidade e conformidade do projeto.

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
| Conta de Luz Justa | Comparação de tarifas e bandeiras, referências normativas, alertas e abstenção quando faltam dados | Entrada manual e ausência de conferência aritmética individualizada dos itens e dos tributos |
| Não construir uma nova solução | Menor custo e esforço de desenvolvimento | Permanência das limitações identificadas nas ferramentas avaliadas |
| Desenvolver o Fatura Aberta | Integração entre extração, conferência matemática, análise tarifária e explicação acessível | Maior complexidade técnica, necessidade de validação regulatória e controles de conformidade |

## 4. Metodologia do benchmarking

A avaliação comparativa foi realizada em 29/11/2026, utilizando cinco faturas sintéticas provenientes do arquivo `dados/benchmark/sinteticas/faturas_v0.jsonl`.

Foi selecionada uma fatura sem erro intencionalmente injetado e quatro faturas com diferentes divergências aritméticas.

As mesmas cinco faturas foram utilizadas nas duas ferramentas concorrentes, totalizando dez combinações de fatura e ferramenta avaliadas.

Os dados foram inseridos manualmente, respeitando os campos disponibilizados por cada solução. Foram realizadas verificações complementares quando necessário, e os resultados observados foram registrados por meio de capturas de tela.

Nenhuma fatura real ou informação pessoal de consumidores foi utilizada nesses testes.

A seleção de dois concorrentes considerou a disponibilidade das ferramentas, a inclusão obrigatória do Idec e a complementaridade entre simulação de faturamento e conferência tarifária.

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
| FA-SINT-016 | Diferença entre as leituras de 323 kWh, frente ao consumo faturado de 304 kWh, resultando em uma divergência de 19 kWh |
| FA-SINT-017 | Soma dos itens de R$ 130,23, com diferença de R$ 6,13 em relação ao total informado |
| FA-SINT-018 | Multiplicação esperada de R$ 22,40, frente ao valor informado de R$ 42,12, resultando em uma diferença de R$ 19,72 |
| FA-SINT-019 | ICMS esperado de R$ 56,95, frente ao valor informado de R$ 80,94, resultando em uma diferença de R$ 23,99 |

Esses valores constituem referências matemáticas dos cenários sintéticos, não conclusões sobre a legalidade de cobranças reais.

A ausência de erro injetado não representa garantia de compatibilidade da fatura sintética com as tarifas oficiais.

## 5. Concorrente 1 — Idec

**Ferramenta:** Entenda sua Conta de Luz.

**Instituição:** Instituto Brasileiro de Defesa do Consumidor (Idec).

**Versão:** setembro de 2021.

**Formato:** planilha Excel.

**Fonte:** https://idec.org.br/ferramenta/calculadora-da-conta-de-luz

**Data de acesso e testes:** 29/11/2026.

A ferramenta permite simular o valor da conta a partir do consumo mensal, tarifa com ICMS, alíquota do ICMS, contribuição para iluminação pública e bandeira tarifária.

Como as faturas sintéticas não apresentam diretamente a tarifa com ICMS solicitada pela ferramenta, foram utilizadas estimativas obtidas a partir das tarifas sintéticas, considerando as respectivas alíquotas.

Para as faturas com diferentes faixas de consumo, foi utilizada uma tarifa média ponderada pelas quantidades de energia de cada faixa, calculada com base nas tarifas unitárias, sem incorporar o erro injetado no valor do item.

Essas estimativas foram utilizadas exclusivamente para viabilizar a simulação e não representam tarifas oficialmente homologadas pela ANEEL.

### 5.1. Dados de entrada

| Fatura | Consumo (kWh) | Tarifa estimada com ICMS (R$/kWh) | ICMS | CIP (R$) | Bandeira |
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

### 5.3. Avaliação individual

| Fatura | Resultado observado |
|---|---|
| FA-SINT-001 | Simulação realizada, com diferença de R$ 7,88 em relação ao total sintético |
| FA-SINT-016 | Simulação realizada, sem identificação específica da divergência entre leituras e consumo |
| FA-SINT-017 | Simulação realizada, sem identificação específica da divergência na soma dos itens |
| FA-SINT-018 | Simulação realizada, sem identificação específica da multiplicação incorreta |
| FA-SINT-019 | Simulação realizada, sem identificação específica da divergência no cálculo do ICMS |

### 5.4. Análise e limitações

A ferramenta apresentou resultados de simulação para as cinco faturas, incluindo estimativas de tributos, adicionais de bandeira tarifária e representação gráfica da composição da conta.

Entretanto, não disponibiliza campos para inserir os valores das leituras do medidor, os valores individuais dos itens, a base de cálculo do ICMS ou o total original da fatura para conferência automatizada.

Consequentemente, não foram identificados automaticamente os quatro erros intencionalmente inseridos nas faturas sintéticas.

As diferenças entre os valores simulados e os totais das faturas não constituem evidência de cobrança incorreta, considerando as diferenças metodológicas, as tarifas estimadas e os parâmetros da versão da planilha.

A ferramenta demonstrou utilidade como recurso de educação e simulação do consumo, mas não apresentou funcionalidades de auditoria individualizada dos itens nos cenários avaliados.

## 6. Concorrente 2 — Conta de Luz Justa

**Ferramenta:** Conta de Luz Justa.

**Formato:** aplicação web.

**Fonte:** https://conta-de-luz.appzila.net/

**Data de acesso e testes:** 29/11/2026.

A ferramenta permite consultar tarifas residenciais por distribuidora e período, calcular o custo da energia antes dos tributos e comparar a tarifa e a bandeira declaradas pelo consumidor.

Foram utilizados a distribuidora Neoenergia Brasília, os respectivos meses de referência, os consumos e os totais das cinco faturas.

Também foram explorados os campos complementares de tarifa impressa e bandeira declarada.

Foi utilizada a tarifa de R$ 0,83/kWh. Para as faturas FA-SINT-001, FA-SINT-017 e FA-SINT-019, esse valor corresponde à soma das tarifas sintéticas de TE e TUSD. Para FA-SINT-016 e FA-SINT-018, corresponde à tarifa da parcela excedente, não representando a totalidade das faixas tarifárias.

As datas exatas das leituras não estavam disponíveis no conjunto sintético. Assim, os campos correspondentes permaneceram em branco, e a ferramenta considerou o mês completo.

### 6.1. Dados de entrada

| Fatura | Referência | Consumo (kWh) | Total (R$) | Tarifa informada (R$/kWh) | Bandeira declarada |
|---|---|---:|---:|---:|---|
| FA-SINT-001 | 03/2026 | 74 | 93,40 | 0,83 | Vermelha 1 |
| FA-SINT-016 | 01/2026 | 304 | 252,13 | 0,83 | Amarela |
| FA-SINT-017 | 07/2026 | 116 | 136,36 | 0,83 | Vermelha 2 |
| FA-SINT-018 | 05/2026 | 294 | 299,97 | 0,83 | Vermelha 2 |
| FA-SINT-019 | 10/2026 | 268 | 320,74 | 0,83 | Amarela |

### 6.2. Resultados observados

| Fatura | Tarifa de referência (R$/kWh) | Energia (R$) | Adicional de bandeira (R$) | Total antes dos tributos (R$) | Demais componentes (R$) |
|---|---:|---:|---:|---:|---:|
| FA-SINT-001 | 0,82672 | 61,18 | 0,00 | 61,18 | 32,22 |
| FA-SINT-016 | 0,82672 | 251,32 | 0,00 | 251,32 | 0,81 |
| FA-SINT-017 | 0,82672 | 95,90 | 2,19 | 98,09 | 38,27 |
| FA-SINT-018 | 0,82672 | 243,06 | 5,54 | 248,60 | 51,37 |
| FA-SINT-019 | Cobertura incompleta | Não calculado | Não calculado | Não calculado | Não calculado |

### 6.3. Comparação das bandeiras tarifárias

| Fatura | Bandeira declarada | Bandeira apresentada pela ferramenta | Resultado |
|---|---|---|---|
| FA-SINT-001 | Vermelha 1 | Verde | Divergência sinalizada |
| FA-SINT-016 | Amarela | Verde | Divergência sinalizada |
| FA-SINT-017 | Vermelha 2 | Amarela | Divergência sinalizada |
| FA-SINT-018 | Vermelha 2 | Amarela | Divergência sinalizada |
| FA-SINT-019 | Amarela | Indisponível | Abstenção |

### 6.4. Avaliação individual

| Fatura | Resultado observado |
|---|---|
| FA-SINT-001 | Tarifa considerada compatível pela ferramenta e divergência de bandeira sinalizada |
| FA-SINT-016 | Tarifa considerada compatível, divergência de bandeira e alerta sobre a composição da fatura; divergência entre leituras e consumo não identificada |
| FA-SINT-017 | Tarifa considerada compatível e divergência de bandeira sinalizada; divergência na soma dos itens não identificada |
| FA-SINT-018 | Tarifa considerada compatível e divergência de bandeira sinalizada; multiplicação incorreta não identificada |
| FA-SINT-019 | Abstenção por cobertura tarifária incompleta e indisponibilidade da informação de bandeira na base utilizada pela ferramenta |

### 6.5. Achados

- Nos quatro primeiros cenários, a ferramenta considerou compatível a tarifa informada de R$ 0,83/kWh.
- Foram sinalizadas diferenças entre as bandeiras declaradas e as bandeiras de referência nos quatro primeiros testes.
- Na FA-SINT-016, foi apresentado um alerta adicional sobre a parcela da fatura não correspondente à energia, equivalente a 0,3% do total.
- Nos quatro primeiros testes, a ferramenta apresentou a REH nº 3.542/2025 como referência tarifária, indicando a vigência de 01/01/2026 a 21/10/2026.
- Na FA-SINT-019, a ferramenta informou que dez dias do período não possuíam cobertura tarifária na sua base e que não havia informação de bandeira para a competência analisada.
- Não foram identificados especificamente os erros aritméticos injetados nas faturas.

### 6.6. Limitações

A ferramenta não realiza conferência individualizada dos itens da fatura, da base de cálculo do ICMS ou dos valores numéricos das leituras do medidor.

Os valores apresentados representam principalmente o custo da energia antes dos tributos, não sendo diretamente equivalentes aos totais simulados pelo Idec.

A compatibilidade tarifária indicada pela ferramenta não representa validação integral das faturas, especialmente nos cenários com múltiplas faixas de consumo.

A indisponibilidade de informações no último teste representa uma limitação da base consultada pela ferramenta, não uma comprovação de ausência dessas informações nas fontes oficiais.

As referências regulatórias e bandeiras foram registradas conforme apresentadas pela aplicação, sem validação independente de todos os parâmetros junto à ANEEL nesta etapa do benchmarking.

## 7. Matriz comparativa

| Funcionalidade | Idec | Conta de Luz Justa | Escopo do Fatura Aberta |
|---|---|---|---|
| Entrada manual | Sim | Sim | Complementar |
| Upload de fatura | Não | Não observado | Sim |
| Extração automatizada | Não | Não observado | Sim |
| Simulação do valor | Sim | Parcial | Conferência dos valores |
| Conferência aritmética dos itens | Não | Não | Sim |
| Conferência dos valores das leituras | Não | Não | Sim |
| Comparação tarifária | Não diretamente | Sim | Sim |
| Identificação de diferenças de bandeira | Não | Sim |Previsto no escopo; implementação condicionada à validação externa dos parâmetros (#178).|
| Simulação de tributos | Sim | Não | Verificações delimitadas pelo escopo |
| Referências regulatórias por período | Não observadas | Sim | Sim |
| Abstenção explícita | Não avaliada | Sim | Sim |
| Explicações por inteligência artificial | Não observadas | Não observadas | Sim |

As funcionalidades atribuídas ao Fatura Aberta representam o escopo proposto. A matriz não constitui comprovação de superioridade de desempenho nem de implementação integral.

### Ressalva técnica — Conferência de bandeiras tarifárias

Em revisão da ADR-001, realizada em 29/11/2026,
a F3 manifestou concordância com o escopo proposto,
ressalvando a necessidade de distinguir as funcionalidades
previstas das capacidades efetivamente implementadas.

A identificação de divergências relacionadas às bandeiras
tarifárias permanece no escopo proposto do MVP.

Entretanto, conforme apontado pela F3, na implementação
atual da branch `dev`, a conferência de bandeiras permanece
em abstenção até a validação externa dos parâmetros,
conforme a issue #178.

Essa limitação deverá ser considerada na reunião de
deliberação da ADR-001.

A concordância da F3 não representa, isoladamente,
a aprovação definitiva da decisão arquitetural.

## 8. Síntese dos resultados

| Indicador | Idec | Conta de Luz Justa |
|---|---:|---:|
| Cenários sintéticos avaliados | 5 | 5 |
| Cenários com resultado de simulação ou conferência | 5 | 4 |
| Cenários com abstenção observada | 0 | 1 |
| Erros aritméticos injetados identificados especificamente | 0 de 4 | 0 de 4 |
| Divergências de bandeira sinalizadas | Não avaliado por comparação direta | 4 |

Foram concluídas as dez combinações de teste previstas para os dois concorrentes selecionados. A abstenção apresentada pelo Conta de Luz Justa constitui um resultado observado do teste, e não ausência de execução.

Os resultados indicam que as ferramentas avaliadas possuem funcionalidades complementares, mas apresentam limitações quanto à conferência automatizada e individualizada dos componentes de uma fatura.

A amostra reduzida e o caráter sintético dos dados não permitem generalizações sobre o desempenho das ferramentas em todas as situações de faturamento.

## 9. Justificativa da decisão proposta

Os testes demonstraram que as ferramentas avaliadas oferecem recursos relevantes para a compreensão das contas de energia elétrica.

O Idec atua principalmente na simulação do faturamento, enquanto o Conta de Luz Justa apresenta recursos de comparação tarifária, rastreabilidade normativa, alertas e abstenção.

Entretanto, não foi observada, nessas ferramentas, a identificação automatizada e individualizada dos erros aritméticos selecionados para o benchmarking.

A proposta do Fatura Aberta consiste em integrar essas capacidades a mecanismos de extração de documentos, conferência matemática determinística e explicação acessível, mantendo a rastreabilidade das informações e a fronteira jurídica do produto.

A combinação dessas funcionalidades busca reduzir a necessidade de preenchimento manual e facilitar a compreensão dos resultados, sem substituir avaliações técnicas ou jurídicas especializadas.

O diferencial proposto não está apenas na utilização de inteligência artificial, mas na integração entre extração automatizada, verificações determinísticas, recuperação de informações regulatórias e comunicação fundamentada em evidências.

## 10. Consequências

### 10.1. Positivas

- Maior transparência na apresentação dos resultados.
- Apoio à compreensão das faturas pelo consumidor.
- Possibilidade de identificação de divergências aritméticas e tarifárias.
- Redução da necessidade de preenchimento manual.
- Integração entre cálculos determinísticos e explicações acessíveis.
- Rastreabilidade das informações e fontes utilizadas.
- Preservação da autonomia do consumidor.

### 10.2. Negativas e riscos

- Dependência da qualidade da extração das informações.
- Necessidade de atualização das fontes tarifárias.
- Possibilidade de falsos positivos em situações complexas de faturamento.
- Necessidade de testes contínuos de conformidade textual.
- Riscos relacionados à privacidade e ao tratamento de documentos.
- Limitações de representatividade decorrentes da utilização de cinco faturas sintéticas.
- Diferenças entre parâmetros sintéticos e dados regulatórios utilizados pelas ferramentas concorrentes.

### 10.3. Impactos no código, nos dados e nos prazos

- Manutenção dos contratos estruturados de faturas e achados.
- Integração dos componentes de extração, motor, agentes e interface.
- Versionamento das fontes tarifárias e regulatórias.
- Utilização de dados sintéticos nos testes automatizados.
- Preservação dos requisitos de retenção zero e conformidade.
- Priorização das funcionalidades essenciais dentro do prazo do Challenge 2.
- Acompanhamento das recomendações jurídico-regulatórias nas respectivas issues de implementação.

## 11. Evidências e rastreabilidade

- Base sintética: `dados/benchmark/sinteticas/faturas_v0.jsonl`.
- Cinco testes executados no Idec.
- Cinco testes executados no Conta de Luz Justa, incluindo um resultado de abstenção.
- Capturas de tela dos resultados, mantidas pela responsável da F1.
- Fronteira jurídica: `docs/conformidade/fronteira-juridica.md`.
- Recomendações jurídico-regulatórias: `docs/conformidade/recomendacoes-juridico-regulatorias.md`.
- RIPD: `docs/conformidade/ripd.md`.
- Issues relacionadas: #3, #4, #5, #169 e #178.

Nenhuma fatura real ou informação pessoal de consumidores foi utilizada no benchmarking ou incluída nesta entrega documental.

## 12. Acompanhamento dos critérios de aceite

- [x] Seleção de cinco faturas sintéticas.
- [x] Execução de cinco testes na ferramenta do Idec.
- [x] Execução de cinco testes no Conta de Luz Justa.
- [x] Registro dos resultados e limitações observadas.
- [x] Documentação da proposta de escopo do MVP.
- [x] Utilização exclusiva de dados sintéticos no benchmarking.
- [ ] Deliberação formal em reunião.
- [ ] Registro da decisão final e dos participantes.
- [ ] Revisão e integração da ADR-001.

## 13. Situação da decisão

O benchmarking com os dois concorrentes selecionados foi realizado em 29/11/2026.

A recomendação da Frente F1 é pelo desenvolvimento e manutenção do MVP do Fatura Aberta, considerando os diferenciais identificados e as limitações documentadas.

A proposta está fundamentada nos resultados observados nos testes comparativos e nas diretrizes de produto, privacidade e conformidade estabelecidas pelo projeto.

O status permanece como proposta até a deliberação formal em reunião, quando deverão ser registrados a data, os participantes e a decisão final da equipe, alterando-se o status para aceita ou rejeitada, conforme o resultado do alinhamento.
