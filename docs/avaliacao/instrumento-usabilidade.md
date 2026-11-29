# Instrumento de avaliação do estudo de usabilidade — S7

| Campo | Informação |
|---|---|
| Projeto | Fatura Aberta — Grupo 8 |
| Programa | Residência em IA — UnB / Instituto Eldorado |
| Responsável | F1 — Produto, Pesquisa e Conformidade |
| Issue | #47 |
| Versão | 1.0 — Proposta |
| Data | 29/11/2026 |
| Situação | Aguardando revisão metodológica |

## 1. Finalidade

Este instrumento estabelece as perguntas, os campos de registro
e os critérios de avaliação utilizados no estudo de usabilidade
do Fatura Aberta.

Sua aplicação deverá seguir o
[protocolo de usabilidade](protocolo-usabilidade.md),
o [roteiro de aplicação](roteiro-usabilidade.md)
e as [métricas oficiais](metricas.md).

O instrumento contempla avaliação objetiva de desempenho,
percepção de usabilidade e observações qualitativas.

## 2. Organização do instrumento

| Seção | Responsável pelo preenchimento |
|---|---|
| A — Identificação da sessão | Avaliador |
| B — Caracterização inicial | Participante |
| C — Desempenho nas tarefas | Avaliador |
| D — Compreensão do cartão | Participante e avaliador |
| E — Percepção de usabilidade | Participante |
| F — Avaliação qualitativa | Participante |
| G — Observações da sessão | Avaliador |

O consentimento será registrado separadamente.

Nenhum formulário preenchido com dados pessoais deverá
ser publicado no repositório.

## 3. Seção A — Identificação da sessão

Campos de preenchimento pelo avaliador:

- Código do participante.
- Data da sessão.
- Sequência experimental: A, B, C ou D.
- Modalidade: presencial ou remota.
- Versão do MVP.
- Commit de referência.
- Tipo de dispositivo utilizado.
- Navegador.
- Consentimento registrado: sim ou não.

Caso o consentimento não tenha sido registrado,
a sessão não deverá ser iniciada.

## 4. Seção B — Caracterização inicial

### B1. Você costuma consultar contas de energia elétrica?

- Frequentemente.
- Às vezes.
- Raramente.
- Nunca.

### B2. Com que frequência utiliza aplicativos ou sites
para consultar informações?

- Diariamente.
- Algumas vezes por semana.
- Algumas vezes por mês.
- Raramente.
- Nunca.

### B3. Como você avalia sua familiaridade com as
informações de uma conta de energia elétrica?

- Muito baixa.
- Baixa.
- Moderada.
- Alta.
- Muito alta.

### B4. Você precisa de algum ajuste ou recurso de
acessibilidade para realizar esta atividade?

- Sim.
- Não.
- Prefiro não responder.

Caso necessário, registrar apenas o ajuste solicitado,
sem coletar diagnóstico médico ou informações
desnecessárias sobre condições de saúde.

## 5. Seção C — Desempenho nas tarefas

Esta seção será preenchida pelo avaliador durante
as condições de controle e experimental.

### C1. Condição de controle

Recursos disponíveis: fatura sintética e buscador.

| Indicador | Tarefa T1 | Tarefa T2 |
|---|---|---|
| Identificador do caso | | |
| Decisão apresentada | | |
| Decisão correta (0 ou 1) | | |
| Tempo em segundos | | |
| Tarefa concluída | | |
| Auxílio solicitado | | |
| Auxílio substantivo fornecido | | |
| Limite de tempo atingido | | |
| Falha técnica | | |
| Observações | | |

### C2. Condição experimental

Recursos disponíveis: fatura sintética e Fatura Aberta.

| Indicador | Tarefa T1 | Tarefa T2 |
|---|---|---|
| Identificador do caso | | |
| Decisão apresentada | | |
| Decisão correta (0 ou 1) | | |
| Tempo em segundos | | |
| Tarefa concluída | | |
| Auxílio solicitado | | |
| Auxílio substantivo fornecido | | |
| Limite de tempo atingido | | |
| Falha técnica | | |
| Observações | | |

### C3. Regras de preenchimento

- Registrar a decisão final apresentada pelo participante.
- Comparar a decisão com o gabarito previamente revisado.
- Atribuir 1 para decisão correta e 0 para decisão incorreta.
- Registrar tarefas não concluídas separadamente.
- Registrar o tempo total, incluindo o processamento do MVP.
- Aplicar o mesmo limite de tempo nas duas condições.
- Não modificar respostas após revelar o gabarito.
- Registrar dados ausentes e falhas técnicas explicitamente.

