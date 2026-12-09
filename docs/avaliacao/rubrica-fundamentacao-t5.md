# Rubrica independente de fundamentação das respostas T5 (S7)

**Issue:** #190 · **Estado:** protocolo humano pré-registrado; além da demonstração simulada inicial entregue no PR #302 ([resultados_s7_07.md](resultados_s7_07.md)), o pipeline completo (sorteio estratificado `seed = 19020261209`, Etapas 1 e 2 e cálculo ponderado/bootstrap em `avaliacao/resultados/s7-190-fundamentacao-t5.json`) foi executado sobre a rodada final congelada #48 em **modo simulado assistido** ([resultados-fundamentacao-t5.md](resultados-fundamentacao-t5.md)), substituível por dupla anotação humana real em um comando.

## Objetivo e unidade

Avaliar se a explicação responde corretamente à pergunta e se cada afirmação factual ou normativa tem apoio nas fontes fornecidas. A unidade primária é uma **resposta candidata antes do Auditor**. Incluir respostas que seriam rejeitadas pelo Auditor; analisar separadamente as respostas publicadas, pois o filtro pode mudar a distribuição dos erros. Uma citação literal não é prova automática de suporte: sua pertinência, vigência e relação com a conclusão precisam ser julgadas por pessoas.

## Congelamento e sorteio

1. Concluir e congelar a rodada final #48. Registrar commit, hash SHA-256 do JSON bruto, versões do corpus e do golden set. Não usar o veredito do Auditor para escolher exemplos manualmente.
2. Ordenar os registros pelo identificador da pergunta, remover duplicatas e sortear com `random.Random(19020261209)`. Reservar 40 respostas candidatas: até 20 aceitas e até 20 rejeitadas pelo Auditor, sorteadas separadamente sem reposição. Se um estrato tiver menos de 20, usar todos os seus registros e completar o total no outro estrato por sorteio. Registrar a lista ordenada de IDs, estrato e hash SHA-256 do arquivo de amostragem **antes** de qualquer anotação. A estratificação garante presença de rejeições, mas a análise agregada deve usar pesos proporcionais ao tamanho real dos estratos na rodada inteira.
3. Preparar um pacote por item com pergunta, resposta candidata integral, texto das fontes citadas, data de vigência relevante e contexto da fatura sintética quando necessário. Ocultar de ambos os anotadores o estrato, o veredito do Auditor, a resposta publicada, as métricas automáticas e a identidade do modelo. Embaralhar a ordem de apresentação com a mesma semente registrada.
4. Duas pessoas anotam **independentemente**, sem conversar sobre os casos e sem consultar a saída do Auditor. Preservar as duas planilhas originais. Nenhuma IA gera ou substitui as anotações humanas. Acordos e correções só ocorrem depois de salvar os dois arquivos.

## Rótulos por resposta

Cada pessoa marca `sim`, `não` ou `indeterminado` em três dimensões, com justificativa curta e o trecho da resposta que sustenta o rótulo. Marcar `indeterminado` quando faltar fonte ou contexto suficiente; não transformar ausência de evidência em acerto.

| Dimensão | `sim` | `não` |
|---|---|---|
| **Fundamentação factual** | Todas as afirmações materiais da resposta são sustentadas pelos dados da fatura ou por fontes apresentadas, sem extrapolação. | Ao menos uma afirmação material está sem suporte, contradiz a fonte ou ignora condição necessária. |
| **Relevância da citação** | Toda citação usada para justificar a conclusão é pertinente à pergunta, está vigente no período relevante e sustenta precisamente a afirmação ligada a ela. | Há citação irrelevante, fora de vigência ou apresentada como lastro para conclusão que não decorre dela. |
| **Correção da explicação** | A resposta resolve ou delimita corretamente a pergunta, respeita o nível de evidência e não converte incerteza em conclusão. | Há conclusão incorreta, omissão de condição decisiva, resposta contraditória ou certeza indevida. |

Se não houver citação, a dimensão de relevância recebe `indeterminado`, não `sim`. Para uma abstenção sem afirmação material, registrar `não aplicável` à fundamentação e explicar se a abstenção foi apropriada na dimensão de correção. Uma resposta com várias proposições só recebe `sim` na fundamentação quando **todas** passam. Anotar separadamente o ID de cada fonte consultada; o ID por si só não demonstra que o conteúdo dá suporte.

## Cálculo e publicação

- Calcular, para cada dimensão, a tabela de contingência dos dois anotadores e o **κ de Cohen**
  antes da conciliação. Incluir somente os pares em que ambos os rótulos são `sim` ou `não` e
  publicar quantos casos foram excluídos. Se o κ for indefinido, informar a concordância observada
  quando houver pares julgáveis.
- Após registrar κ, conciliar divergências com justificativa escrita e manter os rótulos originais.
  A métrica principal é a proporção ponderada de candidatas com rótulo final `não` em fundamentação
  factual **entre as candidatas julgáveis** (`sim` ou `não`). No estrato `h`, cada candidata tem
  peso `w_h = N_h / n_h`, em que `N_h` é o total no estrato da rodada congelada e `n_h` o total
  sorteado antes de anotar. O numerador soma os pesos dos casos com `não` e o denominador soma os
  pesos de `sim` e `não`. Se o denominador for zero, a taxa é indefinida.
- Publicar, por dimensão, as contagens de cada rótulo por estrato, `N_h` e `n_h`, o numerador e o
  denominador ponderados e a cobertura julgável (peso dos casos julgáveis dividido pelo peso de toda
  a amostra). Relatar `indeterminado` e `não aplicável` separadamente. Cobertura baixa limita a
  conclusão sobre toda a rodada. As duas dimensões secundárias seguem o mesmo cálculo.
- Calcular o intervalo de confiança de 95% pelos percentis 2,5 e 97,5 de um bootstrap estratificado
  (10.000 reamostragens, semente 42). Em cada reamostragem, sortear `n_h` casos com reposição de
  toda a amostra de cada estrato e manter os pesos originais. Descartar reamostragens com
  denominador zero e informar quantas foram descartadas. Se a taxa na amostra for indefinida ou não
  houver reamostragens válidas, informar que o intervalo é indefinido.
- Após conciliar e congelar os rótulos das candidatas, preparar um segundo pacote com as respostas
  **publicadas** dos mesmos casos, com novos IDs cegos e nova ordem. Ocultar a ligação com os
  rótulos das candidatas, o veredito do Auditor e a identidade do modelo. Aplicar os mesmos
  critérios às respostas publicadas, incluindo abstenções e respostas de fallback, e apresentar a
  estimativa como resultado secundário das publicadas. Registrar a cobertura desta etapa e quantas
  candidatas o Auditor rejeitou. Comparar os resultados de cada etapa com as métricas
  determinísticas só depois de fechar as anotações.
- Versionar em `docs/avaliacao/` a descrição da amostra, hashes, planilhas sem dados pessoais, script/comando de cálculo, resultados e exemplos anonimizados. Registrar limitações: amostra pequena, corpus/modelo específicos, possível desacordo humano e dependência de fontes fornecidas. Manter o juiz LLM desligado.

**Campos mínimos das planilhas:** `id_cego`, `fundamentacao`, `relevancia_citacao`, `correcao_explicacao`, `trecho`, `fontes_consultadas`, `justificativa`, `anotador`.
