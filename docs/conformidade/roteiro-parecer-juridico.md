# Roteiro da conversa com o docente de Direito

Material de apoio à issue `#4` (S1-04), elaborado pela Frente F1 — Produto, Pesquisa e Conformidade.

Este documento preserva o roteiro preparatório da consulta informal com docente de Direito e registra os encaminhamentos decorrentes da análise técnico-regulatória recebida.

Não constitui parecer jurídico formal.

!!! success "Situação atualizada em 29/11/2026"
    A consulta informal foi realizada por escrito com a docente de Direito Sarah Gleyce.
    O relatório técnico-regulatório foi recebido em 18/11/2026 e registrado em 25/11/2026.
    O registro documental foi revisado por Talita no PR #209 e integrado à branch `dev`
    em 26/11/2026, no commit `4a00b82`.

    A entrega documental da F1 está concluída. O encerramento administrativo da issue #4
    permanece pendente de alinhamento com a equipe.

!!! note "Histórico do planejamento"
    O prazo original para conclusão da consulta era 27/11/2026, fim da S5,
    conforme o Go condicional da S1.

    A equipe havia definido como decisão técnica a possibilidade de citação literal
    da norma, entre aspas e com referência canônica, como exceção ao bloqueio do RF-15.
    Essa decisão não deve ser interpretada como aprovação jurídica específica da
    docente sem evidência documental correspondente.

## 1. Objetivo

Avaliar a fronteira entre informar, mediante conferência de números e comparação
com tabelas públicas, e aconselhar juridicamente, atividade privativa da advocacia.

Os objetivos originalmente estabelecidos foram:

- Avaliar a lista de frases permitidas e proibidas para cada nível de evidência.
- Examinar os limites da minuta de pedido de esclarecimento do nível C.
- Avaliar o texto do aviso de transparência.
- Identificar limitações e possíveis ajustes no verificador RF-15.

Os resultados da consulta encontram-se consolidados em
[fronteira jurídica e diretrizes de comunicação](fronteira-juridica.md).

## 2. O produto em cinco linhas

1. O Fatura Aberta tem como escopo a leitura de faturas residenciais do Grupo B1
   da Neoenergia Brasília, no Distrito Federal.
2. Realiza conferências aritméticas dos dados da própria fatura (nível A)
   e comparações com tabelas oficiais aplicáveis, quando disponíveis (nível B).
3. Apresenta situações inconclusivas e disponibiliza informações sobre
   possibilidades de esclarecimento junto à distribuidora (nível C).
4. As verificações devem apresentar os dados, cálculos, fontes e períodos
   de vigência aplicáveis, bem como suas limitações.
5. O produto não deve declarar ilegalidade, calcular restituição ou orientar
   ação judicial.

As funcionalidades descritas representam o escopo e os requisitos do produto.
Sua implementação integral deve ser confirmada nas respectivas entregas técnicas.

## 3. Pontos avaliados

### 3.1. Natureza informacional — níveis A e B

O relatório técnico-regulatório diferencia conferência matemática,
comparação técnica e avaliação jurídica individualizada.

As verificações devem ser limitadas aos dados disponíveis, com identificação
das fontes utilizadas e das limitações das conclusões.

### 3.2. Vedação à conclusão jurídica

O produto deve evitar afirmações conclusivas sobre ilegalidade,
fraude, má-fé, direitos individuais ou valores a restituir.

A identificação de uma diferença matemática ou tarifária não constitui,
isoladamente, comprovação de irregularidade jurídica.

### 3.3. Escopo do pedido de esclarecimento — nível C

A minuta deve possuir finalidade estritamente administrativa e informativa,
limitando-se à solicitação de esclarecimentos e memória de cálculo.

Não deve apresentar tese jurídica individualizada, promessa de reparação,
estratégia processual ou representação do consumidor.

O titular deve permanecer responsável pela revisão e pelo eventual envio
da solicitação.

### 3.4. Aviso de transparência

O relatório recomenda que o aviso explique o caráter informativo da ferramenta,
as limitações das verificações e a ausência de garantia de correção integral
da cobrança.

Recomenda também a apresentação de avisos em quatro momentos:

- Antes do envio da fatura.
- Na tela de resultados.
- Na geração da minuta.
- Na política de privacidade.

A implementação dessas recomendações deve ser acompanhada pela equipe técnica.

## 4. Perguntas abertas do roteiro original

As perguntas abaixo foram elaboradas na etapa de preparação da consulta.
Sua preservação possui finalidade histórica e não representa transcrição
literal das perguntas efetivamente encaminhadas à docente.

