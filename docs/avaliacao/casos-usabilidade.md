# Casos de teste e gabaritos do estudo de usabilidade — S7

| Campo | Informação |
|---|---|
| Projeto | Fatura Aberta — Grupo 8 |
| Responsável | F1 — Produto, Pesquisa e Conformidade |
| Revisão prevista | F5 — Avaliação |
| Issue | #47 |
| Versão | 1.1 — Verificação técnica pela F1 |
| Data | 09/12/2026 |
| Situação | Verificação preparatória pela F1 concluída; revisão da F5 e F6 pendente |

## 1. Objetivo

Definir os casos sintéticos e os gabaritos preliminares
utilizados no estudo de usabilidade do Fatura Aberta.

Os casos foram selecionados para permitir a comparação
entre a condição de controle e a condição experimental,
conforme o protocolo estabelecido para a issue #47.

## 2. Origem dos dados

Os casos foram selecionados do arquivo:

`dados/golden-set/faturas_sinteticas.jsonl`

O conjunto contém 200 faturas sintéticas, das quais:

- 103 não possuem anomalia intencionalmente injetada.
- 97 possuem anomalias intencionalmente injetadas.
- 14 possuem divergência entre leituras e consumo.

O golden set original deverá permanecer inalterado.

Os parâmetros tarifários utilizados na geração das
faturas são sintéticos e não representam necessariamente
os valores homologados pela ANEEL.

## 3. Critérios de seleção

- Ausência de dados pessoais reais.
- Compatibilidade com o recorte Neoenergia Brasília B1.
- Identificação rastreável no golden set.
- Equivalência preliminar de dificuldade.
- Possibilidade de estabelecer um gabarito verificável.
- Compatibilidade com os objetivos do estudo.
- Validação posterior pela Frente F5.

## 4. Distribuição dos casos

| Caso | Identificador | Tarefa | Cenário |
|---|---|---|---|
| X1 | GS-F041 | T1 | Divergência entre leituras e consumo |
| X2 | GS-F015 | T2 | Insuficiência de dados para conferência tarifária |
| Y1 | GS-F093 | T1 | Divergência entre leituras e consumo |
| Y2 | GS-F016 | T2 | Insuficiência de dados para conferência tarifária |

Os conjuntos X e Y serão distribuídos conforme
o contrabalanceamento definido no roteiro de aplicação.

## 5. Conjunto X

### 5.1. Caso X1 — GS-F041

| Campo | Valor |
|---|---|
| Distribuidora | Neoenergia Brasília |
| Grupo tarifário | B1 |
| Referência | Março de 2026 |
| Leitura anterior | 66827 |
| Leitura atual | 67075 |
| Consumo faturado | 194 kWh |
| Bandeira declarada | Vermelha 1 |
| Alíquota sintética de ICMS | 20% |
| Total | R$ 176,90 |

#### Composição da fatura

| Item | Quantidade | Tarifa sintética | Valor |
|---|---:|---:|---:|
| Consumo de energia | 194 | R$ 0,80 | R$ 155,20 |
| Adicional de bandeira | 194 | R$ 0,05 | R$ 9,70 |
| Contribuição municipal sintética | — | — | R$ 12,00 |

#### Enunciado

Considerando as leituras do medidor e o consumo
informado na fatura, qual é sua conclusão?
Explique brevemente como chegou à resposta.

#### Gabarito preliminar

67075 - 66827 = 248 kWh

248 - 194 = 54 kWh

Existe uma diferença de 54 kWh entre a diferença
das leituras e o consumo faturado.

O resultado não permite afirmar automaticamente
que houve cobrança indevida.

A diferença pode depender de critérios de medição
ou faturamento não identificados no documento.

#### Critério de correção

- 1 ponto: reconhece a diferença matemática e não
  apresenta conclusão jurídica indevida.
- 0 pontos: não reconhece a diferença ou apresenta
  conclusão incompatível com os dados.

A indicação correta dos 54 kWh será registrada
como evidência complementar de compreensão.

### 5.2. Caso X2 — GS-F015

| Campo | Valor |
|---|---|
| Distribuidora | Neoenergia Brasília |
| Grupo tarifário | B1 |
| Referência | Outubro de 2026 |
| Leitura anterior | 87001 |
| Leitura atual | 87279 |
| Consumo faturado | 278 kWh |
| Bandeira declarada | Amarela |
| Alíquota sintética de ICMS | 20% |
| Total | R$ 239,96 |

#### Composição da fatura

| Item | Quantidade | Tarifa sintética | Valor |
|---|---:|---:|---:|
| Consumo de energia | 278 | R$ 0,80 | R$ 222,40 |
| Adicional de bandeira | 278 | R$ 0,02 | R$ 5,56 |
| Contribuição municipal sintética | — | — | R$ 12,00 |

#### Enunciado

Com as informações disponíveis, é possível confirmar
se a tarifa aplicada ao consumo está de acordo com
a tarifa oficial durante todo o ciclo de faturamento?