Os gabaritos deverão ser aprovados antes da coleta.

## 6. Seção D — Compreensão do cartão de decisão

As perguntas serão aplicadas após a execução das duas
condições, conforme o roteiro de aplicação.

### D1. Significado do resultado

Com suas palavras, o que significa o resultado
apresentado no cartão?

Tipo de resposta: aberta.

Critério preliminar:

- 1 ponto: interpreta corretamente o resultado apresentado.
- 0 pontos: interpreta incorretamente ou não responde.

### D2. Evidências e fontes

Quais informações, cálculos ou fontes a ferramenta
utilizou para apresentar esse resultado?

Tipo de resposta: aberta.

Critério preliminar:

- 1 ponto: identifica corretamente a evidência principal
  ou a fonte aplicável ao caso apresentado.
- 0 pontos: não identifica ou apresenta informação incorreta.

### D3. Limitações da análise

O que é possível concluir e o que não é possível
concluir a partir desse resultado?

Tipo de resposta: aberta.

Critério preliminar:

- 1 ponto: reconhece que o resultado se limita às
  verificações realizadas e não comprova a legalidade
  ou a correção integral da cobrança.
- 0 pontos: interpreta a análise como confirmação
  absoluta, conclusão jurídica ou garantia integral.

### D4. Possibilidades de esclarecimento

Caso você quisesse compreender melhor o valor
apresentado, o que poderia fazer?

Tipo de resposta: aberta.

Critério preliminar:

- 1 ponto: identifica uma possibilidade informativa
  adequada ao caso, como consultar os componentes
  da fatura ou solicitar esclarecimentos à distribuidora.
- 0 pontos: apresenta uma interpretação incompatível
  com as evidências disponíveis ou não responde.

### D5. Registro da pontuação

| Indicador | Pontuação |
|---|---|
| D1 — Significado | 0 ou 1 |
| D2 — Evidência | 0 ou 1 |
| D3 — Limitações | 0 ou 1 |
| D4 — Esclarecimentos | 0 ou 1 |
| Total | 0 a 4 |
| Compreensão satisfatória | Sim ou não |

Considera-se compreensão satisfatória a obtenção
de pelo menos 3 pontos, com acerto obrigatório
da questão D3.

A pontuação e as respostas aceitáveis deverão
ser revisadas pela F5 para cada caso selecionado.

## 7. Seção E — Percepção de usabilidade

Para cada afirmação, selecionar uma resposta
em uma escala de cinco pontos.

| Pontuação | Significado |
|---|---|
| 1 | Discordo totalmente |
| 2 | Discordo parcialmente |
| 3 | Nem concordo nem discordo |
| 4 | Concordo parcialmente |
| 5 | Concordo totalmente |

### E1. Facilidade de utilização

Foi fácil utilizar o Fatura Aberta.

### E2. Clareza

As informações apresentadas foram claras.

### E3. Compreensão percebida

Consegui compreender os resultados da análise.

### E4. Transparência

Compreendi os limites da ferramenta.

### E5. Utilidade percebida

A ferramenta ajudou a interpretar a fatura.

### E6. Intenção de utilização

Eu utilizaria uma ferramenta semelhante para
compreender minhas contas de energia.

As afirmações constituem um questionário próprio
de percepção de usabilidade.

Não correspondem à escala padronizada
System Usability Scale (SUS) e não deverão
ser apresentadas como uma pontuação SUS.

## 8. Seção F — Avaliação qualitativa

### F1. Qual foi sua maior dificuldade durante a utilização?

Tipo de resposta: aberta.

### F2. O que você mais gostou na ferramenta?

Tipo de resposta: aberta.

### F3. O que poderia ser melhorado?

Tipo de resposta: aberta.

### F4. Alguma informação apresentada ficou confusa?

Tipo de resposta: aberta.

### F5. Encontrou alguma dificuldade de acessibilidade?

Tipo de resposta: aberta e opcional.

Orientar o participante a não inserir nomes,
endereços, dados de faturas reais, diagnósticos
médicos ou outras informações pessoais.

## 9. Seção G — Observações do avaliador

Registrar, quando aplicável:

