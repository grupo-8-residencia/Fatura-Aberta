# Demonstração da S6: aplicação funcional de ponta a ponta

Jornada completa de uma pessoa usuária no **serviço público** ([fatura-aberta.onrender.com](https://fatura-aberta.onrender.com/)),
gravada em 04/12/2026 com PDF e foto sintéticos. O vídeo e as capturas mostram a resposta extrativa do Pesquisador, com a conferência do motor e citações da norma vigente. A arquitetura e as tecnologias estão na
[visão geral da arquitetura](../arquitetura/index.md).

<video controls width="100%" poster="../../assets/demo-s6/evidencias/01-inicio.png" src="../../assets/demo-s6/evidencias/jornada-s6.webm"></video>

[Baixar o vídeo (WebM, cerca de 1 min, com legendas na tela)](../assets/demo-s6/evidencias/jornada-s6.webm)

## A jornada, passo a passo

| Passo | O que a pessoa faz | Componentes envolvidos | Tempo medido |
|---|---|---|---|
| 1 | Abre a aplicação no navegador | Interface (Next.js) no Render | `/api/ready` em 0,7 s, com tabela, corpus, foto e PDF digitalizado disponíveis |
| 2 | Envia o [PDF sintético](../assets/demo-s5/fatura-sintetica-demo.pdf) e autoriza o processamento | `POST /api/extrair`, extração com pypdf | 0,3 s |
| 3 | Confere os campos lidos (mês 06/2026, 120 kWh, total R$ 130,40) e pode corrigi-los | Confirmação na interface | |
| 4 | Pergunta: "O consumo informado confere com as leituras do medidor?" | | |
| 5 | Recebe os cartões de decisão | `POST /api/analisar`: motor de regras (nível A), tabela ANEEL (nível B) e agentes | 0,3 s; agentes `concluido` |
| 6 | Lê a resposta à pergunta, com a norma citada | `POST /api/perguntar`: agentes, RAG e banco vetorial | |
| 7 | Filtra por "Nível B" e vê a fonte oficial e a data da tabela | Cartões com 5 categorias | |
| 8 | Abre o registro da conferência: regra, cálculo, data da consulta e limitações | Registro auditável do contrato `Achado` v1.1 | |
| 9 | Baixa o relatório para pedir esclarecimento à distribuidora | Exportação na interface | |
| 10–11 | Envia uma **foto** sintética e recebe os campos lidos para confirmação | `POST /api/extrair-foto`, OCR com Tesseract dentro do serviço | 5,2 s |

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

## Evidência da integração

### Rodada local com OCR e Ollama em 07/12/2026

O PDF de junho de 2026 retornou 120 kWh e R$ 130,40. A análise produziu cinco achados de nível A e dois de nível B. Ao perguntar como ajustar o consumo para um intervalo superior a 33 dias, a interface mostrou a resposta auditada com a citação do art. 285 da REN ANEEL nº 1.000/2021. O log da mesma requisição registra a busca no índice e a geração pelo `qwen2.5:3b`, com `do_cache=false`. A foto de março voltou para confirmação com 84 kWh e R$ 83,40.

[Vídeo da jornada (MP4)](../assets/demo-s6/integracao-local/jornada.mp4) · [Relatório exportado pela interface](../assets/demo-s6/integracao-local/relatorio-baixado.txt) · [Respostas das quatro rotas](../assets/demo-s6/integracao-local/respostas-api.json) · [Eventos correlacionados da API](../assets/demo-s6/integracao-local/eventos-api.jsonl).

### Rodada pública de 04/12/2026

O JSON histórico contém três respostas HTTP 200 com identificadores próprios, correspondentes à extração do PDF, à análise e à pergunta. A captura 08 e a mensagem de confirmação no log registram a leitura da foto. O gravador de 04/12 omitia a resposta da rota `/api/extrair-foto`. O console registrou zero erros.

| Evidência | Arquivo |
|---|---|
| Capturas de cada passo | `docs/assets/demo-s6/evidencias/01-inicio.png` a `08-foto-campos-lidos.png` |
| Vídeo da jornada | `docs/assets/demo-s6/evidencias/jornada-s6.webm` |
| Respostas reais de `/extrair`, `/analisar` e `/perguntar` | `docs/assets/demo-s6/evidencias/respostas-api.json` |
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

## Limites desta demonstração

- Um documento sintético por modalidade: a gravação mostra o funcionamento, não mede acurácia. A
  acurácia da leitura de foto está no [relatório da S5](../avaliacao/relatorio-s5.md).
- A conferência da bandeira tarifária ainda não é feita (abstenção com "dados insuficientes").