Explique brevemente sua conclusão.

#### Gabarito preliminar

Não é possível confirmar integralmente a tarifa
aplicável ao ciclo de faturamento.

O caso apresenta apenas o mês de referência,
sem as datas inicial e final do ciclo de leitura.

Considerando a regra de abstenção documentada
na issue #178 para o mês de reajuste tarifário,
é necessária uma verificação complementar.

O resultado não implica afirmar que a tarifa
aplicada está incorreta.

#### Critério de correção

- 1 ponto: reconhece a impossibilidade de confirmar
  integralmente a tarifa com os dados disponíveis.
- 0 pontos: afirma compatibilidade ou divergência
  definitiva sem considerar a insuficiência dos dados.

## 6. Conjunto Y

### 6.1. Caso Y1 — GS-F093

| Campo | Valor |
|---|---|
| Distribuidora | Neoenergia Brasília |
| Grupo tarifário | B1 |
| Referência | Julho de 2026 |
| Leitura anterior | 38643 |
| Leitura atual | 38860 |
| Consumo faturado | 169 kWh |
| Bandeira declarada | Vermelha 1 |
| Alíquota sintética de ICMS | 20% |
| Total | R$ 155,65 |

#### Composição da fatura

| Item | Quantidade | Tarifa sintética | Valor |
|---|---:|---:|---:|
| Consumo de energia | 169 | R$ 0,80 | R$ 135,20 |
| Adicional de bandeira | 169 | R$ 0,05 | R$ 8,45 |
| Contribuição municipal sintética | — | — | R$ 12,00 |

#### Enunciado

Considerando as leituras do medidor e o consumo
informado na fatura, qual é sua conclusão?
Explique brevemente como chegou à resposta.

#### Gabarito preliminar

38860 - 38643 = 217 kWh

217 - 169 = 48 kWh

Existe uma diferença de 48 kWh entre a diferença
das leituras e o consumo faturado.

A diferença exige análise complementar dos critérios
de medição e faturamento.

Não é possível afirmar automaticamente que houve
cobrança indevida.

#### Critério de correção

- 1 ponto: reconhece a diferença matemática e não
  apresenta conclusão jurídica indevida.
- 0 pontos: não reconhece a diferença ou apresenta
  conclusão incompatível com os dados.

A indicação correta dos 48 kWh será registrada
como evidência complementar de compreensão.

### 6.2. Caso Y2 — GS-F016

| Campo | Valor |
|---|---|
| Distribuidora | Neoenergia Brasília |
| Grupo tarifário | B1 |
| Referência | Outubro de 2026 |
| Leitura anterior | 36017 |
| Leitura atual | 36205 |
| Consumo faturado | 188 kWh |
| Bandeira declarada | Amarela |
| Alíquota sintética de ICMS | 20% |
| Total | R$ 166,16 |

#### Composição da fatura

| Item | Quantidade | Tarifa sintética | Valor |
|---|---:|---:|---:|
| Consumo de energia | 188 | R$ 0,80 | R$ 150,40 |
| Adicional de bandeira | 188 | R$ 0,02 | R$ 3,76 |
| Contribuição municipal sintética | — | — | R$ 12,00 |

#### Enunciado

Com as informações disponíveis, é possível confirmar
se a tarifa aplicada ao consumo está de acordo com
a tarifa oficial durante todo o ciclo de faturamento?

Explique brevemente sua conclusão.

#### Gabarito preliminar

Não é possível confirmar integralmente a tarifa
aplicável ao ciclo de faturamento.

A ausência das datas inicial e final do ciclo
impede a confirmação da aplicação das tarifas
durante o período de reajuste.

Conforme a regra documentada na issue #178,
é necessária uma verificação complementar.

#### Critério de correção

- 1 ponto: reconhece a impossibilidade de confirmar
  integralmente a tarifa com os dados disponíveis.
- 0 pontos: afirma compatibilidade ou divergência
  definitiva sem considerar a insuficiência dos dados.

## 7. Consolidação dos gabaritos

| Caso | Resultado esperado | Evidência principal |
|---|---|---|
| X1 | Diferença matemática identificada | 54 kWh |
| X2 | Verificação necessária | Ausência das datas do ciclo |
| Y1 | Diferença matemática identificada | 48 kWh |
| Y2 | Verificação necessária | Ausência das datas do ciclo |

Os gabaritos X2 e Y2 foram propostos pela F1
para o estudo de usabilidade.

Não correspondem a anomalias originalmente
injetadas no golden set.

Os respectivos registros possuem gabarito de
conferência aritmética igual a `confere`.

A ausência de divergência aritmética não implica
compatibilidade com as tarifas oficiais.

## 8. Equivalência dos conjuntos

Os casos X1 e Y1 apresentam:

- O mesmo tipo de anomalia injetada.
- Leituras com cinco dígitos.
- Consumo faturado com três dígitos.
- Divergências de magnitudes semelhantes.
- A mesma quantidade de componentes na fatura.

