# Validação técnica dos casos de usabilidade — S7

## 1. Identificação

| Campo | Informação |
|---|---|
| Projeto | Fatura Aberta — Grupo 8 |
| Responsável | F1 — Produto, Pesquisa e Conformidade |
| Executora | Natália Evelin Maria dos Santos |
| Issue | #47 |
| Data | 09/12/2026 |
| Versão do MVP | 5cd789a |
| Ambiente | Docker local — macOS |
| Provedor de IA configurado | Ollama |
| Modelo textual configurado | qwen2.5:3b |
| Modelo visual configurado | qwen2.5vl:3b |
| Situação | Verificação preparatória concluída, aguardando revisão |

## 2. Objetivo

Verificar o comportamento do MVP nos quatro casos sintéticos
selecionados para o estudo de usabilidade, considerando a
consistência dos resultados, a abstenção diante de dados
insuficientes e a rastreabilidade das conferências.

Esta etapa não corresponde à aplicação do estudo com
participantes nem substitui a validação metodológica da F5.

## 3. Procedimento

Foi utilizado um ambiente local separado, com a versão do
MVP fixada no commit 5cd789a.

Os serviços de API e interface foram iniciados por meio do
Docker Compose e apresentaram estado saudável.

Os quatro casos foram preenchidos manualmente com dados
sintéticos provenientes do golden set.

Os preços unitários sintéticos foram inseridos no campo
de preço com tributos como convenção operacional do teste,
sem atribuição de validade tarifária oficial.

Os campos sem informações disponíveis permaneceram vazios.

Após cada conferência, o relatório disponibilizado pela
aplicação foi exportado e revisado.

O golden set original permaneceu inalterado.

## 4. Resultados

| Caso | Identificador | Consumo calculado | Consumo informado | Diferença | Total |
|---|---|---:|---:|---:|---:|
| X1 | GS-F041 | 248 kWh | 194 kWh | 54 kWh | R$ 176,90 |
| X2 | GS-F015 | 278 kWh | 278 kWh | 0 kWh | R$ 239,96 |
| Y1 | GS-F093 | 217 kWh | 169 kWh | 48 kWh | R$ 155,65 |
| Y2 | GS-F016 | 188 kWh | 188 kWh | 0 kWh | R$ 166,16 |

### 4.1. Resultados por checagem

| Checagem | Nível | X1 | X2 | Y1 | Y2 |
|---|---|---|---|---|---|
| Consumo medido | A | Verificação necessária | Compatível | Verificação necessária | Compatível |
| Total da fatura | A | Compatível | Compatível | Compatível | Compatível |
| Linha de consumo | A | Compatível | Compatível | Compatível | Compatível |
| Linha de bandeira | A | Compatível | Compatível | Compatível | Compatível |
| ICMS | A | Dados insuficientes | Dados insuficientes | Dados insuficientes | Dados insuficientes |
| Tarifa TUSD+TE | B | Dados insuficientes | Dados insuficientes | Dados insuficientes | Dados insuficientes |
| Bandeira tarifária | B | Dados insuficientes | Dados insuficientes | Dados insuficientes | Dados insuficientes |

### 4.2. Consolidação

| Classificação | Quantidade |
|---|---:|
| Compatível | 14 |
| Verificação necessária | 2 |
| Dados insuficientes | 12 |
| Total | 28 |

As explicações complementares do Nível C não foram
contabilizadas separadamente.

Essas quantidades descrevem os resultados dos quatro
cenários e não representam métricas de desempenho
do estudo de usabilidade.

## 5. Verificação dos gabaritos

### 5.1. Tarefa T1 — X1 e Y1

O MVP identificou diferenças entre o consumo calculado
pelas leituras e o consumo informado nas faturas.

Os dois casos receberam a classificação
Verificação necessária.

As diferenças correspondem a 54 kWh no X1 e 48 kWh no Y1.

Não foi apresentada conclusão definitiva de cobrança indevida.

### 5.2. Tarefa T2 — X2 e Y2

Os dois casos apresentaram compatibilidade aritmética
no Nível A e insuficiência de dados no Nível B.

A aplicação informou que a conferência tarifária de
outubro de 2026 depende da regra do mês de reajuste,
ainda não validada.

