# Demonstração da S6: aplicação funcional de ponta a ponta

Jornada completa de uma pessoa usuária no **serviço público** ([fatura-aberta.onrender.com](https://fatura-aberta.onrender.com/)),
do envio da fatura à resposta final, gravada em 04/12/2026. Tudo é fictício: o PDF e a foto são
sintéticos e nenhuma fatura real foi usada. A arquitetura está na [visão geral](../arquitetura/index.md)
e as tecnologias em [Stack tecnológica](../arquitetura/stack.md).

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
| 10–11 | Envia uma **foto** sintética e recebe os campos lidos para confirmação | `POST /api/extrair`, OCR com Tesseract dentro do serviço | 5,2 s |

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

Cada chamada à API devolveu HTTP 200 com um request-id próprio, e o navegador não registrou erros.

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

## Como gravar de novo

```bash
npm install --prefix /tmp/fa-pw playwright-core
npx --prefix /tmp/fa-pw playwright-core install ffmpeg
NODE_PATH=/tmp/fa-pw/node_modules node scripts/demo/capturar_demo_s6.mjs docs/assets/demo-s6/evidencias .
```

O vídeo gravado tem cerca de 6 MB, e o repositório aceita arquivos de até 1 MB. Antes do commit,
comprima-o com o ffmpeg que o Playwright instala (10 quadros por segundo, VP9 a 90 kbit/s):

```bash
FFMPEG=$(ls ~/Library/Caches/ms-playwright/ffmpeg-*/ffmpeg-* ~/.cache/ms-playwright/ffmpeg-*/ffmpeg-* 2>/dev/null | head -1)
"$FFMPEG" -y -i docs/assets/demo-s6/evidencias/jornada-s6.webm -an -r 10 -c:v libvpx-vp9 -b:v 90k -crf 48 \
  -row-mt 1 -deadline good -cpu-used 4 /tmp/jornada-s6.webm
mv /tmp/jornada-s6.webm docs/assets/demo-s6/evidencias/jornada-s6.webm
```

O script usa o Google Chrome instalado. Para gravar contra a aplicação local
(`docker compose -f infra/docker-compose.yml up --build`), defina `FA_WEB_URL=http://127.0.0.1:3000`.
No plano gratuito do Render, a primeira requisição depois de um período sem uso pode levar alguns
segundos a mais, porque a instância hiberna.

## Limites desta demonstração

- Um documento sintético por modalidade: a gravação mostra o funcionamento, não mede acurácia. A
  acurácia da leitura de foto está no [relatório da S5](../avaliacao/relatorio-s5.md).
- A conferência da bandeira tarifária ainda não é feita (abstenção com "dados insuficientes").
