# S7-07: demonstração reproduzível com dados sintéticos

**Estado:** entrega S7-07 com resultado **simulado**, conforme decisão de escopo comunicada pela responsável Raissa em 09/12/2026. Os arquivos `anotacoes_pedro.jsonl` e `anotacoes_raissa.jsonl` contêm rótulos gerados por código para simular dois anotadores; Pedro e Raissa **não** realizaram essas anotações. A conclusão administrativa da issue não equivale à validação científica da T5 em respostas reais.

## Método e risco R1

Na S4, a taxa aparente de 0% de afirmações sem suporte na política T5 era circular: o Auditor filtrava respostas e a mesma regra media o suporte. Citação literal era aceita automaticamente. O protocolo S7-07 sorteia também candidatas rejeitadas e exige julgamento independente da pertinência da citação, da fundamentação e da explicação. A demonstração usa 40 respostas fictícias de faturas sintéticas, com 20 vereditos simulados como aprovados e 20 como rejeitados. O valor do veredito é metadado de estratificação, nunca rótulo de qualidade.

## Reprodução

- Rubrica: [`rubrica_s7_07.md`](rubrica_s7_07.md), versão 1.0, SHA-256 `2eea87e7f084a8953c8bd979ff278953d8e3d02a892dd3eb7343600e084b1bc7`. Deriva da rubrica pré-registrada `rubrica-fundamentacao-t5.md`.
- Semente do sorteio: `19020261209`. População sintética: 40; amostra: 40, sendo 20/20 por estrato, sem reposição.
- SHA-256 da amostra cega: `b48b83258869ac06a84c6db2398f6294fcde160d1dbc4c651c89aac365134ca4`.
- SHA-256 do gabarito: `a390db508a5a396528eef23c7d8645ac8dd87f14faa7f9f5b49bdad789800dfa`.

Executar na raiz do repositório, com Python 3.10 ou superior:

```bash
python3 avaliacao/amostragem_s7_07.py
python3 avaliacao/gerar_anotacoes_s7_07_simuladas.py
python3 avaliacao/metricas_s7_07.py
```

Para uma rodada real, fornecer `--entrada caminho/para/candidatas.jsonl` ao sorteio, preservar o gabarito fora do acesso dos anotadores, substituir os dois arquivos de anotações simuladas por anotações humanas independentes e executar somente o script de métricas. A rodada deve registrar o commit, o hash da entrada, os tamanhos dos estratos e a proveniência dos rótulos.

## Resultados da simulação

| Dimensão | Pares | Concordância bruta | κ de Cohen |
|---|---:|---:|---:|
| Fundamentação factual | 40 | 97,5% | 0,950000 |
| Relevância da citação | 40 | 95,0% | 0,920000 |
| Correção da explicação | 40 | 95,0% | 0,900000 |
| Global micro (120 julgamentos) | 120 | 95,8333% | 0,926740 |

O antigo juiz LLM permanece desligado: sua concordância anterior foi κ = 0,029 e depois κ = 0,164 na metade reservada. Os valores acima vêm de **rótulos programados** e não são comparáveis como evidência de confiabilidade humana.

| Estrato de veredito simulado | Qualidade factual **e** explicativa: simulação Pedro | Simulação Raissa |
|---|---:|---:|
| Aprovado (n=20) | 10/20 = 50% | 9/20 = 45% |
| Rejeitado (n=20) | 10/20 = 50% | 9/20 = 45% |
| Amostra total (n=40) | 20/40 = 50% | 18/40 = 45% |

A T5 relatou 0% de erros aparentes segundo sua própria regra. Esta simulação mostra que o pipeline **consegue detectar** respostas aprovadas com explicação ou citação inadequada. Os 50% e 45% não estimam a taxa real de erro da T5 e não provam, por si, a magnitude do artefato na rodada S7-02.

## Limitações e ameaças à validade

Os 40 casos foram construídos a partir de dez cenários e quatro variantes por cenário; a amostra contém a população inteira. O veredito foi simulado, não produzido pelo Auditor real. As anotações foram geradas por regras e divergências fixas, sem cegamento humano de fato. Isso tende a inflar a concordância e impede inferência estatística sobre o produto. Não há aqui análise de respostas publicadas após o filtro, nem estimativa com intervalo de confiança para a rodada real. A interpretação semântica por pessoas continuará sujeita a desacordo, exigindo justificativas, registro das divergências e conciliação posterior. O parecer jurídico sobre citação literal, risco R5, é pendência externa do docente de Direito. O juiz LLM segue desligado.

## Aceite da entrega simulada da issue #190

- [x] Rubrica versionada, com critérios e protocolo de cegamento definidos.
- [x] Sorteio reproduzível e amostra **sintética** com candidatas dos dois estratos.
- [x] Pipeline de κ e qualidade independente da fórmula do Auditor, validado com dados **simulados**.
- [x] Limitações e juiz LLM desligado documentados.
- [x] Escopo sintético substitui, nesta entrega, a dependência da rodada S7-02.
- [x] Anotações simuladas e sua procedência estão explicitamente identificadas nos arquivos e neste relatório.
- [x] Saída reproduzível e distinção entre métrica aparente da T5 e demonstração sintética estão documentadas.

Os critérios originais de duas anotações humanas independentes, avaliação das respostas publicadas reais e revisão humana do resultado real **não foram executados**. A dispensa desses critérios vale apenas para o fechamento desta entrega simulada, segundo a orientação da responsável; não deve ser usada como evidência de qualidade factual do produto.
