# Protocolo do estudo de usabilidade — S7

| Campo | Informação |
|---|---|
| Projeto | Fatura Aberta — Grupo 8 |
| Programa | Residência em IA — UnB / Instituto Eldorado |
| Responsável | Frente F1 — Produto, Pesquisa e Conformidade |
| Frente colaboradora | F5 — Avaliação |
| Frente colaboradora | F6 — Interface e Infraestrutura |
| Issue | #47 |
| Sprint | S7 |
| Versão | 1.0 — Proposta |
| Data de elaboração | 29/11/2026 |
| Situação | Aguardando revisão e alinhamento da equipe |

## 1. Contextualização

O Fatura Aberta é uma ferramenta acadêmica de apoio à compreensão
de faturas residenciais de energia elétrica do Grupo B1 da
Neoenergia Brasília.

O estudo de usabilidade pretende avaliar se a utilização da
ferramenta contribui para a compreensão das informações da fatura,
a interpretação das evidências e a autonomia do consumidor
na tomada de decisão.

O estudo está vinculado à issue #47 e às métricas oficiais
de produto e usuário estabelecidas em [metricas.md](metricas.md).

## 2. Objetivo geral

Avaliar a usabilidade, a compreensão das informações e a
capacidade de tomada de decisão dos usuários ao utilizar
o Fatura Aberta, comparativamente à consulta convencional
de uma fatura com auxílio de um buscador de internet.

## 3. Objetivos específicos

- Comparar a proporção de decisões corretas nas duas condições.
- Comparar o tempo necessário para a tomada de decisão.
- Avaliar a capacidade de conclusão das tarefas propostas.
- Verificar a compreensão do cartão de decisão.
- Identificar dificuldades de navegação e interpretação.
- Avaliar a compreensão dos limites da ferramenta.
- Identificar oportunidades de melhoria da interface,
  da linguagem e da experiência do usuário.

## 4. Questões de pesquisa

**QP1:** O Fatura Aberta contribui para decisões mais corretas
quando comparado à consulta convencional de uma fatura
com auxílio de um buscador?

**QP2:** A utilização da ferramenta permite tomar decisões
sem aumento do tempo em relação à condição de controle?

**QP3:** Os participantes conseguem concluir as tarefas
e compreender adequadamente o cartão de decisão?

**QP4:** Quais dificuldades de utilização e compreensão
são observadas durante a interação com o produto?

## 5. Hipóteses de produto

- H1: A proporção de decisões corretas na condição experimental
  é superior à observada na condição de controle.
- H2: O tempo de decisão na condição experimental não é
  superior ao observado na condição de controle.
- H3: Pelo menos 80% dos participantes concluem a tarefa
  e compreendem o cartão de decisão.

As hipóteses representam as metas oficiais de produto.

A amostra reduzida caracteriza uma avaliação exploratória,
não permitindo generalizações para toda a população consumidora.

## 6. Delineamento metodológico

Propõe-se um estudo aplicado, exploratório e comparativo,
com abordagem quantitativa e qualitativa.

O desenho proposto é intraparticipantes: cada participante
realizará tarefas nas duas condições experimentais.

| Condição | Recursos disponíveis |
|---|---|
| Controle | Fatura sintética e buscador de internet |
| Experimental | Fatura sintética e Fatura Aberta |

As duas condições utilizarão casos distintos, equivalentes
em objetivo e dificuldade, previamente revisados pela F5.

A comparação intraparticipantes deverá ser aprovada pela
equipe antes da execução, considerando que o documento
oficial de métricas menciona um grupo de controle.

## 7. Participantes

A amostra prevista é de 10 participantes, respeitando
o intervalo de 8 a 12 estabelecido na issue #47.

A seleção será não probabilística, por conveniência.

### 7.1. Critérios de inclusão

- Ter 18 anos ou mais.
- Possuir familiaridade mínima com faturas de energia
  elétrica residencial.
- Aceitar voluntariamente a participação.
- Registrar o consentimento antes da sessão.

### 7.2. Critérios de exclusão

- Participar diretamente do desenvolvimento do Fatura Aberta.
- Não registrar o consentimento.
- Solicitar a retirada da participação.

Dificuldades de utilização, falhas de compreensão ou
desempenho insatisfatório não constituem critérios
de exclusão dos resultados.

### 7.3. Perfil dos participantes

Busca-se contemplar diferentes níveis de familiaridade
com tecnologia e interpretação de faturas.

