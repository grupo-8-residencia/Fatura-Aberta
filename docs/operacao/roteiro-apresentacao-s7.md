# Roteiro de apresentação e demonstração — Sprint 7

## 1. Identificação

- Projeto: Fatura Aberta
- Equipe: Grupo 8
- Programa: Residência em Inteligência Artificial — UnB e Instituto Eldorado
- Sprint: S7
- Issue: #50
- Frente responsável pela organização: F1 — Produto, Pesquisa e Conformidade
- Responsável: Natália Evelin Maria dos Santos
- Tech Lead: Pedro
- Status: proposta de roteiro para alinhamento com a equipe.

## 2. Objetivo da apresentação

Apresentar o Fatura Aberta como uma solução de apoio à compreensão das faturas de energia elétrica, demonstrando a integração entre inteligência artificial, regras determinísticas, recuperação de informações normativas, transparência e proteção de dados.

A apresentação deverá destacar as funcionalidades implementadas, os resultados efetivamente obtidos, as limitações identificadas e a capacidade de execução local da jornada principal.

## 3. Estrutura proposta

O tempo estimado é de 10 minutos, sujeito à confirmação da equipe e dos mentores.

| Etapa | Conteúdo | Tempo |
| --- | --- | --- |
| 1 | Apresentação do projeto | 30 segundos |
| 2 | Problema e público-alvo | 1 minuto |
| 3 | Proposta de solução | 1 minuto |
| 4 | Arquitetura e inteligência artificial | 1 minuto e 30 segundos |
| 5 | Demonstração prática | 3 minutos |
| 6 | Resultados e avaliação | 1 minuto |
| 7 | Privacidade e conformidade | 1 minuto |
| 8 | Contingência offline e encerramento | 1 minuto |
| Total | | 10 minutos |

A distribuição das falas será definida em conjunto com os integrantes das frentes F1 a F6.

## 4. Estrutura dos slides e roteiro de fala

### Slide 1 — Apresentação

Título:

Fatura Aberta — Inteligência artificial e transparência na compreensão da conta de energia.

Conteúdo:

- Nome do projeto.
- Grupo 8.
- Residência em Inteligência Artificial.
- Identificação dos integrantes.
- Identidade visual do projeto.

Sugestão de fala:

"O Fatura Aberta é uma solução desenvolvida durante a Residência em Inteligência Artificial, com o propósito de ajudar consumidores a compreender suas contas de energia elétrica e identificar situações que necessitam de esclarecimentos."

### Slide 2 — Problema

Conteúdo:

- Complexidade das informações presentes nas faturas.
- Dificuldade de interpretação de tarifas, tributos e consumo.
- Assimetria de informação entre consumidores e distribuidoras.
- Dificuldade de acesso e compreensão das normas regulatórias.

Sugestão de fala:

"Uma conta de energia apresenta informações técnicas que nem sempre são compreendidas pelo consumidor. Essa dificuldade pode comprometer sua capacidade de identificar diferenças, compreender cobranças e buscar esclarecimentos de maneira fundamentada."

### Slide 3 — Proposta de solução

Conteúdo:

- Extração de informações da fatura.
- Confirmação dos dados pelo usuário.
- Conferência automatizada.
- Comparação com referências tarifárias.
- Fundamentação normativa.
- Orientações em linguagem acessível.

Sugestão de fala:

"Nossa proposta é transformar informações técnicas da fatura em resultados compreensíveis, permitindo ao consumidor identificar o que foi verificado, quais diferenças foram encontradas e em quais situações não existem dados suficientes para uma conclusão."

### Slide 4 — Arquitetura da solução

Conteúdo:

- Interface web.
- API de processamento.
- Extração de dados.
- Motor determinístico de conferência.
- Base tarifária.
- Recuperação de informações normativas por RAG.
- Orquestração de agentes.
- Modelos de linguagem.
- Auditoria das respostas.

Fluxo simplificado:

Fatura → Extração → Confirmação dos dados → Motor de conferência → Recuperação normativa → Geração e auditoria da resposta → Apresentação ao usuário.

Sugestão de fala:

"A arquitetura combina mecanismos determinísticos e inteligência artificial. Os cálculos são realizados pelo motor de regras, enquanto a recuperação normativa e os agentes auxiliam na elaboração de respostas fundamentadas e compreensíveis."

O detalhamento técnico deverá ser validado pelas frentes responsáveis.

### Slide 5 — Inteligência artificial responsável

Conteúdo:

- Agente Pesquisador.
- Agente Analista.
- Agente Auditor.
- Agente Comunicador.
- Recuperação de referências normativas.
- Tratamento de incertezas e abstenção.

Sugestão de fala:

"A inteligência artificial não atua como autoridade regulatória. Sua função é complementar a conferência, recuperando referências normativas e produzindo respostas submetidas a mecanismos de auditoria. Quando não há informação suficiente, a solução deve reconhecer essa limitação."

### Slide 6 — Demonstração prática

Demonstrar a jornada principal utilizando uma fatura sintética.

- Carregamento do PDF.
- Extração das informações.
- Confirmação dos dados.
- Conferência dos valores.
- Identificação dos cartões de decisão.
- Pergunta sobre uma situação regulatória.
- Apresentação da resposta fundamentada.

A execução deverá seguir o roteiro descrito na seção 5.

### Slide 7 — Resultados técnicos

Apresentar os resultados do teste realizado em 07/12/2026, no commit e200f4a.

| Indicador | Resultado observado |
| --- | --- |
| Extração do PDF | HTTP 200 |
| Conferência da fatura | HTTP 200 |
| Inferência local | Ollama — qwen2.5:3b |
| Utilização do cache de respostas | Não |
| Auditor | Status ok |
| Fundamentação normativa | HTTP 200 |
| Citações normativas | 1 |
| Tempo da inferência | 5,20 segundos |
| Tempo da resposta completa | 5,21 segundos |

Sugestão de fala:

"Durante o teste funcional, a aplicação executou a jornada principal utilizando o Ollama localmente. Os registros confirmaram uma nova inferência sem utilização do cache de respostas e a passagem da resposta pelo agente Auditor."

Os tempos apresentados correspondem a uma execução específica, não constituindo um benchmark.

