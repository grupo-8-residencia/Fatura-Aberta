# ADR-004 — Leitura de foto: OCR ou modelo de visão, sempre com confirmação

| | |
|---|---|
| **Status** | Proposta de encaminhamento em consulta até a noite de 10/12/2026. A contingência com OCR e confirmação já está em operação no serviço público. |
| **Data** | 2026-12-07 (proposta inicial) · 2026-12-09 (registro do resultado do gate) |
| **Consulta à equipe** | Maria Eduarda (F4, responsável pela #40 e pela #41) publicou a [proposta de encaminhamento](https://github.com/grupo-8-residencia/Fatura-Aberta/issues/41#issuecomment-7549497858) em 09/12/2026. A deliberação coletiva aguarda as manifestações da equipe. |
| **Resultado do gate** | No-Go para homologação por amostra real insuficiente. O ensaio teve até 9 fotos candidatas para um mínimo de 40 fotos reais avaliáveis. |
| **Gate relacionado** | S5, com meta de ≥ 90% de acerto por campo-chave em 40 fotos avaliáveis e contingência de OCR com formulário |

## Contexto

O plano da S5 previa decidir, **antes da implementação**, entre ler a foto com um modelo de visão
(VLM) local ou com OCR mais um formulário de confirmação. O histórico consultado para a #40 não
localizou um registro dessa decisão anterior à implementação. Esta ADR registra o resultado do
gate, a contingência em operação e o encaminhamento em consulta.

O que aconteceu, em ordem:

| Data | Fato | Fonte |
|---|---|---|
| 09/11/2026 | Base da leitura de foto com extrator plugável e confirmação do usuário | PR #97 |
| 27/11/2026 | Leitura com VLM local (`qwen2.5vl:3b` e `7b`) e medição em 40 fotos **sintéticas**: os seis campos-chave em 40 de 40 nos dois modelos | PRs #212 e #214; [acurácia da foto](../../avaliacao/acuracia-fotos.md) |
| 02/12/2026 | Publicação da leitura de foto com **Tesseract** no serviço público (Render gratuito, sem GPU), com VLM disponível no perfil local | PRs #238 e #250. [Adendo de publicação](../../avaliacao/relatorio-s5.md#adendo-de-publicacao-02122026) |
| 02/12/2026 | Ensaio **exploratório** com fotos reais processadas localmente. O Tesseract não fez leitura completa em nenhuma das 9 fotos candidatas. No recorte com transcrição visual, o `qwen2.5vl:3b` acertou o mês em 5 de 7 e o total em 4 de 7, com mediana de 42,25 s nas 9 tentativas | PRs #250 e #252. [Relatório da S5](../../avaliacao/relatorio-s5.md#homologacao-com-faturas-reais-em-02122026) |

As amostras coletadas para pesquisa ficam em uma subpasta de acesso restrito do Google Drive. O
ensaio de 02/12 processou as amostras em ambiente local sem rede e publicou somente resultados
agregados. Faturas reais ficam fora do Git. [Política de dados](../../conformidade/politica-de-dados.md#onde-ficam-as-faturas-reais) ·
[Relatório do ensaio](../../avaliacao/relatorio-s5.md#homologacao-com-faturas-reais-em-02122026)

Quando alguém autoriza e envia uma foto pela interface pública, a API do projeto recebe o arquivo
para leitura. O Tesseract roda no próprio contêiner do serviço.
[Publicação no Render com OCR](../../operacao/deploy-observabilidade-carga.md#publicacao-no-render-free-com-ocr)

## Resultado do gate e encaminhamento

1. **No-Go para a homologação** da medição na S5 por amostra insuficiente. O ensaio com até 9
   fotos candidatas é **exploratório**. O resultado em 40 fotos sintéticas documenta o desempenho
   nesse lote.
   Mesmo se as 9 candidatas forem elegíveis, faltam pelo menos 31 fotos para a homologação. A F1
   ainda precisa confirmar o número de faturas distintas e o vínculo com os consentimentos.
   [Critérios do gate](../../avaliacao/acuracia-fotos.md#decisao-do-gate)
2. Manter a leitura de foto com **OCR e confirmação obrigatória** dos campos no serviço público,
   que já usa o Tesseract. Preservar o `qwen2.5vl:3b` como opção local. Ele acertou mais vezes
   o mês e o total no recorte exploratório com transcrição visual.
3. Manter a revisão dos campos lidos na interface antes de calcular. Quando a leitura é parcial,
   a tela pede que a pessoa revise os valores encontrados e complete os campos pendentes.

## Alternativas consideradas

- **Go com o VLM em todos os ambientes:** melhor leitura no ensaio exploratório, mas 42 s por foto em
  GPU local e sem GPU no plano gratuito; além disso, o Go só foi atingido em fotos sintéticas.
- **Retirar a opção de enviar foto** evita erros de extração por foto e retira uma forma de enviar
  a conta impressa. Na amostra de conveniência da F1, 17 dos 21 respondentes (81%) relataram usar
  a conta impressa. [Síntese da pesquisa](../../produto/sintese-pesquisa-usuarios.md#resultados-principais)
- **Adiar a decisão até ter 40 fotos reais** mantém a #41 aberta e deixa o resultado parcial sem
  encaminhamento para a próxima rodada.

## Consequências

- **Benefício** — a pessoa pode enviar a foto e corrigir os dados lidos antes de calcular.
- **Risco** — o Tesseract não fez leitura completa em nenhuma foto candidata do ensaio real. O
  preenchimento manual continua sendo necessário quando faltam campos, o que reforça a #259.
- **Trabalho futuro** — replanejar a homologação de 40 fotos reais com a F1, usando amostras
  autorizadas e processamento local para a avaliação.

As issues [#40](https://github.com/grupo-8-residencia/Fatura-Aberta/issues/40) e
[#41](https://github.com/grupo-8-residencia/Fatura-Aberta/issues/41) foram fechadas em 09/12/2026.
A consulta segue aberta até a noite de 10/12/2026. Se houver objeção ao encaminhamento, reabrir a
#41 e atualizar esta ADR após a deliberação. [Registro na S5](../../sprints/s5.md#decisoes-e-pendencias-da-s5)