- A minuta de nível C pode ser considerada atividade privativa da advocacia?
  Em que ponto ela deixaria de ser um simples pedido de informação?
- O que muda se o usuário editar a minuta antes de enviá-la?
- Citar o artigo e a vigência de uma norma ao lado de um achado equivale
  a uma opinião jurídica?
- A frase "diverge da tabela oficial que conseguimos obter" é neutra o bastante?
- Há risco em encaminhar o usuário ao Procon-DF ou à Defensoria Pública?
- Quais cuidados adicionais com o uso de IA generativa, incluindo a eventual
  pertinência da Recomendação nº 001/2024 do CFOAB, devem ser considerados?

As respostas e recomendações documentadas devem ser consultadas no
relatório técnico-regulatório e no documento de fronteira jurídica.

A presença de uma referência normativa neste roteiro não representa
validação específica de sua aplicabilidade ao projeto.

## 5. Frases por nível de evidência

A tabela abaixo apresenta a correspondência entre as frases originalmente
propostas e as avaliações registradas no relatório técnico-regulatório.

| Nível | Frase originalmente proposta | Avaliação registrada | Referência |
|---|---|---|---|
| A | O produto entre consumo faturado e tarifa impressa diverge do valor cobrado na linha. | Reformular | A3, relatório, pág. 18 |
| A | A soma aritmética dos itens listados na fatura difere do total geral impresso. | Adequada com ressalvas | A1, relatório, pág. 17 |
| A | O consumo faturado não corresponde à diferença entre leitura atual e leitura anterior. | Reformular | A2, relatório, pág. 17 |
| B | A tarifa unitária impressa diverge da tabela oficial da ANEEL vigente na data de referência que conseguimos obter. | Reformular | B1, relatório, pág. 18 |
| B | O valor adicional de bandeira tarifária difere do patamar publicado pela ANEEL para o mês de referência. | Reformular | B2, relatório, pág. 19 |
| C | Há indício que não pode ser confirmado apenas com os dados impressos na fatura; recomenda-se solicitar memória de cálculo à distribuidora. | Reformular | C1, relatório, pág. 19 |
| C | Não há evidência suficiente nas normas vigentes indexadas para concluir sobre este item. | Orientação correspondente de abstenção: explicitar que a ausência de conclusão não significa validação do valor. | C2, relatório, pág. 20 |

A redação completa das frases recomendadas encontra-se na seção 3 de
[fronteira-juridica.md](fronteira-juridica.md).

A última linha apresenta correspondência temática com a avaliação C2,
não uma confirmação de que a frase original tenha sido examinada literalmente.

### 5.1. Aviso geral de transparência

A avaliação do item G1, na página 21 do relatório, considerou o aviso
original adequado com complementações.

Redação recomendada registrada no documento de fronteira jurídica:

> Esta ferramenta realiza conferências informativas com base nos dados
> identificados na fatura e nas fontes regulatórias indicadas. Os resultados
> estão limitados às verificações efetivamente realizadas e não representam
> garantia de correção integral da cobrança, conclusão sobre sua legalidade
> ou reconhecimento de direitos individuais. A análise não substitui
> avaliação técnica ou jurídica especializada.

## 6. Expressões bloqueadas — RF-15

O roteiro original previa o bloqueio de expressões relacionadas à
qualificação jurídica conclusiva, reparação financeira e aconselhamento
processual.

| Regra | Exemplos de termos | Orientação registrada |
|---|---|---|
| Qualificação jurídica conclusiva | ilegal, ilegalidade, ilícito, crime, criminoso, fraude, roubo, extorsão | Bloquear quando utilizados como conclusão jurídica ou acusação individualizada. |
| Reparação financeira | restituição, ressarcimento, repetição de indébito, danos morais, indenização, devolução em dobro | Bloquear reconhecimento de direitos, estimativas ou promessas de reparação. |
| Aconselhamento processual | ação judicial, juizado especial, petição inicial, causa ganha, processar | Bloquear aconselhamento ou estratégia processual individualizada. |

O relatório técnico-regulatório, nas páginas 22 e 23, recomenda substituir
a dependência exclusiva de palavras isoladas por uma avaliação contextual.

### 6.1. Classificação contextual recomendada

1. **Contexto informativo ou delimitação negativa de escopo:** permitido
   quando não caracteriza aconselhamento individualizado.
2. **Expressão ambígua ou conclusão parcial:** exige revisão ou moderação
   contextual.
3. **Conclusão jurídica, acusação ou aconselhamento individualizado:**
   exige bloqueio e substituição por alternativa neutra.

### 6.2. Citação literal de normas

