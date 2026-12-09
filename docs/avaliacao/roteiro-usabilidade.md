# Roteiro de aplicação do estudo de usabilidade — S7

| Campo | Informação |
|---|---|
| Projeto | Fatura Aberta — Grupo 8 |
| Responsável | F1 — Produto, Pesquisa e Conformidade |
| Issue | #47 |
| Versão | 1.0 — Proposta |
| Data | 29/11/2026 |
| Situação | Aguardando revisão da equipe |
| Duração estimada | 25 a 30 minutos por participante |

## 1. Finalidade

Padronizar a condução das sessões do estudo de usabilidade,
garantindo condições comparáveis entre os participantes,
conforme o [protocolo de usabilidade](protocolo-usabilidade.md)
e as [métricas oficiais](metricas.md).

O avaliador deverá seguir este roteiro sem induzir respostas
ou interferir nas decisões dos participantes.

## 2. Preparação antes da sessão

- [ ] Confirmar o funcionamento do MVP.
- [ ] Registrar a versão e o commit utilizado.
- [ ] Verificar a disponibilidade dos casos sintéticos.
- [ ] Conferir os gabaritos revisados pela F5.
- [ ] Preparar o cronômetro e a ficha de observação.
- [ ] Disponibilizar o termo de consentimento.
- [ ] Definir o código do participante.
- [ ] Identificar a sequência experimental correspondente.
- [ ] Verificar os recursos de acessibilidade necessários.
- [ ] Confirmar as condições éticas para aplicação do estudo.

Não iniciar a coleta sem o cumprimento dos requisitos
de prontidão estabelecidos no protocolo.

## 3. Apresentação ao participante

O avaliador deverá apresentar a seguinte orientação:

> Olá! Obrigada por participar desta avaliação.
>
> Somos integrantes do projeto Fatura Aberta, desenvolvido
> na Residência em Inteligência Artificial da UnB e do
> Instituto Eldorado.
>
> Nosso objetivo é compreender como as pessoas interpretam
> contas de energia elétrica e avaliar se nossa ferramenta
> facilita esse processo.
>
> Não estamos avaliando seus conhecimentos ou habilidades.
> Estamos avaliando a ferramenta.
>
> Você realizará algumas tarefas utilizando faturas
> fictícias. Nenhuma decisão terá consequências financeiras
> ou jurídicas reais.
>
> Sua participação é voluntária e você poderá interromper
> a atividade a qualquer momento.
>
> Os resultados serão apresentados de forma anonimizada.

## 4. Consentimento

Antes de iniciar qualquer tarefa:

1. Apresentar o termo de consentimento.
2. Esclarecer eventuais dúvidas.
3. Confirmar a aceitação voluntária.
4. Registrar o consentimento em ambiente restrito.
5. Identificar o participante por código.

Caso o participante não aceite, encerrar a sessão
sem coletar dados de avaliação.

Os consentimentos preenchidos não deverão ser
armazenados no Git.

## 5. Caracterização inicial

Aplicar perguntas breves:

1. Você costuma consultar contas de energia elétrica?
2. Com que frequência utiliza aplicativos ou sites
   para consultar informações?
3. Qual é sua familiaridade com os componentes
   de uma conta de energia?
4. Necessita de algum recurso ou ajuste de
   acessibilidade para realizar as atividades?

Não solicitar CPF, endereço, diagnóstico médico
ou número de instalação de energia.

## 6. Distribuição das condições

Cada participante realizará atividades nas condições
de controle e experimental.

| Sequência | Primeira condição | Segunda condição |
|---|---|---|
| A | Controle — conjunto X | Experimental — conjunto Y |
| B | Experimental — conjunto X | Controle — conjunto Y |
| C | Controle — conjunto Y | Experimental — conjunto X |
| D | Experimental — conjunto Y | Controle — conjunto X |

Para uma amostra de 10 participantes, propõe-se:

| Participante | Sequência |
|---|---|
| P01 | A |
| P02 | B |
| P03 | C |
| P04 | D |
| P05 | A |
| P06 | B |
| P07 | C |
| P08 | D |
| P09 | A |
| P10 | B |