**Resultados para apresentar.** Na rodada congelada, o motor B1 acertou 200/200 faturas sintéticas, com zero falsos alarmes nas 118 corretas. A política T5 acertou 93,3% das 120 perguntas no critério daquela avaliação. Nas nove fotos reais de desenvolvimento, uma chegou à análise e oito exigiram completar campos. O OCR recuperou sete meses, sete totais, três consumos e três linhas completas de ICMS. Demonstre como a pessoa revisa uma leitura parcial. A homologação depende de 40 fotos independentes e do respectivo gabarito. [Resultados B1–B5](../avaliacao/relatorio-final.md) · [Resultados do OCR](../avaliacao/relatorio-s5.md#rodada-s7-nas-mesmas-nove-fotos)

### Slide 8 — Avaliação de usabilidade

Conteúdo previsto:

- Metodologia de avaliação.
- Perfil dos participantes.
- Tarefas realizadas.
- Taxa de conclusão.
- Compreensão dos resultados.
- Tempo de execução.
- Principais dificuldades identificadas.

Fonte prevista: estudo de usabilidade da issue #47.

Os resultados quantitativos e qualitativos somente deverão ser apresentados após a consolidação das evidências e a validação da equipe.

Caso o estudo ainda não esteja concluído, apresentar a metodologia e seu status, sem atribuir resultados não obtidos.

### Slide 9 — Privacidade e conformidade

Conteúdo:

- Utilização de faturas sintéticas na demonstração.
- Minimização da exposição de dados pessoais.
- Requisitos de privacidade e proteção de dados.
- Transparência sobre as limitações da solução.
- Documentação de riscos e medidas de proteção.
- Relatório de Impacto à Proteção de Dados Pessoais — RIPD.

Sugestão de fala:

"O desenvolvimento também contempla a proteção de dados pessoais e a transparência das informações apresentadas. A ferramenta possui finalidade acadêmica e informativa e não substitui os órgãos competentes."

O RIPD documenta riscos e medidas de proteção. Sua revisão técnica não deverá ser apresentada como certificação de conformidade integral com a LGPD ou aprovação jurídica definitiva.

### Slide 10 — Contingência offline

Conteúdo:

- Plano A: aplicação publicada.
- Plano B: execução local com Docker e Ollama.
- Plano C: vídeo, apresentação e evidências armazenadas localmente.

Sugestão de fala:

"Para garantir a continuidade da demonstração, estruturamos um plano de contingência. A jornada principal foi testada com a conexão externa desativada, incluindo a geração de uma resposta normativa por um modelo local."

A evidência de rede e os registros da inferência encontram-se descritos no documento do plano offline.

Referência: [Plano de contingência offline](plano-offline-s7.md).

### Slide 11 — Encerramento

Conteúdo:

- Transparência.
- Compreensão da informação.
- Autonomia do consumidor.
- Inteligência artificial responsável.
- Próximos passos.

Sugestão de fala:

"O Fatura Aberta busca aproximar o consumidor das informações presentes em sua conta de energia. Mais do que apresentar resultados automatizados, a proposta é oferecer condições para que o usuário compreenda essas informações e possa tomar decisões mais conscientes e fundamentadas."

## 5. Roteiro da demonstração prática

### Etapa 1 — Apresentar a aplicação

Abrir a aplicação no ambiente selecionado.

Apresentar brevemente a interface e explicar sua finalidade.

### Etapa 2 — Carregar a fatura

Utilizar o arquivo:

`docs/assets/demo-s5/fatura-sintetica-demo.pdf`

Explicar que se trata de uma fatura sintética, utilizada para preservar a privacidade de consumidores reais.

### Etapa 3 — Confirmar os dados

Apresentar os dados extraídos:

- Distribuidora: Neoenergia Brasília.
- Referência: 06/2026.
- Consumo: 120 kWh.
- Total informado: R$ 130,40.
- Bandeira tarifária: amarela.

Explicar a importância da confirmação dos dados pelo usuário antes da análise.

### Etapa 4 — Apresentar a conferência

Demonstrar os sete cartões de decisão esperados no cenário testado.

| Verificação | Resultado esperado |
| --- | --- |
| Consumo medido | Compatível |
| Total da fatura | Compatível |
| Linha Consumo-TUSD | Compatível |
| Linha Consumo-TE | Compatível |
| ICMS | Compatível |
| Tarifa TUSD+TE | Divergência identificada |
| Bandeira tarifária | Dados insuficientes |

Destacar que a identificação de uma divergência não equivale à confirmação de cobrança indevida.

Neste PDF, a linha de bandeira informa o valor cobrado e omite o preço unitário sem tributos. Mostre a referência mensal no cartão e explique por que a pessoa precisa conferir esse preço na fatura original.

### Etapa 5 — Demonstrar a fundamentação normativa

Inserir a pergunta:

> Como o consumo desta fatura deve ser ajustado se o intervalo entre leituras passar de 33 dias?

Resultado esperado:

- Recuperação de referência normativa pertinente.
- Fundamentação no art. 285 da REN ANEEL nº 1.000/2021.
- Apresentação da citação normativa.
- Ressalva sobre a necessidade dos dados específicos da fatura para aplicação da norma.

Na execução local, verificar nos logs:

- Provedor Ollama.
- Modelo qwen2.5:3b.
- do_cache: false.
- Auditor com status ok.
- Origem analista_auditado.
- HTTP 200 na rota /perguntar.

### Etapa 6 — Encerrar a demonstração

Apresentar as possibilidades de consulta, revisão e exportação do relatório.

Explicar novamente que a ferramenta possui finalidade informativa e não substitui os canais oficiais.

A localização dos comandos de exportação deverá ser conferida na versão utilizada durante a apresentação, considerando as alterações recentes na interface.

## 6. Distribuição das responsabilidades

| Responsabilidade | Responsável |
| --- | --- |
| Organização do roteiro e plano offline | Natália — F1 |
| Alinhamento técnico da apresentação | Pedro — Tech Lead |
| Validação do conteúdo de cada frente | Lideranças F1 a F6 |
| Consolidação dos resultados de usabilidade | A alinhar com as frentes envolvidas |
| Operação da demonstração | A definir |
| Controle do tempo | A definir |
| Acionamento do plano de contingência | A definir |
| Registro das evidências do ensaio | A definir |

## 7. Checklist antes da apresentação

- [ ] Confirmar o tempo oficial da apresentação.
- [ ] Validar a estrutura dos slides com a equipe.
- [ ] Definir a divisão das falas.
- [ ] Consolidar os resultados das frentes F1 a F6.
- [ ] Validar os resultados disponíveis da issue #47.
- [ ] Confirmar o commit da versão que será demonstrada.
- [ ] Verificar a aplicação publicada.
- [ ] Preparar Docker e Ollama no computador da demonstração.
- [ ] Disponibilizar a fatura sintética localmente.
- [ ] Incorporar os arquivos originais de evidência.
- [ ] Preparar vídeo e capturas de tela de contingência.
- [ ] Testar a reprodução offline do vídeo.
- [ ] Salvar a apresentação em formato editável e PDF.
- [ ] Realizar pelo menos um ensaio completo.
- [ ] Registrar ajustes identificados durante o ensaio.

## 8. Registro do ensaio

### Ensaio 01

| Campo | Registro |
| --- | --- |
| Data | A definir |
| Horário | A definir |
| Participantes | A definir |
| Versão demonstrada | A definir |
| Ambiente utilizado | A definir |
| Duração planejada | 10 minutos — proposta |
| Duração real | Pendente |
| Jornada completa executada | Pendente |
| Plano de contingência verificado | Pendente |
| Problemas identificados | Pendente |
| Ajustes necessários | Pendente |
| Resultado do ensaio | Pendente |

### Evidências previstas

- Registro dos participantes e da data.
- Tempo total da apresentação.
- Capturas de tela ou gravação da demonstração.
- Registro de falhas e ajustes.
- Confirmação da execução completa do roteiro.

## 9. Critérios de aceite

| Critério | Situação |
| --- | --- |
| Apresentação preparada | Roteiro e apresentação colaborativa disponíveis na [issue #50](https://github.com/grupo-8-residencia/Fatura-Aberta/issues/50). A equipe ainda precisa revisar os slides, dividir as falas e exportar o PDF. |
| Pelo menos um ensaio completo | Pendente |
| Plano offline testado sem rede | Jornada validada sem rede em 09/12. O [registro do teste](validacao-offline-s7.md) reúne as evidências e as limitações. |

## 10. Documentos relacionados

- [Plano de contingência offline](plano-offline-s7.md)
- [Demonstração da Sprint 6](demo-s6.md)
- [Configuração do Ollama local](ollama-local.md)
- [Relatório de Impacto à Proteção de Dados](../conformidade/ripd.md)
- [Issue #50](https://github.com/grupo-8-residencia/Fatura-Aberta/issues/50)
- [Issue #47](https://github.com/grupo-8-residencia/Fatura-Aberta/issues/47)

## 11. Considerações finais

Este roteiro constitui uma proposta inicial para organização da apresentação da Sprint 7.

Os resultados, a divisão das falas, a duração oficial e a versão final da demonstração deverão ser alinhados com a equipe.

A conclusão da issue #50 dependerá da preparação da apresentação, da consolidação das evidências e da realização de pelo menos um ensaio completo.