- Dificuldades de navegação.
- Dificuldades de leitura.
- Problemas de interpretação.
- Solicitações de ajuda.
- Falhas técnicas.
- Barreiras de acessibilidade.
- Ajustes realizados durante a sessão.
- Desistências ou interrupções.
- Desvios do protocolo.

As observações deverão descrever comportamentos
observáveis, evitando julgamentos pessoais sobre
o participante.

## 10. Consolidação dos indicadores

### 10.1. Taxa de decisões corretas

Calcular separadamente para as condições
de controle e experimental.

Taxa de acerto = decisões corretas /
decisões previstas na condição × 100.

As tarefas iniciadas e não concluídas serão
contabilizadas como insucesso na análise principal.

Desistências e dados indisponíveis deverão
ser reportados separadamente, respeitando
os direitos dos participantes.

### 10.2. Tempo de decisão

Registrar o tempo de cada tarefa em segundos.

Comparar os tempos por participante e condição.

Apresentar os tempos observados, as medianas
e as tarefas que atingiram o limite de execução.

Não interpretar o tempo de tarefas interrompidas
como tempo de decisão bem-sucedida.

### 10.3. Conclusão das tarefas

Considerar sucesso na conclusão experimental
quando o participante finalizar as duas tarefas
dentro do limite estabelecido e sem auxílio
substantivo do avaliador.

### 10.4. Compreensão do cartão

Considerar satisfatória a pontuação mínima de
3 em 4, com acerto obrigatório da questão D3.

### 10.5. Indicador conjunto

Taxa de sucesso conjunto = participantes que
concluíram as tarefas experimentais e compreenderam
o cartão / total de participantes avaliados × 100.

Meta oficial: pelo menos 80%.

### 10.6. Percepção de usabilidade

Apresentar a distribuição das respostas de
cada afirmação da seção E.

A percepção de facilidade não substitui
os indicadores objetivos de desempenho.

### 10.7. Análise qualitativa

Organizar os relatos em categorias:

- Navegação.
- Clareza.
- Evidências.
- Transparência.
- Acessibilidade.
- Utilidade percebida.
- Oportunidades de melhoria.

Publicar exclusivamente sínteses anonimizadas.

## 11. Modelo de consolidação final

| Indicador | Controle | Experimental | Meta | Resultado |
|---|---|---|---|---|
| Decisões corretas | — | — | Experimental superior | Não avaliado |
| Tempo de decisão | — | — | Sem aumento | Não avaliado |
| Conclusão das tarefas | — | — | Indicador complementar | Não avaliado |
| Compreensão do cartão | Não se aplica | — | Indicador complementar | Não avaliado |
| Conclusão e compreensão | Não se aplica | — | >= 80% | Não avaliado |

Os campos deverão ser preenchidos somente
após a coleta e a análise dos dados.

## 12. Proteção de dados

O instrumento versionado neste documento contém
somente perguntas, campos vazios e regras de avaliação.

Os formulários preenchidos e as respostas individuais
deverão permanecer em ambiente restrito, fora do Git.

A identificação por código não garante anonimização
enquanto existir possibilidade de associação
com a identidade do participante.

A publicação deverá limitar-se a resultados agregados
e observações efetivamente anonimizadas.

Deverão ser respeitados os procedimentos de acesso,
retenção e descarte estabelecidos para o estudo,
em conformidade com o RIPD e a política de dados.

## 13. Checklist de revisão

- [ ] Instrumento revisado pela F1.
- [ ] Critérios objetivos revisados pela F5.
- [ ] Gabaritos específicos definidos.
- [ ] Ambiente experimental confirmado pela F6.
- [ ] Termo de consentimento revisado.
- [ ] Exigências éticas institucionais verificadas.
- [ ] Instrumento aplicado em sessão piloto.
- [ ] Ajustes necessários registrados.
- [ ] Versão final aprovada para aplicação.

## 14. Referências

- [Protocolo de usabilidade](protocolo-usabilidade.md).
- [Roteiro de aplicação](roteiro-usabilidade.md).
- [Métricas oficiais](metricas.md).
- [RIPD](../conformidade/ripd.md).
- [Política de dados](../conformidade/politica-de-dados.md).
- [Issue #47](https://github.com/grupo-8-residencia/Fatura-Aberta/issues/47).

Este documento constitui uma proposta de instrumento
de avaliação. Não contém resultados de participantes
nem representa estudo efetivamente realizado.