A exceção para citação literal de dispositivo normativo entre aspas,
acompanhada de referência canônica, constitui uma decisão técnica
previamente registrada pela equipe.

A recomendação de avaliação contextual do relatório é compatível com
a necessidade de diferenciar informação normativa de afirmações
individualizadas.

Entretanto, não se atribui à docente uma aprovação específica da
implementação dessa exceção sem registro documental correspondente.

A evolução do RF-15 e seus mecanismos de auditoria é acompanhada nas
issues #169 e #195.

## 7. Ficha de registro consolidada

| Campo | Valor |
|---|---|
| Data de recebimento do relatório | 18/11/2026 |
| Data do registro documental | 25/11/2026 |
| Modalidade | Consulta informal por escrito |
| Participante da equipe | Natália, líder da Frente F1 |
| Docente consultada | Sarah Gleyce |
| Instituição do docente | Não documentada neste registro |
| Área do docente | Direito |
| Autorização específica para registro ou divulgação | Não documentada neste registro |
| Material recebido | Relatório técnico-regulatório de 35 páginas |
| Conclusões sobre os quatro pontos | Registradas na seção 3 deste documento e em fronteira-juridica.md |
| Ajustes pedidos à lista de frases | Registrados na seção 3 de fronteira-juridica.md |
| Ajustes à lista de termos bloqueados | Classificação contextual em três níveis, conforme páginas 22 e 23 do relatório |
| Aviso de transparência recomendado | Item G1, página 21 do relatório |
| Revisão documental | Talita, PR #209 |
| Integração à dev | 26/11/2026, commit 4a00b82 |
| Próximos passos | Acompanhamento das recomendações técnicas e encerramento administrativo da issue #4 |

### 7.1. Evidência e ressalva documental

O relatório original encontra-se em:

[Análise jurídico-regulatória do Fatura Aberta](../assets/analise-juridico-regulatoria-fatura-aberta.pdf).

O PDF não apresenta assinatura ou identificação nominal de Sarah Gleyce.

A vinculação do relatório à docente foi registrada mediante confirmação
direta da responsável pela Frente F1.

A data de 18/11/2026 corresponde ao recebimento do relatório, não havendo
registro de horário ou data exata de início da consulta.

## 8. Perguntas complementares para acompanhamento da equipe

As perguntas abaixo foram propostas pela F1 durante a preparação da consulta
e permanecem relevantes para a evolução do produto.

- Se a ferramenta apresentar uma divergência incorreta, quais responsabilidades
  e medidas preventivas devem ser consideradas?
- Quais cuidados são necessários para proteger os dados pessoais presentes
  nas faturas, conforme a LGPD?
- Como informar ao consumidor que uma norma ou tabela tarifária pode estar
  desatualizada?
- Como comunicar resultados inconclusivos sem transmitir a impressão de que
  a cobrança foi considerada correta?
- Termos como "cobrança indevida", "irregularidade" e "inconsistência"
  apresentam riscos jurídicos diferentes?

As recomendações documentadas no relatório orientam o acompanhamento
dessas questões, sem representar garantia de conformidade integral
da implementação.

A validação dos controles técnicos deve ser registrada nas respectivas
entregas de desenvolvimento e avaliação.

## 9. Encaminhamentos e situação da issue #4

A entrega documental da consulta informal foi consolidada no PR #209,
revisado por Talita e integrado à branch `dev` em 26/11/2026.

Referências:

- [Issue #4](https://github.com/grupo-8-residencia/Fatura-Aberta/issues/4).
- [PR #209](https://github.com/grupo-8-residencia/Fatura-Aberta/pull/209).
- [Fronteira jurídica](fronteira-juridica.md).
- [Registro da consulta com Sarah Gleyce](consulta-juridica-sarah-gleyce.md).
- [Recomendações jurídico-regulatórias](recomendacoes-juridico-regulatorias.md).

### 9.1. Acompanhamento da entrega

- [x] Preparação do roteiro da consulta.
- [x] Consulta informal realizada por escrito.
- [x] Recebimento do relatório técnico-regulatório.
- [x] Documentação das avaliações e recomendações.
- [x] Revisão por pares do registro documental.
- [x] Integração do PR #209 à branch dev.
- [ ] Encerramento administrativo da issue #4.

O PR #209 contém a referência `Closes #4`, mas foi integrado à branch `dev`,
que não é a branch padrão do repositório.

O encerramento administrativo da issue permanece sujeito ao alinhamento
com a equipe.

Esta atualização documental não representa nova consulta jurídica,
aprovação adicional da docente ou auditoria da implementação técnica.