A distribuição deverá ser confirmada antes da coleta
e não poderá ser alterada em função do desempenho.

## 7. Condição de controle

### Orientação

> Você receberá uma conta de energia fictícia.
> Utilize as informações disponíveis na fatura e,
> se desejar, consulte um buscador de internet.
> Ao terminar, informe sua conclusão.

A condição de controle não deverá utilizar
o Fatura Aberta.

### Tarefa T1 — Conferência de valores

Apresentar o caso correspondente à sequência.

> Observe a fatura e confira o item indicado.
> Qual é sua conclusão sobre esse item?
> Explique brevemente como chegou à resposta.

Registrar:

- Decisão apresentada.
- Justificativa.
- Tempo de execução.
- Necessidade de auxílio.
- Conclusão ou não conclusão da tarefa.

### Tarefa T2 — Informações insuficientes

Apresentar o segundo caso do conjunto.

> Com base nas informações disponíveis, o que você
> consegue concluir sobre o item indicado?
> Explique brevemente sua resposta.

Registrar os mesmos indicadores da tarefa anterior.

Não informar previamente que o caso possui
dados insuficientes.

## 8. Condição experimental

### Orientação

> Agora você utilizará o Fatura Aberta para analisar
> uma conta de energia fictícia.
>
> Utilize a ferramenta para realizar a atividade
> e informe sua conclusão.

Não demonstrar previamente a resposta correta.

### Tarefa T1 — Conferência de valores

Apresentar o caso equivalente ao utilizado
na condição de controle.

> Utilize o Fatura Aberta para conferir o item indicado.
> Qual é sua conclusão sobre esse item?
> Explique brevemente como chegou à resposta.

### Tarefa T2 — Informações insuficientes

Apresentar o segundo caso equivalente.

> Utilize o Fatura Aberta para analisar o item indicado.
> O que você consegue concluir com as informações
> apresentadas pela ferramenta?

Registrar decisão, justificativa, tempo, conclusão
e necessidade de auxílio em ambas as tarefas.

O tempo de processamento da ferramenta integra
o tempo total da tarefa.

## 9. Registro do tempo

Iniciar o cronômetro quando:

- O enunciado da tarefa estiver disponível.
- Os materiais necessários estiverem disponíveis.
- O participante estiver autorizado a iniciar.

Encerrar quando o participante declarar sua decisão final.

O limite preliminar é de 180 segundos por tarefa,
nas duas condições.

Ao atingir o limite, registrar a tarefa como
não concluída, com tempo censurado no limite.

Registrar separadamente eventuais falhas técnicas.

Não reiniciar o cronômetro apenas porque
o participante encontrou dificuldades.

## 10. Avaliação da compreensão do cartão

Após as duas condições, reapresentar o cartão
de decisão utilizado na condição experimental.

Aplicar as quatro perguntas abaixo, sem fornecer
alternativas que revelem as respostas.

### C1 — Significado do resultado

> Com suas palavras, o que significa o resultado
> apresentado neste cartão?

### C2 — Evidência e fonte

> Quais informações, cálculos ou fontes a ferramenta
> utilizou para apresentar esse resultado?

### C3 — Limitações da análise

> O que é possível concluir e o que não é possível
> concluir a partir desse resultado?

### C4 — Próximos passos

> Caso você quisesse compreender melhor o valor
> apresentado, o que poderia fazer?

Cada resposta será avaliada de acordo com o
gabarito previamente revisado pela F5.

### Critério preliminar de compreensão

- Cada resposta correta: 1 ponto.
- Cada resposta incorreta ou ausente: 0 pontos.
- Pontuação máxima: 4 pontos.
- Compreensão satisfatória: pelo menos 3 pontos,
  com acerto obrigatório da questão C3.

## 11. Questionário final de percepção

Solicitar que o participante avalie as seguintes
afirmações em uma escala de 1 a 5:

1. Foi fácil utilizar o Fatura Aberta.
2. As informações apresentadas foram claras.
3. Consegui compreender os resultados da análise.
4. Compreendi os limites da ferramenta.
5. A ferramenta ajudou a interpretar a fatura.
6. Eu utilizaria uma ferramenta semelhante
   para compreender minhas contas de energia.

Escala:

| Pontuação | Significado |
|---|---|
| 1 | Discordo totalmente |
| 2 | Discordo parcialmente |
| 3 | Nem concordo nem discordo |
| 4 | Concordo parcialmente |
| 5 | Concordo totalmente |

Essas respostas representam percepções subjetivas
e não substituem a avaliação objetiva de desempenho.

### Perguntas abertas

- Qual foi sua maior dificuldade?
- O que você mais gostou na ferramenta?
- O que poderia ser melhorado?
- Alguma informação ficou confusa?
- Encontrou alguma dificuldade de acessibilidade?

## 12. Orientações ao avaliador

Durante a aplicação:

- Manter postura neutra.
- Não corrigir respostas durante as tarefas.
- Não indicar onde está a divergência.
- Não revelar o gabarito.
- Não elogiar seletivamente respostas corretas.
- Não sugerir decisões.
- Permitir recursos de acessibilidade.
- Registrar pedidos de ajuda.
- Registrar problemas técnicos.
- Respeitar o ritmo e a autonomia do participante.

Quando solicitado auxílio, utilizar inicialmente
uma orientação neutra:

> Faça da maneira que considerar mais adequada,
> utilizando os recursos disponíveis.

Caso seja necessário fornecer ajuda substantiva,
registrar o ocorrido na ficha de observação.

## 13. Ficha de observação

| Campo | Registro |
|---|---|
| Código do participante | |
| Sequência experimental | |
| Versão do MVP | |
| Condição | |
| Identificador do caso | |
| Tarefa | |
| Decisão apresentada | |
| Decisão correta | |
| Tempo em segundos | |
| Tarefa concluída | |
| Auxílio solicitado | |
| Auxílio substantivo fornecido | |
| Falha técnica | |
| Barreira de acessibilidade | |
| Observações | |

Os registros individuais preenchidos deverão
permanecer fora do Git, em ambiente restrito.

## 14. Encerramento

> Agradecemos sua participação!
>
> Suas respostas contribuirão para identificar
> oportunidades de melhoria no Fatura Aberta.
>
> As atividades realizadas utilizaram faturas
> fictícias e não constituem orientação jurídica
> ou avaliação de uma cobrança real.

Após concluir todas as tarefas, o avaliador poderá
esclarecer os objetivos e as situações simuladas.

## 15. Sessão piloto

Antes da coleta principal, realizar uma sessão piloto
para verificar:

- Clareza das instruções.
- Equivalência dos casos.
- Adequação do limite de tempo.
- Funcionamento do MVP.
- Compreensão das perguntas.
- Adequação dos instrumentos de registro.
- Barreiras de acessibilidade.

Registrar os ajustes necessários antes da coleta
principal e atualizar a versão do roteiro.

A inclusão dos dados do piloto na amostra principal
não será automática.

## 16. Pendências antes da aplicação

- [ ] Selecionar os quatro casos sintéticos.
- [ ] Registrar seus identificadores.
- [ ] Validar os gabaritos técnicos com a F5.
- [ ] Confirmar a versão funcional do MVP com a F6.
- [ ] Revisar os instrumentos de avaliação.
- [ ] Confirmar os requisitos éticos institucionais.
- [ ] Revisar o termo de consentimento.
- [ ] Realizar a sessão piloto.
- [ ] Aprovar a versão final do roteiro.

## 17. Referências

- [Protocolo de usabilidade](protocolo-usabilidade.md).
- [Métricas oficiais](metricas.md).
- [Golden set](golden-set.md).
- [RIPD](../conformidade/ripd.md).
- [Política de dados](../conformidade/politica-de-dados.md).
- [Issue #47](https://github.com/grupo-8-residencia/Fatura-Aberta/issues/47).

Este roteiro constitui material preparatório.
Não representa sessões realizadas, participantes
recrutados ou resultados efetivamente coletados.