A participação de pessoas com diferentes necessidades
de acessibilidade será incentivada, respeitando a
voluntariedade e a minimização de dados pessoais.

Não será exigida a apresentação de diagnóstico médico
ou informação de saúde para participar.

## 8. Materiais e ambiente

- Versão funcional do Fatura Aberta.
- Faturas exclusivamente sintéticas.
- Casos de teste com gabarito previamente revisado.
- Roteiro padronizado de aplicação.
- Formulário de avaliação.
- Cronômetro.
- Ficha de observação.
- Termo de consentimento.

A versão do MVP, o commit de referência, o dispositivo,
o navegador e as condições de execução deverão ser registrados.

A F6 deverá confirmar a disponibilidade e a estabilidade
do ambiente antes da realização das sessões.

## 9. Seleção dos casos de teste

Os casos serão selecionados a partir dos conjuntos
sintéticos disponíveis no projeto, utilizando como
referência o [golden set](golden-set.md).

A proposta contempla dois tipos principais de situação:

1. Fatura com divergência verificável.
2. Fatura com informação insuficiente para uma conclusão.

Serão preparados dois conjuntos equivalentes, X e Y,
com dois casos cada.

Os identificadores das faturas, a dificuldade esperada,
as respostas corretas e as fontes aplicáveis deverão
ser registrados e revisados pela F5 antes da coleta.

Parâmetros sintéticos não devem ser interpretados
automaticamente como tarifas reais vigentes.

## 10. Controle do efeito de aprendizagem

A ordem das condições e a distribuição dos conjuntos
de casos serão contrabalanceadas.

| Sequência | Primeira condição | Segunda condição |
|---|---|---|
| A | Controle — conjunto X | Experimental — conjunto Y |
| B | Experimental — conjunto X | Controle — conjunto Y |
| C | Controle — conjunto Y | Experimental — conjunto X |
| D | Experimental — conjunto Y | Controle — conjunto X |

Os participantes serão distribuídos entre as quatro
sequências da forma mais equilibrada possível,
antes do início das sessões.

A distribuição não deverá ser alterada em função
dos resultados observados.

O participante não receberá a resposta correta
entre as duas condições.

## 11. Procedimento de aplicação

Cada sessão terá duração estimada de 25 a 30 minutos.

| Etapa | Tempo estimado |
|---|---|
| Apresentação e consentimento | 4 minutos |
| Caracterização inicial | 2 minutos |
| Primeira condição | 7 minutos |
| Segunda condição | 7 minutos |
| Avaliação da compreensão do cartão | 4 minutos |
| Questionário final | 4 minutos |
| Total | 28 minutos |

### 11.1. Apresentação

Explicar que o objetivo é avaliar a ferramenta,
e não o conhecimento ou a capacidade do participante.

Informar que as faturas são fictícias e que nenhuma
decisão tomada durante a sessão possui efeito financeiro
ou jurídico real.

### 11.2. Condição de controle

O participante recebe os casos correspondentes
e poderá consultar a fatura e um buscador de internet.

Registrar a decisão, o tempo de execução e as
dificuldades observadas em cada tarefa.

### 11.3. Condição experimental

O participante recebe casos equivalentes e utiliza
o Fatura Aberta para realizar as tarefas.

Registrar a decisão, o tempo de execução e as
dificuldades observadas em cada tarefa.

### 11.4. Avaliação do cartão de decisão

Após as duas condições, verificar se o participante
compreendeu as evidências, a fonte consultada,
a conclusão apresentada e os limites da análise.

### 11.5. Encerramento

Aplicar o questionário final de percepção de
usabilidade, clareza e facilidade de utilização.

Registrar sugestões espontâneas sem incluir
informações que permitam identificar o participante.

## 12. Tarefas e critérios de avaliação

| Tarefa | Objetivo | Aplicação |
|---|---|---|
| T1 | Identificar uma divergência verificável | Ambas as condições |
| T2 | Reconhecer uma situação inconclusiva | Ambas as condições |
| T3 | Interpretar a evidência e sua fonte | Experimental |
| T4 | Identificar uma possibilidade adequada de esclarecimento | Experimental |

T1 e T2 serão aplicadas em casos equivalentes
nas duas condições, totalizando quatro decisões
comparáveis por participante.

T3 e T4 complementarão a avaliação da compreensão
do cartão e não serão contabilizadas no denominador
da comparação entre as condições.

Os enunciados, os gabaritos e os critérios detalhados
serão definidos no roteiro de aplicação e revisados
antes do início da coleta.

## 13. Métricas e indicadores