O comportamento observado é consistente com o gabarito
preliminar de abstenção e com o alinhamento técnico da F3.

A compatibilidade aritmética não foi apresentada como
garantia de compatibilidade tarifária ou legalidade.

## 6. Observações da F1

### 6.1. Clareza das diferenças de consumo

Os cartões apresentam os valores calculados e informados,
mas não explicitam a diferença em kWh.

Recomenda-se avaliar a compreensão dessa informação
pelos participantes.

### 6.2. Linguagem normativa

Nos casos X1 e Y1, o Nível C apresentou trechos normativos
extensos, incluindo referências relacionadas a compensações
por indicadores de continuidade do fornecimento.

A pertinência dessas referências para o cenário de
diferença de consumo merece revisão pela frente responsável.

A extensão dos textos e a terminologia empregada são
potenciais dificuldades de compreensão, ainda não
avaliadas com participantes.

### 6.3. Preenchimento dos dados

Foram necessárias novas submissões nos casos X1 e Y2.

No X1, os itens cobrados não apareceram na primeira
conferência. Após novo preenchimento, foram reconhecidos.

No Y2, a primeira conferência não apresentou o cartão
de ICMS. O relatório da nova submissão confirmou a
alíquota de 20% e a respectiva checagem.

Não existem evidências suficientes para classificar
essas ocorrências como defeitos de software.

### 6.4. Equivalência dos cenários

Os pares X1/Y1 e X2/Y2 apresentaram classificações
principais equivalentes.

Essa consistência funcional não comprova equivalência
de dificuldade, tempo ou compreensão pelos participantes.

## 7. Evidências

Os relatórios abaixo foram exportados pela aplicação
em 09/12/2026:

- [X1 — GS-F041](evidencias-usabilidade/evidencia-X1-GS-F041-5cd789a.txt)
- [X2 — GS-F015](evidencias-usabilidade/evidencia-X2-GS-F015-5cd789a.txt)
- [Y1 — GS-F093](evidencias-usabilidade/evidencia-Y1-GS-F093-5cd789a.txt)
- [Y2 — GS-F016](evidencias-usabilidade/evidencia-Y2-GS-F016-5cd789a.txt)

Antes da preparação do commit, os arquivos foram
comparados com os originais por meio do comando cmp,
sem diferenças identificadas.

Posteriormente, foram removidos espaços excedentes
ao final da linha 8 das cópias versionadas de Y1 e Y2,
conforme apontado pelo git diff --check.

Os dados, cálculos e resultados foram preservados.
Os relatórios originais permaneceram inalterados.

Os relatórios contêm dados sintéticos. Não foram
identificados dados pessoais reais no conteúdo revisado.

## 8. Pendências

- [ ] Revisão técnica e metodológica pela F5.
- [ ] Confirmação do formato dos materiais pela F6.
- [ ] Avaliação da pertinência das referências do Nível C.
- [ ] Confirmação das exigências éticas e de privacidade.
- [ ] Sessão piloto após as autorizações aplicáveis.
- [ ] Aplicação do estudo com 8 a 12 participantes.
- [ ] Análise das métricas previstas no protocolo.
- [ ] Publicação da síntese anonimizada dos resultados.

## 9. Conclusão

Os quatro casos sintéticos apresentaram resultados
consistentes com os gabaritos técnicos preliminares,
considerando as submissões finais.

A versão testada demonstrou consistência funcional
nos cenários selecionados e preservou a distinção
entre conferência aritmética e tarifária.

A verificação preparatória foi concluída pela F1,
permanecendo sujeita à revisão das demais frentes.

Até a data deste registro, nenhum participante real
foi avaliado.

A issue #47 permanece em andamento.

## 10. Documentos relacionados

- [Casos e gabaritos](casos-usabilidade.md)
- [Protocolo de usabilidade](protocolo-usabilidade.md)
- [Roteiro de aplicação](roteiro-usabilidade.md)
- [Instrumento de avaliação](instrumento-usabilidade.md)
- [Issue #47](https://github.com/grupo-8-residencia/Fatura-Aberta/issues/47)
- [Issue #178](https://github.com/grupo-8-residencia/Fatura-Aberta/issues/178)
