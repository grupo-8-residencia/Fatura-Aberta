# Acurácia por campo da leitura de foto (S5, #41)

**A homologação com fotos reais está aberta.** A equipe precisa de pelo menos **40 fotos
avaliáveis reservadas para validação**, com **90% de acerto em cada um dos seis campos-chave**.
O serviço usa Tesseract e apresenta a leitura para conferência antes da análise.

Em 27/11/2026, a avaliação de dois modelos de visão usou 40 fotos sintéticas. A coleta
inicial da S2 registrou sete fotos reais. O lote privado de 16 arquivos, triado depois
para o ensaio com até nove fotos candidatas, foi reservado para desenvolvimento e
contribui com **zero fotos** para a homologação independente.
Na S7, uma das nove fotos seguiu à análise, oito devolveram campos parciais e três
forneceram a linha completa do ICMS. A aferição independente precisa de um novo lote
e de um gabarito privado para cada foto.
[Resultados da rodada S7](relatorio-s5.md#rodada-s7-nas-mesmas-nove-fotos)

## O que é medido

Na rodada S5, a imagem passou pelo `ExtratorOllama` (modelo de visão local, `fa_extracao.vlm`) e
por `extrair_candidata` (descarta e anonimiza dados pessoais). A medição compara a candidata com um
gabarito conferido à mão, **antes** da confirmação do usuário. Ou seja, mede quanto o usuário vai
precisar corrigir, não o resultado depois da correção.

| Campo | Campo-chave? | Como conta acerto |
|---|---|---|
| `distribuidora` | sim | Nome da distribuidora conforme o gabarito, com a normalização do avaliador |
| `mes_referencia` | sim | Mês e ano iguais |
| `consumo_kwh` | sim | Número igual |
| `total` | sim | Número igual |
| `aliquota_icms` | sim | Número igual (12,00 = 12) |
| `bandeira` | sim | Texto igual, sem diferença de caixa |
| `leitura_anterior`, `leitura_atual`, `grupo_tarifario` | não | Igualdade, como acima |
| `itens` | não | Descrição e valor corretos na rodada original. A versão do avaliador define os campos adicionais comparados. A soma é comparada ao total previsto pelo extrator (± R$ 0,01). |

**Campos-chave (F4 + F5):** os seis campos escalares obrigatórios (`distribuidora`, `mes_referencia`,
`consumo_kwh`, `total`, `bandeira`, `aliquota_icms`) definidos em [métricas](metricas.md) (§ 7) e
em `CAMPOS_CHAVE` de `scripts/acuracia_por_campo.py`, com meta de **≥ 90% em cada campo** para o
gate da S5. Use `--campos-chave` apenas para análises exploratórias com outra seleção de campos.
A F4 mantém metas internas mais estritas para referência futura. [Métricas da F4](../frentes/f4.md#metricas)

**Regra para a bandeira no gabarito:** usar a cor **cobrada** no item `Acrés. Band.`, não a frase
"bandeira em vigor" de `INFORMAÇÕES IMPORTANTES`, que em várias fotos diverge (ver o mapa do layout
em [F4](../frentes/f4.md)). O prompt do modelo pede a mesma coisa.

## Amostra de homologação

1. **Selecione o lote com a F1.** Reúna pelo menos 40 fotos da primeira página de faturas
   residenciais B1 da Neoenergia Brasília, no leiaute vigente desde maio de 2026.
   Reserve faturas que ficaram fora dos ajustes do OCR. Prefira uma foto por fatura e varie
   iluminação, enquadramento e aparelho. Se a mesma fatura da amostra for fotografada mais de
   uma vez, registre quantas faturas distintas há e apresente também os resultados por fatura.
   Recortes, reenvios e conversões do mesmo arquivo contam uma única vez.
2. **Registre a origem em ambiente privado.** A F1 vincula cada foto à respectiva autorização
   de uso e atribui um identificador neutro, único mesmo quando muda a extensão do arquivo.
   Separe PDFs, capturas de tela e contas de outros grupos ou distribuidoras. Mantenha uma
   cópia original para conferência e a relação privada entre foto, fatura e autorização.
3. **Confira o gabarito antes de consultar as previsões.** Transcreva distribuidora, mês
   de referência, consumo em kWh, total a pagar, bandeira efetivamente cobrada e alíquota do
   ICMS em porcentagem. Anote também os itens que serão avaliados separadamente. Marque
   `null` se o valor estiver ausente ou ilegível e registre o motivo no controle privado.
   Se quiser aferir a linha tributária inteira, transcreva também a base de cálculo e
   o valor do ICMS. Apresente a cobertura dessas duas colunas à parte. A alíquota
   é o campo de ICMS que integra o critério de 90%.
4. **Congele a revisão do OCR e o gabarito.** Registre o commit do programa e a versão do
   Tesseract. Execute os comandos abaixo e compare a saída antes de qualquer correção pelo
   formulário. Uma foto usada para ajustar o leitor passa a integrar o lote de desenvolvimento.

Para cada campo, divida o número de acertos pelo número de fotos em que o gabarito traz
um valor verificável. Quando esse valor existe, a previsão ausente ou incorreta conta como
erro. Um campo ausente em todo o gabarito fica sem evidência e impede a aprovação.
**36 acertos em 40** atendem aos 90% para um campo avaliável nas 40 fotos. Se a bandeira
estiver legível em somente 30, por exemplo, o critério desse campo será **27/30**.
Registre os seis denominadores e a quantidade de fotos com pelo menos um campo avaliável.

## Como rodar (local, fora do Git)

1. Baixe apenas as contas com termo vinculado pela F1 da Neoenergia Brasília B1 residencial,
   no layout vigente a partir de maio de 2026. Coloque as fotos da primeira página em
   `faturas-reais/fotos/` com nomes neutros, como `F001-01.jpg`. Coloque PDFs originais em
   `faturas-reais/pdfs/`. PDFs e capturas de tela ficam fora do gate de foto; uma conversão
   HEIC → JPEG conta uma vez. Guarde o vínculo amostra/fatura/consentimento no controle privado.
2. Instale o Tesseract com idioma `por` ou use a imagem Docker do Render. Para reproduzir a
   rodada histórica de Ollama, use o modelo local `qwen2.5vl:3b`.
3. Gere o gabarito em branco e a extração com o leitor de produção:

    ```bash
    uv run python scripts/extrair_fotos.py --leitor tesseract --gabarito-modelo
    ```

    No Docker, crie a pasta de resultados antes de rodar e monte somente a pasta privada de
    entrada como leitura. A rede pode ficar desligada durante a leitura:

    ```bash
    docker build -f infra/Dockerfile.render -t fatura-aberta:homologacao .
    mkdir -p faturas-reais/avaliacao
    docker run --rm --network none --user "$(id -u):$(id -g)" \
      -v "$PWD/scripts/extrair_fotos.py:/avaliar.py:ro" \
      -v "$PWD/faturas-reais/fotos:/fotos:ro" \
      -v "$PWD/faturas-reais/avaliacao:/avaliacao" \
      fatura-aberta:homologacao python /avaliar.py --leitor tesseract \
      /fotos --saida /avaliacao --gabarito-modelo
    ```

4. Copie `faturas-reais/avaliacao/gabarito-modelo.json` para `gabarito.json` e preencha **olhando
   as fotos**, sem abrir o `previsto.json`, para não se ancorar na leitura do modelo. Valores como
   estão impressos (`81,95`, `10/2026`); `null` quando o campo não aparece na foto.
5. Meça:

    ```bash
    uv run python scripts/acuracia_por_campo.py \
      faturas-reais/avaliacao/previsto.json faturas-reais/avaliacao/gabarito.json \
      --homologacao --saida faturas-reais/avaliacao/relatorio.md
    ```

    `--homologacao` exige pelo menos 40 fotos com gabarito avaliável e 90% de acerto em cada
    campo-chave do protocolo. Fotos sem nenhum campo-chave preenchido ficam fora da contagem.
    Para uma amostra exploratória, execute o mesmo comando sem a opção e informe o tamanho da
    amostra. A equipe F1 confere a origem, a representatividade e a autorização de uso.

6. Copie para a seção Resultado só a tabela do `relatorio.md` (contagens e percentuais) e o
   `metadados.json` (modelo, digest, latência). Nenhum valor de fatura vai para o Git.

Para comparar modelos locais, repita os passos 3 e 5 com `--leitor ollama` e outro `FA_VLM_MODELO`,
gravando em outra pasta
(`--saida`). Candidatos a conferir na biblioteca do Ollama: `qwen2.5vl:3b` (padrão),
`qwen2.5vl:7b`, `gemma3:4b` e `llama3.2-vision:11b`. A rodada deve ser na máquina de medição do
time ([ADR-002](../arquitetura/decisoes/adr-002-llm-local.md)), porque um modelo de visão de 7B não
roda em tempo útil em notebook sem GPU.

## Privacidade

- As fotos, o `previsto.json`, o gabarito e o relatório bruto ficam em `faturas-reais/`, ignorada
  pelo Git; o hook `bloquear-binarios` também recusa imagens fora das pastas liberadas.
- Na rodada com Ollama, a imagem foi enviada ao processo local. O extrator não grava a imagem
  em disco nem mantém um cache de respostas.
- O esquema pedido ao modelo não tem campos para nome, endereço, CPF ou instalação, e a candidata
  descarta e anonimiza qualquer coisa fora da lista.
- O `metadados.json` tem só contagens, mensagens de erro escritas pelo projeto e latências.
- O OCR do perfil gratuito roda no Tesseract. O OpenRouter recebe trechos públicos de normas
  em perguntas avulsas. Use arquivos sintéticos no endpoint público durante testes operacionais.

## Resultado

Fotos: 40 faturas sintéticas distintas (`GS-F001` a `GS-F040` do golden set, nas ordens do arquivo),
renderizadas e degradadas por `scripts/gerar_fotos_sinteticas.py` (rotação, brilho, desfoque, ruído
e compressão JPEG, com semente fixa). O gabarito é o dado desenhado em cada foto. Relatórios:
`avaliacao/resultados/s5-fotos/`.

Campos-chave (escalares de `metricas.md`), iguais nos dois modelos:

| Campo | Avaliados | Acertos qwen2.5vl:3b | Acertos qwen2.5vl:7b | Campo-chave |
|---|---|---|---|---|
| `distribuidora` | 40 | 40 (100%) | 40 (100%) | sim |
| `mes_referencia` | 40 | 40 (100%) | 40 (100%) | sim |
| `consumo_kwh` | 40 | 40 (100%) | 40 (100%) | sim |
| `total` | 40 | 40 (100%) | 40 (100%) | sim |
| `bandeira` | 40 | 40 (100%) | 40 (100%) | sim |
| `aliquota_icms` | 40 | 40 (100%) | 40 (100%) | sim |

Itens (não entram no gate):

| Métrica | qwen2.5vl:3b | qwen2.5vl:7b |
|---|---|---|
| Linhas corretas (comparador da rodada original) | 79 de 124 (64%) | 72 de 124 (58%) |
| Soma das linhas igual ao total lido | 34 de 40 (85%) | 8 de 40 (20%) |

O avaliador da rodada original comparou os pares `(descricao, valor)`. A precisão, a cobertura
e o F1 dos itens completos não foram calculados nessa rodada. Para reproduzir a tabela,
consulte a versão do script usada na medição. [Métricas de itens](metricas.md)

Modelo e digest: `qwen2.5vl:3b` (`fb90415cde1e`) e `qwen2.5vl:7b` (`5ced39dfa4ba`). Rodadas de
27/11/2026, sem falhas de extração (40 de 40 em cada). Latência por foto, na GPU de 6 GB:

| Modelo | p50 | p95 | máx. |
|---|---|---|---|
| `qwen2.5vl:3b` | 14,8 s | 16,0 s | 144,5 s (primeira foto, com carga do modelo) |
| `qwen2.5vl:7b` | 50,8 s | 56,3 s | 61,2 s |

Antes da rodada final, uma rodada anterior foi interrompida para corrigir o ruído das fotos, que não
era reproduzível. Só a rodada final, sobre as fotos atuais, vale.

Limitações desta medição: as fotos são sintéticas, com um layout escrito pelo próprio projeto. Elas
tendem a ser mais limpas que fotos reais, então 100% aqui não prova acerto em foto de celular. A
verificação de sanidade do avaliador (trocar valores de propósito) fez a taxa cair como esperado.

## Decisão do gate

| Decisão | Critério | O que acontece |
|---|---|---|
| **Go** | Todos os campos-chave ≥ 90% em pelo menos 40 fotos reais avaliáveis | A leitura com VLM segue com confirmação obrigatória. |
| **Pivot** | Algum campo-chave < 90% numa rodada com amostra suficiente | Adotar OCR com formulário de confirmação. O Tesseract já atende a leitura no serviço público. |
| **No-Go da medição** | Menos de 40 fotos reais avaliáveis até o fim da S5 | Registrar a amostra parcial como exploratória e replanejar a homologação com a F1. |

**Resultado medido:** os seis campos-chave passaram nos dois modelos, então o critério Go foi
atingido nas fotos sintéticas. Recomendação técnica: `qwen2.5vl:3b` tem os mesmos acertos nos
campos-chave, leitura de itens melhor e é cerca de 3,4 vezes mais rápido nesta GPU. Hoje o código
usa `qwen2.5vl:3b` como padrão (`packages/extracao/src/fa_extracao/vlm.py`), escolhido pela medição.

**No-Go para a homologação por amostra insuficiente, registrado em 09/12/2026.** O ensaio com
fotos reais de 02/12/2026 teve no máximo 9 fotos candidatas, abaixo das 40 exigidas. A medição
real é exploratória. O serviço público opera com OCR e confirmação, com VLM disponível no perfil
local. O reteste da S7 utilizou o lote de desenvolvimento. A homologação continua pendente
das 40 fotos independentes com gabarito e autorização de uso.
[ADR-004](../arquitetura/decisoes/adr-004-leitura-de-foto.md)

**Conferência de 09/12/2026.** Duas fotos sintéticas (`foto-01` e `foto-02`) foram enviadas ao
`POST /extrair-foto` da `dev` (5cd789a), com `qwen2.5vl:3b` local. Nas duas, cinco dos seis
campos-chave bateram com o gabarito e `aliquota_icms` veio vazio, então a pessoa precisa
completar esse campo na confirmação. A tabela acima vale para o prompt de 27/11. Na
`foto-01`, com o mesmo modelo e esquema de resposta, o prompt de 27/11 leu "20,00" e o prompt
reescrito no #238 devolveu vazio. As duas versões já faziam referência à tabela TRIBUTO. A
comparação testou as mudanças do prompt em conjunto e o efeito de cada mudança ainda precisa
ser medido. A investigação do prompt e a nova rodada nas 40 fotos ficam em um PR separado.

### Medição do PR #304 em 09/12/2026

O commit `0c1ef4e` foi medido nas mesmas 40 fotos sintéticas com `qwen2.5vl:3b`
(`fb90415cde1e`), usando `scripts/extrair_fotos.py` e `scripts/acuracia_por_campo.py`.
O SHA-256 do esquema e prompt foi
`c1ee5a1537dde405f4e855cbff46fa033f3edf04ca50ac87638bdbe2395f7ab7`.
As 40 fotos foram extraídas sem falhas; a latência por foto foi p50 de 35,98 s e p95 de
41,78 s nesta máquina.

| Campo-chave | Acertos | Taxa |
|---|---:|---:|
| Distribuidora | 40/40 | 100% |
| Mês de referência | 40/40 | 100% |
| Consumo em kWh | 33/40 | 82% |
| Total | 38/40 | 95% |
| Bandeira | 39/40 | 98% |
| Alíquota de ICMS | 22/40 | 55% |

O critério de 90% por campo-chave **não foi atingido**: consumo e alíquota ficaram abaixo.
As fotos deste conjunto não contêm tabela de histórico; nas 40 saídas, o modelo devolveu
`historico_consumo` vazio e `historico_consumo_parcial` falso, sem inventar meses.

A rodada de 27/11 usava outro prompt, anterior ao #238, e não permite atribuir a diferença
ao #304. Uma tentativa de medir o commit base `f4f150e` nas mesmas condições foi
interrompida após 48 minutos sem resultado agregado. Portanto, o efeito isolado do #304
nos campos-chave ainda não está estabelecido. Esta medição é sintética e não substitui
a homologação com 40 fotos reais.