### 13.1. Decisão correta do usuário

Uma decisão será considerada correta quando
corresponder ao gabarito previamente revisado.

Taxa de decisões corretas = decisões corretas /
total de decisões previstas na condição × 100.

A comparação será realizada entre as condições
experimental e de controle.

### 13.2. Tempo de decisão

Tempo, em segundos, entre a apresentação da tarefa
com seus recursos disponíveis e a declaração
da decisão final do participante.

Na condição experimental, o tempo de processamento
da ferramenta fará parte do tempo total da tarefa.

O limite proposto é de 180 segundos por tarefa
comparativa, aplicado igualmente nas duas condições.

Tarefas não concluídas no limite serão registradas
como não concluídas, com tempo censurado no limite.

Os tempos e as taxas de não conclusão serão
apresentados conjuntamente.

### 13.3. Conclusão da tarefa

Considera-se que o participante concluiu a tarefa
experimental quando apresentou suas duas decisões
dentro do limite estabelecido e sem ajuda substantiva
do avaliador.

A correção das decisões será avaliada separadamente.

### 13.4. Compreensão do cartão

Propõe-se avaliar quatro aspectos:

1. Identificação do significado do resultado.
2. Reconhecimento da evidência ou fonte apresentada.
3. Compreensão das limitações da análise.
4. Identificação de uma possibilidade adequada de
   esclarecimento, sem interpretar o resultado
   como aconselhamento jurídico.

Cada aspecto receberá 1 ponto para resposta correta
e 0 para resposta incorreta ou não apresentada.

O critério preliminar de compreensão será:

- Obter pelo menos 3 de 4 pontos.
- Acertar obrigatoriamente a questão referente
  às limitações da análise.

O critério deverá ser revisado pela F5 antes da coleta.

### 13.5. Indicador conjunto de conclusão e compreensão

Taxa de sucesso = participantes que concluíram a tarefa
e atenderam ao critério de compreensão /
total de participantes avaliados × 100.

**Meta oficial:** pelo menos 80%.

Para 10 participantes, a meta corresponde a
pelo menos 8 participantes atendendo simultaneamente
aos dois critérios.

### 13.6. Métricas complementares

- Facilidade percebida de utilização.
- Clareza das informações.
- Confiança percebida na interpretação dos resultados.
- Quantidade de pedidos de ajuda.
- Dificuldades de navegação.
- Barreiras de acessibilidade observadas.
- Sugestões de melhoria.

Essas métricas são complementares e não substituem
os indicadores oficiais do projeto.

## 14. Registro dos resultados

Cada participante receberá um código interno,
como P01, P02 ou P03.

A ficha de registro deverá conter:

- Código do participante.
- Sequência experimental.
- Identificador do caso.
- Condição de avaliação.
- Decisão registrada.
- Correção em relação ao gabarito.
- Tempo de execução.
- Conclusão da tarefa.
- Necessidade de auxílio.
- Pontuação de compreensão do cartão.
- Respostas ao questionário final.
- Observações relevantes.

Os registros individuais permanecerão em ambiente
restrito, fora do Git.

Os códigos constituem pseudonimização enquanto
existir possibilidade de vinculação à identidade.

Somente resultados agregados e informações
efetivamente anonimizadas poderão ser publicados.

## 15. Plano de análise

A análise quantitativa será realizada por meio de:

- Frequências absolutas e relativas.
- Taxas de decisões corretas por condição.
- Diferenças pareadas por participante.
- Mediana dos tempos de decisão.
- Taxas de conclusão das tarefas.
- Taxa conjunta de conclusão e compreensão.

Os participantes serão considerados as unidades
de análise da comparação pareada.

As decisões repetidas do mesmo participante
não serão tratadas como observações independentes.

Falhas técnicas, desistências, dados ausentes
e tarefas não concluídas deverão ser reportados
explicitamente, sem imputação de resultados favoráveis.

A análise qualitativa organizará as dificuldades
observadas em categorias, como:

- Navegação.
- Clareza da linguagem.
- Interpretação das evidências.
- Compreensão das limitações.
- Acessibilidade.
- Sugestões de melhoria.

Não será afirmada superioridade estatística
ou generalização populacional apenas com base
nas diferenças descritivas observadas.

## 16. Ética, privacidade e proteção de dados

A participação será voluntária e condicionada
ao consentimento específico para este estudo.

O consentimento anteriormente concedido para
pesquisa exploratória ou cessão de faturas
não será reutilizado automaticamente.

