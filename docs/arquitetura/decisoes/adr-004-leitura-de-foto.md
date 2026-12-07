# ADR-004 — Leitura de foto: OCR ou modelo de visão, sempre com confirmação

| | |
|---|---|
| **Status** | proposta: aguarda a decisão do time ([#40](https://github.com/grupo-8-residencia/Fatura-Aberta/issues/40) e [#41](https://github.com/grupo-8-residencia/Fatura-Aberta/issues/41)) |
| **Data** | 2026-12-07 (proposta) |
| **Decisores** | Maria Eduarda (F4), com o time na reunião de [data]: [participantes] |
| **Gate relacionado** | S5: ≥ 90% de acerto em cada campo-chave em 40 fotos; senão, OCR mais formulário de confirmação |

## Contexto

O plano da S5 previa decidir, **antes da implementação**, entre ler a foto com um modelo de visão
(VLM) local ou com OCR mais um formulário de confirmação. Essa decisão não foi registrada na época.
Esta ADR registra a exceção com a data real, como pede o critério pendente da #40.

O que aconteceu, em ordem:

| Data | Fato | Fonte |
|---|---|---|
| 09/11/2026 | Base da leitura de foto com extrator plugável e confirmação do usuário | PR #97 |
| 27/11/2026 | Leitura com VLM local (`qwen2.5vl:3b` e `7b`) e medição em 40 fotos **sintéticas**: os seis campos-chave em 40 de 40 nos dois modelos | PRs #212 e #214; [acurácia da foto](../../avaliacao/acuracia-fotos.md) |
| 02/12/2026 | O serviço público (Render, plano gratuito, sem GPU) passa a ler a foto com **Tesseract**; o VLM fica como perfil local | PR #250 |
| 02/12/2026 | Ensaio **exploratório** com o lote privado de fotos reais, processado só localmente: Tesseract sem leitura completa em nenhuma das 9 fotos candidatas; `qwen2.5vl:3b` acertou o mês em 5 de 7 e o total em 4 de 7, com mediana de 42 s por foto | PRs #250 e #252; [relatório da S5](../../avaliacao/relatorio-s5.md#homologacao-com-faturas-reais-em-02122026) |

Restrições: fatura real nunca sai da máquina local nem entra no Git; o plano gratuito não tem GPU; e o
lote real tem no máximo 9 fotos candidatas, longe das 40 que o gate exige.

## Decisão (proposta)

1. **Gate da S5:** registrar a medição com fotos reais como **exploratória**, pelo critério de No-Go da
   [acurácia da foto](../../avaliacao/acuracia-fotos.md#decisao-do-gate) (menos de 40 fotos até o fim
   da S5). O resultado em 40 fotos sintéticas fica registrado, mas não vale como validação.
2. **Produto:** seguir o caminho de contingência do gate, **OCR mais formulário de confirmação
   obrigatória**. No serviço público, o OCR é o Tesseract. No perfil local, o `qwen2.5vl:3b` continua
   disponível, porque leu melhor as fotos reais do ensaio.
3. **Na tela:** a foto continua identificada como leitura em validação, e nenhum cálculo começa antes
   de a pessoa confirmar os campos. Isso já é o comportamento atual.

## Alternativas consideradas

- **Go com o VLM em todos os ambientes:** melhor leitura no ensaio exploratório, mas 42 s por foto em
  GPU local e sem GPU no plano gratuito; além disso, o Go só foi atingido em fotos sintéticas.
- **No-Go total (retirar a foto do produto):** elimina o risco de leitura errada, mas perde a entrada
  mais usada pelas pessoas (81% recebem a conta impressa, segundo a pesquisa da F1), quando a
  confirmação obrigatória já impede que uma leitura errada vire cálculo.
- **Adiar a decisão até ter 40 fotos reais:** não cabe no prazo da S7 e deixaria a #41 sem fechamento.

## Consequências

- **Positivas:** a #40 e a #41 fecham com o critério alternativo previsto desde o início; o produto
  continua aceitando foto sem prometer acurácia que não foi medida.
- **Negativas ou riscos:** a leitura de foto real com Tesseract é fraca; a pessoa vai preencher a
  maior parte dos campos à mão. O formulário passa a ser a peça principal, o que reforça a #259.
- **O que muda no código, nos dados ou nos prazos:** nada no código. A medição com 40 fotos reais
  vira trabalho futuro, com coleta autorizada pela F1 e processamento só local.
