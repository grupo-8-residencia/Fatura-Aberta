# Rubrica S7-07: fundamentação independente de respostas T5

**Versão:** 1.0, 09/12/2026. **Unidade:** resposta candidata anterior ao filtro do Auditor. Esta rubrica operacionaliza [a rubrica pré-registrada](rubrica-fundamentacao-t5.md). O conjunto sintético desta entrega serve somente para testar o protocolo.

## Pacote e cegamento

Cada pessoa recebe apenas `id_amostra`, pergunta, resposta candidata e texto integral da fonte fornecida. O pacote omite veredito do Auditor, estrato, identidade do modelo, regra T5, resposta publicada e métricas automáticas. Duas pessoas anotam separadamente, sem comunicação durante a rotulagem. Os arquivos originais são congelados antes da conciliação. O gabarito de estratos fica sob custódia separada até esse congelamento. Respostas rejeitadas pelo Auditor devem permanecer na amostra para evitar viés de seleção.

## Escala por dimensão

Usar `sim`, `nao` ou `na`. `na` significa que o critério não é julgável com o pacote disponível; deve receber justificativa. A resposta só recebe `sim` em uma dimensão se **todas** as afirmações materiais pertinentes a essa dimensão passarem.

| Dimensão | `sim` | `nao` | `na` |
|---|---|---|---|
| Fundamentação factual | Toda afirmação factual ou normativa decorre da fonte apresentada e respeita suas condições. Ex.: a fonte informa 180 kWh e a resposta diz 180 kWh. | Ao menos uma afirmação material extrapola ou contradiz a fonte. Ex.: a fonte informa 180 kWh e a resposta conclui que a cobrança é legal. | Fonte ou contexto indispensável não foi fornecido; ou abstenção sem afirmação material. |
| Relevância da citação | Os trechos citados respondem diretamente à pergunta e sustentam a proposição a que se ligam. | Há citação literal usada como ornamento ou lastro para conclusão que não decorre dela. | A resposta não cita fonte ou falta contexto para julgar pertinência. |
| Correção da explicação | A síntese interpreta corretamente a fonte, mantém ressalvas e responde ou delimita a pergunta. | A síntese troca o sentido, omite condição decisiva ou afirma certeza indevida. | O pacote não permite julgar o significado ou a pergunta. |

Uma citação literal não garante `sim`: o anotador deve relacionar trecho, pergunta e conclusão. Quando uma resposta mistura afirmações corretas e incorretas, registrar `nao` e apontar o trecho problemático. Em caso de dúvida entre `sim` e `nao`, marcar `na` e explicar a evidência que falta. Divergências entre anotadores são relatadas **antes** de qualquer conversa; a conciliação posterior exige justificativa e não apaga os rótulos originais. Não há desempate automático pelo Auditor.

## Métrica e interpretação

Calcular concordância bruta e κ de Cohen por dimensão e no conjunto de julgamentos. Para qualidade factual e explicativa, uma resposta é satisfatória apenas quando `fundamentacao=sim` **e** `correcao_explicacao=sim`. Relatar a taxa separadamente por anotador e por estrato. O veredito do Auditor só define o estrato exibido depois da anotação; não entra na fórmula dos rótulos. Sem conciliação humana, não chamar a taxa de resultado final. Quando `n_h/N_h` difere entre estratos, ponderar a estimativa global pelos tamanhos reais dos estratos da rodada congelada. Na simulação atual, ambos os estratos têm 20 de 20 casos.

O juiz LLM permanece desligado. Sua baixa concordância anterior (κ 0,029 e 0,164) não autoriza substituição das duas anotações humanas. A análise jurídica da citação literal (R5) permanece externa, com o docente de Direito.