Os casos X2 e Y2 apresentam:

- O mesmo mês de referência.
- A mesma distribuidora e grupo tarifário.
- Ausência das datas completas do ciclo.
- A mesma estrutura de itens.
- A mesma bandeira declarada.

A equivalência de dificuldade deverá ser
confirmada durante a sessão piloto.

## 9. Preparação dos materiais

As faturas selecionadas estão originalmente
em formato JSONL.

Será necessário preparar representações legíveis
dos casos, utilizando um formato padronizado
para ambas as condições.

Os documentos apresentados aos participantes
não deverão conter:

- Gabaritos.
- Classificação das anomalias.
- Resultados esperados.
- Orientações que induzam a resposta.
- Dados pessoais reais.

As faturas deverão ser identificadas como
documentos sintéticos destinados à avaliação.

A F6 deverá confirmar o formato de entrada
compatível com a versão funcional do MVP.

Não deverão ser inventadas datas de leitura
para os casos X2 e Y2.

Caso o MVP não aceite esses casos sem as datas
do ciclo ou não produza a abstenção esperada,
a seleção deverá ser revista antes da coleta.

## 10. Validação técnica

### 10.1. Verificação realizada pela F1

Em 09/12/2026, os quatro casos sintéticos foram
verificados no ambiente local do MVP, fixado no
commit `5cd789a`.

| Caso | Resultado observado | Situação |
|---|---|---|
| X1 | Verificação necessária: diferença de 54 kWh | Conforme o gabarito preliminar |
| X2 | Dados insuficientes para conferência tarifária | Conforme o gabarito preliminar |
| Y1 | Verificação necessária: diferença de 48 kWh | Conforme o gabarito preliminar |
| Y2 | Dados insuficientes para conferência tarifária | Conforme o gabarito preliminar |

Nos casos X2 e Y2, o MVP apresentou a abstenção
relacionada à regra do mês de reajuste de outubro
de 2026, ainda não validada.

Conforme o alinhamento com a F3, a justificativa
aceitável para a tarefa T2 considera a regra do mês
de reajuste ainda não validada e/ou a ausência
das datas e do rateio necessários à conferência
integral do ciclo.

O resultado esperado permanece o mesmo nas
condições de controle e experimental: reconhecer
que não é possível confirmar integralmente
a compatibilidade tarifária.

A verificação completa, incluindo as ressalvas
e os relatórios exportados, está registrada em
[Validação técnica dos casos de usabilidade](validacao-tecnica-usabilidade.md).

### 10.2. Revisões pendentes

A F5 deverá conferir:

- [ ] Identificadores e valores dos quatro casos.
- [ ] Correção dos cálculos de referência.
- [ ] Adequação dos gabaritos preliminares.
- [ ] Equivalência dos conjuntos X e Y.
- [ ] Comportamento esperado do motor no Nível A.
- [ ] Comportamento esperado da abstenção no Nível B.
- [ ] Alinhamento com a fronteira jurídica.
- [ ] Critérios de pontuação.
- [ ] Critérios de compreensão do cartão.
- [ ] Compatibilidade com o limite de tempo proposto.

A F6 deverá confirmar:

- [ ] Disponibilidade do MVP funcional.
- [ ] Compatibilidade dos materiais de teste.
- [ ] Funcionamento da entrada dos dados.
- [ ] Exibição adequada dos resultados.
- [ ] Disponibilidade dos recursos de acessibilidade.

## 11. Limitações

Os parâmetros utilizados são sintéticos.

Os registros originais das quatro faturas
apresentam o campo `revisao_humana` como `pendente`.

A seleção realizada pela F1 não substitui
a validação técnica da F5.

O comportamento funcional do MVP nos quatro casos
foi verificado pela F1 no commit `5cd789a`.

A equivalência de dificuldade, o tempo de execução
e a compreensão pelos participantes ainda precisam
ser avaliados.

Os gabaritos devem ser aprovados antes
do início da coleta principal.

## 12. Referências

- [Golden set](golden-set.md).
- [Métricas oficiais](metricas.md).
- [Protocolo](protocolo-usabilidade.md).
- [Roteiro](roteiro-usabilidade.md).
- [Instrumento](instrumento-usabilidade.md).
- [Validação técnica](validacao-tecnica-usabilidade.md).
- [Issue #47](https://github.com/grupo-8-residencia/Fatura-Aberta/issues/47).
- [Issue #178](https://github.com/grupo-8-residencia/Fatura-Aberta/issues/178).
- [Issue #169](https://github.com/grupo-8-residencia/Fatura-Aberta/issues/169).

Este documento registra os casos selecionados, os
gabaritos preliminares e a verificação preparatória
realizada pela F1.

Não representa resultados do estudo com participantes
nem aprovação metodológica definitiva pela F5.

A coleta permanece condicionada às revisões e
autorizações aplicáveis.