As exigências éticas institucionais aplicáveis
deverão ser verificadas junto à coordenação
e aos mentores antes do recrutamento e da coleta.

Serão observadas as seguintes medidas:

- Utilização exclusiva de faturas sintéticas.
- Minimização de dados pessoais.
- Não coleta de CPF, endereço residencial
  ou número de instalação de energia.
- Não coleta de diagnóstico médico.
- Armazenamento dos consentimentos fora do Git.
- Controle de acesso aos registros individuais.
- Separação entre consentimentos e resultados.
- Possibilidade de interrupção voluntária da sessão.
- Publicação exclusiva de resultados anonimizados.
- Ausência de gravação de áudio ou vídeo
  sem autorização específica.

O armazenamento e o descarte dos dados deverão
respeitar os prazos e procedimentos aplicáveis
definidos no RIPD e na política de dados.

Referências:

- [RIPD](../conformidade/ripd.md).
- [Política de dados](../conformidade/politica-de-dados.md).
- [Fronteira jurídica](../conformidade/fronteira-juridica.md).

## 17. Riscos e medidas preventivas

| Risco | Medida preventiva |
|---|---|
| Efeito de aprendizagem | Contrabalancear a ordem das condições e dos casos |
| Viés do avaliador | Utilizar roteiro padronizado e evitar indução |
| Casos com dificuldade desigual | Revisão prévia dos conjuntos pela F5 |
| Falha do MVP | Realizar teste piloto e registrar incidentes |
| Exposição de dados pessoais | Utilizar faturas sintéticas e armazenamento restrito |
| Interpretação jurídica indevida | Reforçar o caráter informativo da ferramenta |
| Barreiras de acessibilidade | Permitir recursos de acessibilidade e registrar ajustes |
| Amostra reduzida | Limitar as conclusões ao caráter exploratório |
| Influência de pesquisas anteriores | Não revelar respostas ou gabaritos durante as sessões |

## 18. Responsabilidades propostas

| Frente | Responsabilidade |
|---|---|
| F1 | Protocolo, consentimento, recrutamento, aplicação, análise qualitativa e síntese |
| F5 | Revisão dos casos, gabaritos, métricas e análise quantitativa |
| F6 | Disponibilidade do MVP e suporte ao ambiente de teste |
| F3 | Apoio à conferência dos gabaritos técnicos, quando necessário |
| Tech Lead | Alinhamento metodológico e acompanhamento da entrega |

A distribuição acima deverá ser confirmada pela equipe.

## 19. Critérios de prontidão para aplicação

- [ ] Protocolo revisado pela equipe.
- [ ] Exigências éticas institucionais verificadas.
- [ ] Termo de consentimento preparado e revisado.
- [ ] Casos sintéticos selecionados.
- [ ] Gabaritos revisados pela F5.
- [ ] Roteiro e instrumento de avaliação concluídos.
- [ ] Ambiente funcional confirmado pela F6.
- [ ] Sessão piloto realizada.
- [ ] Ajustes do piloto registrados.
- [ ] Versão final do protocolo definida antes da coleta.

A sessão piloto não será incorporada automaticamente
à amostra principal.

## 20. Critérios de aceite da issue #47

- [ ] Recrutar e avaliar entre 8 e 12 participantes.
- [ ] Publicar a síntese anonimizada dos resultados.
- [ ] Manter os consentimentos fora do Git.

A issue somente deverá ser considerada concluída
após a execução do estudo e a comprovação dos
respectivos critérios de aceite.

O cumprimento das metas de produto será avaliado
separadamente, sem alterar ou omitir resultados
desfavoráveis.

## 21. Limitações

O estudo utiliza uma amostra não probabilística
e de tamanho reduzido.

As faturas sintéticas permitem maior controle dos
casos e proteção de dados, mas não representam
integralmente a diversidade de documentos reais.

A familiaridade prévia com tecnologia, a qualidade
das buscas e as condições do ambiente podem
influenciar os resultados.

As conclusões deverão considerar essas limitações.

## 22. Referências internas

- [Issue #47](https://github.com/grupo-8-residencia/Fatura-Aberta/issues/47).
- [Métricas oficiais](metricas.md).
- [Golden set](golden-set.md).
- [Pacote de definição](../produto/pacote-de-definicao.md).
- [Frente F1](../frentes/f1.md).
- [RIPD](../conformidade/ripd.md).

Este documento constitui uma proposta de protocolo.
Não representa estudo executado, aprovação ética
ou resultados de avaliação com usuários.
