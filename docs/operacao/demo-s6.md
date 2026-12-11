# Demonstração da S6: aplicação funcional de ponta a ponta

Jornada completa de uma pessoa usuária na **aplicação local** (perfil nativo, macOS com Apple Silicon),
gravada em 07/12/2026 com PDF e foto sintéticos. A foto foi lida pelo `qwen2.5vl:3b` no Ollama local. O vídeo e as capturas mostram a resposta extrativa do Pesquisador, com a conferência do motor e citações da norma vigente. A arquitetura e as tecnologias estão na
[visão geral da arquitetura](../arquitetura/index.md).

A gravação usa a interface refeita para acessibilidade no [#259](https://github.com/grupo-8-residencia/Fatura-Aberta/issues/259).
A gravação anterior, de 04/12/2026 no serviço público ([fatura-aberta.onrender.com](https://fatura-aberta.onrender.com/)) com OCR por Tesseract, fica no
[histórico do repositório](https://github.com/grupo-8-residencia/Fatura-Aberta/tree/065f30446717e0af1e4393f310866ec83b838fb3/docs/assets/demo-s6/evidencias).

<video controls width="100%" poster="../../assets/demo-s6/evidencias/01-inicio.png" src="../../assets/demo-s6/evidencias/jornada-s6.webm"></video>

[Baixar o vídeo (WebM, com legendas na tela)](../assets/demo-s6/evidencias/jornada-s6.webm)

## A jornada, passo a passo

| Passo | O que a pessoa faz | Componentes envolvidos | Tempo medido |
|---|---|---|---|
| 1 | Abre a aplicação no navegador | Interface (Next.js) e API locais | `/api/ready` em 80 ms, com tabela, corpus e foto disponíveis (PDF digitalizado desligado neste perfil) |
| 2 | Envia o [PDF sintético](../assets/demo-s5/fatura-sintetica-demo.pdf) e autoriza o processamento | `POST /api/extrair`, extração com pypdf | 0,3 s |
| 3 | Confere os campos lidos (mês 06/2026, 120 kWh, total R$ 130,40) e pode corrigi-los | Confirmação na interface | |
| 4 | Pergunta: "O consumo informado confere com as leituras do medidor?" | | |
| 5 | Recebe os cartões de decisão | `POST /api/analisar`: motor de regras (nível A), tabela ANEEL (nível B) e agentes | 0,3 s; agentes `concluido` |
| 6 | Lê a resposta à pergunta, com a norma citada | `POST /api/perguntar`: agentes, RAG e banco vetorial | |
| 7 | Filtra por "Nível B" e vê a fonte oficial e a data da tabela | Cartões com 5 categorias | |
| 8 | Abre o registro da conferência: regra, cálculo, data da consulta e limitações | Registro auditável do contrato `Achado` v1.1 | |
| 9 | Baixa o relatório para pedir esclarecimento à distribuidora | Exportação na interface | |
| 10–11 | Envia uma **foto** sintética e recebe os campos lidos para confirmação | `POST /api/extrair-foto`, VLM `qwen2.5vl:3b` no Ollama local | 95,2 s nesta gravação, com o modelo carregado do zero; 29,9 s numa execução com o modelo já em memória |

### O que a análise encontrou

- **Nível A:** 5 achados compatíveis (consumo medido, total da fatura, as duas linhas de consumo e ICMS).
- **Nível B:** a tarifa TUSD+TE sem tributos impressa (R$ 0,82000/kWh) **difere** da tabela oficial
  consultada (R$ 0,82672/kWh, REH nº 3.542/2025, tabela de 29/10/2026), e a bandeira fica como
  **dados insuficientes** porque o rateio por ciclo ainda não está implementado.
- **Pergunta:** a resposta combina a conferência do motor (o consumo confere com as leituras) com três
  dispositivos vigentes da REN ANEEL nº 1.000/2021 (art. 285, art. 260 § 2º e art. 324), citados de forma
  literal. Nesta gravação a resposta veio do caminho extrativo (`origem: pesquisador_extrativo`): perguntas
  com fatura não usam o OpenRouter, que só redige resumos de perguntas avulsas (ver
  [Deploy, observabilidade e carga](deploy-observabilidade-carga.md#ativar-openrouter-gratuito-no-render)).
- **Foto:** os campos-chave lidos (distribuidora, grupo, mês 03/2026, leituras 65.200 e 65.284, consumo de
  84 kWh, bandeira Vermelha 1 e total de R$ 83,40) batem com o
  [gabarito da foto sintética](https://github.com/grupo-8-residencia/Fatura-Aberta/blob/dev/dados/benchmark/sinteticas/fotos/gabarito.json). A alíquota de ICMS (20%)
  não foi lida, a constante do medidor veio como 84 e a tarifa do adicional de bandeira ficou no item de
  consumo. Esses campos aparecem para revisão na confirmação, antes de qualquer cálculo.

## Evidência da integração

O JSON contém quatro respostas HTTP 200 com identificadores próprios, correspondentes à extração do PDF, à análise, à pergunta e à leitura da foto. O console e a página registraram zero erros.

### Rodada local com OCR e Ollama em 07/12/2026

O PDF de junho de 2026 retornou 120 kWh e R$ 130,40. A análise produziu cinco achados de nível A e dois de nível B. Ao perguntar como ajustar o consumo para um intervalo superior a 33 dias, a interface mostrou a resposta auditada com a citação do art. 285 da REN ANEEL nº 1.000/2021. O log da mesma requisição registra a busca no índice e a geração pelo `qwen2.5:3b`, com `do_cache=false`. A foto de março voltou para confirmação com 84 kWh e R$ 83,40.

[Vídeo da jornada (MP4)](../assets/demo-s6/integracao-local/jornada.mp4) · [Relatório exportado pela interface](../assets/demo-s6/integracao-local/relatorio-baixado.txt) · [Respostas das quatro rotas](../assets/demo-s6/integracao-local/respostas-api.json) · [Eventos correlacionados da API](../assets/demo-s6/integracao-local/eventos-api.jsonl).

### Rodada pública de 04/12/2026

O JSON histórico contém três respostas HTTP 200 com identificadores próprios, correspondentes à extração do PDF, à análise e à pergunta. A captura 08 e a mensagem de confirmação no log registram a leitura da foto. O gravador de 04/12 omitia a resposta da rota `/api/extrair-foto`. O console registrou zero erros.

| Evidência | Arquivo |
|---|---|
| Capturas de cada passo | `docs/assets/demo-s6/evidencias/01-inicio.png` a `08-foto-campos-lidos.png` |
| Vídeo da jornada | `docs/assets/demo-s6/evidencias/jornada-s6.webm` |
| Respostas reais de `/extrair`, `/analisar`, `/perguntar` e `/extrair-foto` | `docs/assets/demo-s6/evidencias/respostas-api.json` |
| Relatório baixado na interface | `docs/assets/demo-s6/evidencias/relatorio-baixado.txt` |
| Tempos, request-ids e `/api/metricas` | `docs/assets/demo-s6/evidencias/log-demo.txt` |
| Script da gravação | `scripts/demo/capturar_demo_s6.mjs` |

Além desta gravação, o CI roda a cada PR os [cinco cenários de ponta a ponta](https://github.com/grupo-8-residencia/Fatura-Aberta/pull/254)
(consumo, total, ICMS, parcela de 80 kWh e nível B) e o fluxo no navegador em Chromium e WebKit.

=== "Resultado completo"
    ![Cartões de decisão com níveis A e B](../assets/demo-s6/evidencias/04-resultado-completo.png)

=== "Resposta à pergunta"
    ![Resposta à pergunta com a norma citada](../assets/demo-s6/evidencias/05-resposta-pergunta.png)

=== "Nível B"
    ![Filtro por nível B com fonte oficial](../assets/demo-s6/evidencias/06-filtro-nivel-b.png)

=== "Registro auditável"
    ![Registro da conferência aberto](../assets/demo-s6/evidencias/07-registro-auditavel.png)

=== "Foto"
    ![Campos lidos da foto sintética](../assets/demo-s6/evidencias/08-foto-campos-lidos.png)

## Como reproduzir a gravação

Na raiz do repositório, instale as dependências do lockfile e o Chromium usado pelo Playwright. Escolha uma pasta de saída para a nova gravação.

```bash
npm ci --prefix apps/web
node apps/web/node_modules/playwright/cli.js install chromium
node scripts/demo/capturar_demo_s6.mjs ./gravacao-s6 .
```

O destino padrão é o serviço público. Para reproduzir localmente com OCR em português e resposta extrativa, execute `docker compose up --build --wait` e defina `FA_WEB_URL=http://127.0.0.1:3000` antes de gravar. A primeira requisição ao Render pode demorar enquanto a instância acorda.

O gravador aguarda as quatro chamadas da interface, exige HTTP 200 e salva o identificador de cada resposta em `respostas-api.json`. Para a fatura de exemplo, ele exige achados dos níveis A e B, uma resposta com citação e a participação dos agentes no rastro. O vídeo identifica a origem da resposta recebida.

### Gravar a jornada com geração local

Suba o [perfil Ollama](ollama-local.md), instale o Chromium como acima e, na raiz do repositório, execute:

```bash
FA_WEB_URL=http://127.0.0.1:3000 FA_E2E_OLLAMA=1 \
  node scripts/demo/capturar_demo_s6.mjs .local/demo-ollama .
```

O gravador faz a pergunta sobre um intervalo entre leituras superior a 33 dias. Ele verifica em `/perguntar` que a resposta do Analista foi aprovada pelo Auditor e que a citação inclui o art. 285. A pasta escolhida recebe o vídeo, as capturas, o relatório, o log e o JSON das quatro rotas. Use o `request_id` de `/api/perguntar` para localizar no log da API os eventos `rag`, `llm` e `agente`. No evento `llm`, confira o modelo, `status=ok` e `do_cache=false` para demonstrar a chamada local.

## Jornada local com Ollama (gate da S6, 07/12/2026)

A gravação pública de 04/12 mostra a resposta extrativa. Para o gate da S6, a jornada foi repetida
em 07/12/2026 na instalação local, com o Ollama no próprio computador, seguindo
[Ollama local](ollama-local.md). O commit é o da release da S6 (`4808ba1`, tag `sprint-6`), e o
documento é o mesmo PDF sintético.

<video controls width="100%" poster="../../assets/demo-s6/ollama-local/01-campos-lidos.png" src="../../assets/demo-s6/ollama-local/jornada-ollama.webm"></video>

[Baixar o vídeo (WebM, 34 s, com legendas na tela)](../assets/demo-s6/ollama-local/jornada-ollama.webm)

| | |
|---|---|
| Máquina | macOS 26.6, Apple Silicon (arm64), 24 GB, perfil nativo (sem Docker) |
| Modelo | Ollama 0.32.5, `qwen2.5:3b` (3,1 B, Q4_K_M, digest `357c53fb659c`) |
| Configuração | `FA_LLM_PROVEDOR=ollama`, `FA_LLM_MODELO=qwen2.5:3b`, `FA_RAG_ARQUIVO_VETORES` apontando para um arquivo local e `FA_OCR_PDF=1` |

| Passo | Resultado |
|---|---|
| Enviar o PDF e conferir as leituras (1.000 e 1.120 kWh) | Campos lidos para confirmação |
| Perguntar como ajustar o consumo se o intervalo entre leituras passar de 33 dias | HTTP 200, `modo=fatura`, `origem=analista_auditado`, `abstencao=false`. A resposta traz a conferência do motor (120 kWh) e o art. 285 da REN ANEEL nº 1.000/2021 |
| Seguir o request-id `5e1f6aae-cc7e-4698-9218-4e4b63939933` no log | `rag` (3 fontes), Pesquisador, `llm` (ollama, `do_cache=false`, 72 tokens, 12,7 s), Analista, Auditor (`ok`), Comunicador, `resposta` (`analista_auditado`) e `requisicao` (200, 12,8 s) |
| Reiniciar a API e repetir a pergunta | O log registra `origem_indice=gravado` na primeira subida e `origem_indice=recarregado` depois do reinício (78 fragmentos). A pergunta repetida volta com `origem=analista_auditado`, em 3,9 s com o modelo já carregado |
| Rodar o teste automatizado `e2e/ollama.spec.ts` com `FA_E2E_OLLAMA=1` | 1 teste passou (15,2 s), request-id `174cb32c-ee1f-4c99-a2c9-2d857ab8dd28` |

O console do navegador não registrou erros nas duas execuções.

| Evidência | Arquivo |
|---|---|
| Capturas: campos lidos, resposta e cartão da resposta | `docs/assets/demo-s6/ollama-local/01-campos-lidos.png` a `03-cartao-resposta.png` |
| Vídeo da primeira execução | `docs/assets/demo-s6/ollama-local/jornada-ollama.webm` |
| Corpo de `POST /perguntar` e resumo de cada execução | `docs/assets/demo-s6/ollama-local/respostas-api/` |
| Logs da API: primeira subida, depois do reinício e durante o teste automatizado | `docs/assets/demo-s6/ollama-local/logs/` |
| Saída do teste automatizado | `docs/assets/demo-s6/ollama-local/smoke-ollama.txt` |
| Script da gravação | `scripts/demo/capturar_jornada_ollama.mjs` |

Para gravar novamente, suba o perfil descrito em [Ollama local](ollama-local.md) e execute na raiz:

```bash
npm ci --prefix apps/web
node apps/web/node_modules/playwright/cli.js install chromium
node scripts/demo/capturar_jornada_ollama.mjs ./gravacao-ollama . primeira-execucao video
```

O gravador usa o Chromium do Playwright e abre `http://localhost:3000` por padrão. Defina
`FA_WEB_URL` se a interface estiver em outro endereço. Omita `video` para salvar somente as
capturas e os dados da resposta. O script verifica o HTTP 200, o request-id, a resposta auditada
e a citação do art. 285 antes de gravar a legenda que atribui a redação ao Ollama. Correlacione
o identificador com o evento `llm` nos logs da API para confirmar a chamada ao modelo.

=== "Resposta à pergunta"
    ![Resposta à pergunta redigida com o Ollama e aprovada pelo Auditor](../assets/demo-s6/ollama-local/02-resposta-pergunta.png)

=== "Cartão da resposta"
    ![Cartão da resposta com a conferência do motor e o art. 285](../assets/demo-s6/ollama-local/03-cartao-resposta.png)

**Limites desta execução.**

- A foto não foi testada: nem o modelo de visão `qwen2.5vl:3b` nem o Tesseract estavam instalados
  na máquina.
- O perfil foi o nativo, não o Docker Compose. O volume `vetores` do Compose não foi exercitado, só
  o arquivo indicado em `FA_RAG_ARQUIVO_VETORES`.
- Depois das duas execuções, um teste manual fora da API gravou o arquivo de vetores com outra
  assinatura de corpus. O terceiro log mostra a API detectando a diferença e gravando o índice de
  novo (`descartado (corpus mudou)` e depois `gravado`). A evidência de recarga vem das execuções 1 e 2.
- O vídeo e as capturas mostram a interface da S6, ainda com "O que conseguimos verificar" e
  números com 7 casas decimais. Os dois pontos foram corrigidos na S7 (#259).

## Limites desta demonstração

- Um documento sintético por modalidade: a gravação mostra o funcionamento, não mede acurácia. A
  acurácia da leitura de foto está no [relatório da S5](../avaliacao/relatorio-s5.md).
- A gravação rodou numa só máquina, no perfil nativo. O serviço público lê fotos com Tesseract, não com o
  VLM; a leitura pelo serviço público está na gravação de 04/12, no histórico.
- Na gravação da S6, o cartão de bandeira indicava dados insuficientes. A versão atual compara o preço unitário sem tributos quando a linha em kWh identifica o patamar do mês e tem precisão suficiente. O total e o rateio do ciclo permanecem sem conclusão.
