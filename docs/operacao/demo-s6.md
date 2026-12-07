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

O destino padrão é o serviço público. Para usar a aplicação local, suba o perfil desejado e defina `FA_WEB_URL=http://127.0.0.1:3000` antes de gravar. A primeira requisição ao Render pode demorar enquanto a instância acorda.

O gravador aguarda as quatro chamadas da interface, exige HTTP 200 e salva o identificador de cada resposta em `respostas-api.json`. Para a fatura de exemplo, ele exige achados dos níveis A e B, uma resposta com citação e a participação dos agentes no rastro. O vídeo identifica a origem da resposta recebida.

Para demonstrar a geração local com a fatura, siga `docs/operacao/ollama-local.md` na revisão que integra o Ollama da S6. Compare a origem observada na pergunta com o evento de chamada real ao modelo pelo mesmo request-id. O campo `analista_auditado` indica que o Auditor aprovou a redação. O campo `pesquisador_extrativo` identifica a resposta com trechos do corpus. Um registro de resposta extrativa sozinho não comprova geração pelo modelo.

## Limites desta demonstração

- Um documento sintético por modalidade: a gravação mostra o funcionamento, não mede acurácia. A
  acurácia da leitura de foto está no [relatório da S5](../avaliacao/relatorio-s5.md).
- A gravação rodou numa só máquina, no perfil nativo. O serviço público lê fotos com Tesseract, não com o
  VLM; a leitura pelo serviço público está na gravação de 04/12, no histórico.
- A conferência da bandeira tarifária ainda não é feita (abstenção com "dados insuficientes").
