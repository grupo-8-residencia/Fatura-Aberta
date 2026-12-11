# Deploy, observabilidade e carga

## Execução local com Docker

```bash
docker compose -f infra/docker-compose.yml up --build --wait
```

A interface fica em `http://127.0.0.1:3000` e a API em
`http://127.0.0.1:8000`. As duas portas são vinculadas apenas à máquina local.
O navegador acessa a API pela mesma origem, em `/api`, por meio do Next.
Use `docker compose -f infra/docker-compose.yml down` para encerrar os serviços.

A imagem da API inclui `dados/normas` (corpus e manifesto normativo) e
`dados/tarifas` (base e proveniência tarifária), ambos em `/app/dados/` e sob o
usuário `aplicacao`. Os diretórios de benchmark e golden set ficam fora do
contexto de build. O smoke do CI chama `/analisar` com uma fatura sintética de
consumo divergente e `/perguntar`; exige explicação de nível C e citações em
ambas as respostas.

### Leitor de imagens e PDF digitalizado

O Compose usa Tesseract em português para fotos e Poppler para ler as páginas digitalizadas de um PDF em sequência, até o limite configurado. Esse perfil funciona localmente, inclusive sem o serviço Ollama. Para exigir o leitor na prontidão, configure `FA_PRONTIDAO_EXIGE_VISAO=1` no `.env`. Execute `docker compose up --build --wait` e confira `foto: true` e `pdf_digitalizado: true` em `/api/ready`. A escolha do leitor é independente do gerador de texto configurado por `FA_LLM_PROVEDOR`.

Para usar um modelo de visão no lugar do OCR, defina `FA_LEITOR_IMAGEM=ollama` na API. No host, instale o modelo com
`ollama pull qwen2.5vl:3b`. O Compose usa `host.docker.internal:11434` como destino.
Em Linux, configure o Ollama para aceitar conexões da rede Docker e mantenha a
porta protegida do acesso público. No Docker Desktop, confirme que o contêiner
consegue alcançar o serviço do host.

Outra opção é o serviço privado do Compose. Execute:

```bash
docker compose -f infra/docker-compose.yml --profile visao up -d ollama
docker compose -f infra/docker-compose.yml exec ollama ollama pull qwen2.5vl:3b
FA_LEITOR_IMAGEM=ollama FA_VLM_URL=http://ollama:11434 FA_PRONTIDAO_EXIGE_VISAO=1 \
  docker compose -f infra/docker-compose.yml up -d --build --wait api web
```

`GET /api/ready` informa separadamente a disponibilidade da tabela, do corpus, da
foto e do PDF digitalizado. `FA_PRONTIDAO_EXIGE_VISAO=1` torna a leitura de foto
obrigatória para a prontidão. Registre o identificador do modelo efetivamente
instalado e valide com arquivos sintéticos. A imagem padrão contém `pdftoppm` para
renderizar uma página de cada vez em memória. A leitura procura a primeira página
com os campos completos, inclusive em PDFs com rodapé textual sobre a imagem.
Se a leitura for parcial, a tela apresenta os campos de uma única página para revisão.
O limite padrão é de cinco páginas por PDF e todas compartilham o prazo do leitor. A leitura precisa de até 300 s
e a primeira chamada pode carregar o modelo. O parser de PDFs com texto e a
digitação também funcionam quando os modelos estão indisponíveis.

### Perfil HTTPS

Defina em `.env`:

```dotenv
FA_AMBIENTE=producao
FA_LLM_PROVEDOR=openrouter
FA_OPENROUTER_MODELO=openrouter/free
FA_DOMINIO=fatura.example
FA_URL_PUBLICA=https://fatura.example
FA_ENDERECO_HTTPS=0.0.0.0
FA_PRONTIDAO_EXIGE_VISAO=1
```

Para habilitar o resumo normativo no Compose, configure a chave `OPENROUTER_API_KEY`
no `.env` privado do host. Sem chave, o serviço usa as citações do corpus local.

Aponte o DNS para o host, libere TCP 80/443 e suba os serviços com
`docker compose -f infra/docker-compose.yml --profile https up -d --build --wait`.
A borda Caddy termina TLS, redireciona HTTP e atende `/api` na mesma origem.
As portas diretas de web e API ficam em loopback. O Caddy usa uma rede privada
dedicada para encaminhar o IP do cliente à API. Ajuste `FA_IP_DA_BORDA_INTERNA` e
`FA_SUBREDE_BORDA` juntas se o intervalo conflitar com outra rede. Mantenha
habilitada a limitação por IP e repita os testes com os valores do ambiente.

Identifique o SHA dos dois artefatos antes de publicar. Confira `/api/ready`,
`/manifest.webmanifest`, `/sw.js`, `/pwa-build.js`, `/offline.html` e os ícones
via HTTPS. Use uma fatura sintética para provar o fluxo de ponta a ponta. Guarde
os artefatos da versão anterior para restaurar web e API juntos em caso de
regressão. Depois de restaurar, repita o teste de análise e de atualização do PWA.

## Prazos e concorrência dos agentes

As variáveis abaixo estão em `.env.example` e são aceitas tanto em execução nativa quanto no Compose.

| Variável | Extrativo/OpenRouter | Ollama | Controle |
| --- | --- | --- | --- |
| `FA_AGENTES_TIMEOUT_S` | 15 s | 60 s | Prazo de execução após adquirir a vaga |
| `FA_AGENTES_FILA_TIMEOUT_S` | 2 s | 2 s | Prazo para adquirir a vaga |
| `FA_AGENTES_CONCORRENCIA` | 2 | 1 | Número máximo de análises simultâneas dos agentes por processo |
| `FA_LLM_TIMEOUT_S` | — | 55 s | Prazo do cliente Ollama, limitado pelo orçamento restante da execução |

O prazo da fila é independente do prazo de execução. Se a fila ou a execução
expirar, `/analisar` devolve os achados determinísticos disponíveis com aviso e
`/perguntar` sinaliza abstenção preservando os achados do motor. Quando esgota
apenas o prazo do Ollama, os agentes ainda podem concluir com o fallback
determinístico T5 dentro do prazo da execução.

## Observabilidade mínima

- `GET /saude` confirma que o processo responde. No Render, o campo `revisao`
  identifica o commit em execução. Compare o valor de `/api/saude` com o SHA
  validado no GitHub antes de considerar a publicação concluída.
  `GET /ready` devolve HTTP 503
  quando o corpus ou a tabela de tarifas estão indisponíveis. O corpo indica quais
  capacidades estão prontas.
- `GET /metricas` expõe contagem e duração média das análises, além do número de
  amostras, p95 e duração mais recente por rota, etapa e agente executado. As etapas
  são extração, motor, RAG e agentes. O p95 usa até 256 medições recentes de cada
  série por processo. `GET /metricas/processamento` mantém as métricas de rota.
  As respostas contêm somente estatísticas de operação e usam `Cache-Control: no-store`.
  Em `FA_AMBIENTE=producao`, ambas as rotas operam em modo restrito por padrão (`403`):
  configure `FA_METRICAS_TOKEN` no painel do ambiente e envie `Authorization: Bearer <token>`
  para consulta operacional autenticada (ou `FA_METRICAS_PUBLICAS=1` apenas quando a borda
  restringir o acesso externamente).
- Os logs JSON de `POST /analisar` registram evento `agente` com agente, duração
  em milissegundos, origem (`llm` ou `fallback_t5`), indicador de timeout e
  `request_id` correlacionável com o cabeçalho `X-Request-ID`. Os eventos de
  falha registram detalhes sanitizados e o contêiner desabilita access logs brutos.
- O corpo e a concorrência são limitados antes da análise. Respostas da API,
  incluindo erros, usam `Cache-Control: no-store`.

### Revisão de privacidade dos logs

Antes de aceitar um deploy, envie à API somente uma fatura sintética com um marcador
fictício no campo `distribuidora` (por exemplo, `MARCADOR_TESTE_44`). Confira os logs
da API e do provedor: o marcador, o corpo da requisição e os valores da fatura não
devem aparecer. Repita com uma requisição inválida para cobrir erros de validação.
Registre data, ambiente e resultado da revisão, sem copiar o corpo da requisição
para a documentação. Não use faturas reais neste teste.

**Evidência local (09/11/2026):** uma requisição válida e uma inválida com
marcador fictício retornaram HTTP 200 e 422. A inspeção dos logs do contêiner
mostrou método, caminho e status, sem o marcador ou corpo.

**Evidência pública (09/11/2026):** as mesmas duas requisições retornaram
HTTP 200 e 422. Em **Application logs** da API no Render, a busca pelo marcador
fictício no intervalo de uma hora retornou "No matching logs". As entradas
correspondentes mostraram método, caminho e status, sem corpo da requisição.

**Revisão após publicação da `dev` (11/11/2026, 08:54 BRT):** uma requisição
válida e outra inválida com marcador sintético retornaram HTTP 200 e 422.
Em **Application logs** da API no Render, a busca pelo marcador no intervalo
de uma hora retornou "No matching logs". As entradas correspondentes exibiram
método, caminho e status, sem o corpo das requisições.

## Teste de carga leve

Com a API em execução, rode:

```bash
uv run python scripts/teste_carga_leve.py
```

O comando faz 100 requisições sintéticas a `POST /analisar`, com 5 simultâneas.
A meta aceita para a S6 é **100% de respostas HTTP 200 e p95 ≤ 2.000 ms**,
com a aplicação já ativa. O comando sai com erro se a meta não for atingida.
Ele não usa dados reais. Para medir o serviço público, rode:

```bash
uv run python scripts/teste_carga_leve.py --url https://URL-DA-API
```

No plano gratuito do Render, após um período sem tráfego, faça também uma
requisição isolada e anote sua duração antes do teste acima. Essa primeira
requisição pode incluir o tempo de inicialização do serviço e não entra no p95
da meta para a aplicação já ativa.

```bash
uv run python scripts/teste_carga_leve.py --url https://URL-DA-API --requisicoes 1 --concorrencia 1 --timeout-segundos 120 --p95-max-ms 120000
```

Documente a data, a URL, a quantidade de requisições, a concorrência, a taxa de
sucesso e o p95. A execução local não substitui a medição pública. O aceite
da meta foi registrado pela responsável da frente F6 na
[issue #44](https://github.com/grupo-8-residencia/Fatura-Aberta/issues/44#issuecomment-6795360157)
em 11/11/2026.

**Evidência local (09/11/2026):** com API e interface em Docker Compose,
100/100 respostas HTTP 200, 5 requisições simultâneas, p95 de 7 ms em
`127.0.0.1`. A interface e `/saude` responderam HTTP 200.

**Evidência pública (09/11/2026):** 100/100 respostas HTTP 200, 5
requisições simultâneas, p95 de 523 ms na API do Render, após a aplicação
estar ativa. O formulário público retornou o cartão de decisão com dados
sintéticos. A meta proposta foi atingida e posteriormente aceita.

**Medição adicional (09/11/2026):** a primeira requisição isolada após um
período sem tráfego manual respondeu HTTP 200 em 15.658 ms. Não foi verificado
no painel se a instância havia hibernado, portanto esse tempo não deve ser
tratado como tempo de inicialização confirmado. Em seguida, com o serviço
ativo, 100/100 respostas HTTP 200 e p95 de 777 ms com 5 simultâneas.

**Validação da `dev` publicada (11/11/2026, 08:53 BRT):** na API pública,
100/100 respostas HTTP 200, 5 requisições simultâneas e p95 de 578 ms,
com a aplicação ativa. A interface e `GET /saude` responderam HTTP 200;
o formulário com valores sintéticos exibiu o cartão de decisão. O preflight
CORS autorizou a origem da interface e rejeitou uma origem não configurada.

## Publicação no Render Free com OCR

O perfil `infra/Dockerfile.render` executa web, FastAPI, Tesseract em português e
Poppler em um único serviço. O navegador usa `/api` na mesma origem e o
processo da API escuta apenas no loopback do contêiner. O OCR extrai texto sem
chamar serviços externos. A interface pede revisão dos campos lidos e permite
preencher os que ficaram pendentes. A geração textual opcional ocorre no
OpenRouter. A imagem usa o embedder determinístico local, pré-gera os vetores do
corpus no build (`FA_RAG_ARQUIVO_VETORES=/app/.cache/fa-rag/vetores.json`), pré-aquece
a tabela tarifária e o índice no `lifespan` de produção e emite `Strict-Transport-Security`
(`max-age=31536000`) tanto no Next.js quanto na FastAPI. Não carrega pesos de
um LLM nem exige GPU.

A [interface em produção](https://fatura-aberta.onrender.com/) e a
[verificação de prontidão](https://fatura-aberta.onrender.com/api/ready) usam
o mesmo subdomínio do Render.

No Render, crie um **Web Service** a partir do repositório público com runtime
**Docker**, diretório raiz do repositório, caminho `infra/Dockerfile.render` e
plano **Free**. Configure `/api/ready` como health check. Use o subdomínio HTTPS
fornecido pelo Render. Em um workspace sem meio de pagamento, exceder as cotas
gratuitas pode suspender temporariamente o serviço ou os novos builds. A
instância também hiberna após inatividade.

Para atualizar o serviço existente, confira em **Settings** qual branch está
vinculada e, em **Events**, se o merge já iniciou um deploy da revisão desejada.
Se o deploy já estiver em curso, aguarde **Live**. Se for manual e a revisão
validada estiver no topo da branch vinculada, autentique a CLI com `render login`
e execute `render deploys create srv-dc86lcs0916s73aqr43g --wait --confirm`.
Se a branch apontar para outro commit, use `--commit` com o SHA completo
validado. O painel mostra o histórico de deploys e a revisão ativa.
[Opções de deploy do Render](https://render.com/docs/deploys)

Para testar com os mesmos limites de CPU e memória:

```bash
docker build -f infra/Dockerfile.render -t fatura-aberta-render:local .
docker run --rm --name fatura-aberta-render \
  --cpus=0.1 --memory=512m -p 127.0.0.1:3415:10000 fatura-aberta-render:local
```

Depois que o serviço estiver ativo, execute os comandos em Bash com Git, curl, jq e uv na raiz do checkout validado.
O primeiro compara o commit em execução com o local. O segundo confere se todas as capacidades
estão disponíveis. O último testa a API com dados sintéticos, incluindo o PDF híbrido com capa.

```bash
set -euo pipefail
base=https://fatura-aberta.onrender.com/api
curl -fsS --max-time 120 "$base/saude" | jq -e --arg sha "$(git rev-parse HEAD)" '.revisao == $sha'
curl -fsS --max-time 120 "$base/ready" | jq -e '.status == "ok" and ([.capacidades.tarifas, .capacidades.corpus, .capacidades.foto, .capacidades.pdf_digitalizado] | all(. == true))'
FA_API_BASE_URL="$base" uv run --locked python scripts/smoke_api_container.py --ocr
```

Na interface, abra **Fatura**, siga para **Ajuda** e confira se os controles **Voltar** e
**Avançar** do navegador restauram essas telas. Avalie a precisão da extração no
ambiente real conforme o [protocolo de acurácia](../avaliacao/acuracia-fotos.md)
antes de declarar concluída a homologação com faturas reais.

### Ativar OpenRouter gratuito no Render

A imagem Render usa o perfil extrativo até `FA_LLM_PROVEDOR=openrouter` ser configurado
explicitamente. A chave habilita o resumo de normas públicas. Sem a chave, a API usa as citações extraídas do
corpus local e segue conferindo faturas, fotos e PDFs.

1. Abra [API Keys no OpenRouter](https://openrouter.ai/settings/keys) e crie uma
   chave exclusiva para o Fatura Aberta. Use a conta gratuita sem adicionar
   créditos nem ativar recarga automática. A cota anunciada para o perfil
   gratuito é de 50 requisições por dia. [Cotas e modelos gratuitos](https://openrouter.ai/collections/free-models/)
2. Abra [Environment do serviço fatura-aberta](https://dashboard.render.com/web/srv-dc86lcs0916s73aqr43g/env).
   Em **Environment Variables**, defina `FA_LLM_PROVEDOR=openrouter`,
   `FA_OPENROUTER_MODELO=openrouter/free` e `OPENROUTER_API_KEY` com a chave.
   Guarde a chave apenas no ambiente do servidor. Evite incluí-la no Git, nas
   variáveis `NEXT_PUBLIC_*`, no chat ou em capturas de tela.
3. Selecione **Save and deploy** para aplicar as variáveis ao build existente.
   Aguarde o estado **Live**. Para retornar ao perfil extrativo, defina
   `FA_LLM_PROVEDOR=falso`, remova a chave do ambiente e aplique as mudanças.
   [Segredos e tipos de deploy no Render](https://render.com/docs/configure-environment-variables)

O roteador gratuito padrão escolhe um modelo compatível a cada chamada.
`FA_OPENROUTER_MODELO` aceita o identificador exato de um modelo. O cliente
restringe preço a zero, coleta de dados e suporte à saída estruturada em
qualquer configuração. [Roteador gratuito do OpenRouter](https://openrouter.ai/openrouter/free) · [Restrições de roteamento](https://openrouter.ai/docs/guides/routing/provider-selection)

A API oferece esse resumo em perguntas avulsas, sem
fatura. Ela busca no índice local e envia um trecho público e instruções
fixas. A pergunta, a data informada e os dados e arquivos da fatura ficam no
serviço. Se faltar chave, modelo compatível, cota, disponibilidade ou aprovação
do auditor, a API responde com as citações extraídas do corpus. O cache guarda
resumos do corpus em memória e há uma chamada remota por vez em cada processo.

### Confirmar a ativação sem expor a chave

Com o serviço **Live**, confirme `GET /api/ready` e envie uma pergunta sintética
sem fatura. O comando chama apenas o serviço público e dispensa a chave.

```bash
curl -fsS --max-time 120 https://fatura-aberta.onrender.com/api/ready

curl -fsS --max-time 30 https://fatura-aberta.onrender.com/api/perguntar \
  -H 'Content-Type: application/json' \
  -w '%{stderr}HTTP %{http_code} | %{time_total}s\n' \
  -d '{"pergunta":"A diferença resultante da aplicação do custo de disponibilidade pode ser compensada no futuro?","data_referencia":"2025-03-01","persona":"marcia"}' \
  | jq '{modo, origem, abstencao, citacoes: (.citacoes | length), rastro}'
```

Registre a hora, a duração, a origem da resposta, o resultado da auditoria e as
citações. Uma resposta HTTP 200 com `origem=pesquisador_extrativo` confirma o
fallback. Com o perfil ativo, `origem=analista_auditado` identifica um resumo
aprovado pelo auditor. Para comprovar a chamada autenticada, confirme também
a atividade da chave exclusiva no mesmo horário. Anote modelo, tokens, latência
e custo exibido quando disponíveis. Uma chamada ao provedor com custo **US$ 0**
e um resumo aceito são duas verificações. Uma consulta atendida pelo cache pode
não gerar nova atividade. Para testar dispositivos diferentes, faça perguntas
sobre bandeira tarifária em unidade com medição apropriada e antecedência do
aviso de reprogramação do calendário de leitura, usando a mesma data de referência.
[Atividade do OpenRouter](https://openrouter.ai/activity)

### Geração local com Ollama

Para gerar texto no próprio computador, execute `ollama pull qwen2.5:3b` e configure
`FA_LLM_PROVEDOR=ollama` na API.
No Compose, use `FA_LLM_URL=http://host.docker.internal:11434` quando o Ollama
estiver no host. O perfil da API usa contexto de 4.096 tokens, limita a geração
a 220 e pede ao [Ollama](https://docs.ollama.com/api/chat) que descarregue o
modelo após 30 segundos ociosos. Use este perfil em um host com memória para o
modelo. O [smoke de fundamentação no navegador](ollama-local.md#repetir-o-smoke-automatizado)
usa esse perfil. O [benchmark de latência](../avaliacao/relatorio-s6-latencia-agentes.md)
usa `qwen2.5:1.5b` em CPU e GPU. Os scripts de avaliação continuam com os respectivos modelos históricos.

### Evidências da publicação de 02/12/2026

| Verificação | Resultado | Condições |
| --- | --- | --- |
| Suítes do repositório | 644 Python e 26 Vitest aprovados | Testes locais da versão integrada |
| Navegadores | 10 testes aprovados | Chromium e WebKit contra o serviço público |
| PDF com texto | 0,62 s e 5 itens extraídos | Um documento sintético no serviço ativo |
| PDF digitalizado | 8,59 s e 5 itens extraídos | Um documento sintético no serviço ativo |
| Foto | 4,89 s e 3 itens extraídos | Uma foto sintética no serviço ativo |
| Acurácia do Tesseract | 40/40 em cada campo-chave e 76/124 linhas corretas (61,3%) | Lote local de 40 fotos sintéticas, antes da confirmação |
| LCP móvel | 2,07 s antes e 0,97 s depois | Uma execução Lighthouse 13.6.0 por versão |
| Memória do contêiner | Pico de 142 MiB | Cgroup local com 0,1 CPU e 512 MiB durante o smoke de OCR |
| Perguntas avulsas no perfil extrativo | 9/9 HTTP 200, com citações e sem abstenção | Serviço ativo, mediana de 363 ms (312 a 719 ms); amostra de funcionamento |

O ensaio mede o fluxo com exemplos sintéticos e tem um caso por modalidade.
A precisão em faturas reais depende de amostras autorizadas.

### Ensaio após configurar o OpenRouter

Em 02/12/2026, o Render marcou como **Live** o deploy `70bbfb3`, acionado pela
alteração do ambiente. `/api/ready` respondeu com tarifas, corpus, foto e PDF
digitalizado disponíveis. As três consultas avulsas foram executadas em
sequência a partir das 16h34 BRT, com data de referência de 01/03/2025.

| Consulta sintética | Dispositivo mais bem classificado | HTTP | Duração | Origem |
| --- | --- | --- | ---: | --- |
| Compensação do custo de disponibilidade | REN ANEEL 1.000/2021, art. 290, § 2º | 200 | 747 ms | Extrativa |
| Bandeira tarifária e medição apropriada | REN ANEEL 1.000/2021, art. 307, § 1º | 200 | 332 ms | Extrativa |
| Aviso de reprogramação da leitura | REN ANEEL 1.000/2021, art. 260, § 2º | 200 | 382 ms | Extrativa |

Mediana de ponta a ponta de 382 ms. Cada resposta teve três citações e
nenhuma se absteve. O Analista produziu zero rascunhos. O painel OpenRouter
Logs, filtrado pela chave do serviço, não mostrou gerações nessa janela.
Esta rodada confirma o caminho extrativo. O roteador está configurado para
gratuito, com preço máximo de zero por prompt, conclusão e requisição.
[Tarifa publicada do roteador](https://openrouter.ai/openrouter/free)

Após a correção da configuração, a rodada das 16h38 BRT retornou 3/3 HTTP 200,
cada resposta extrativa com três citações e sem abstenção. A mediana foi de
1.941 ms (1.347 a 2.975 ms). O painel da chave registrou duas chamadas ao
**ERNIE-5.5-Flash-Preview (free)**, no provedor Baidu Qianfan, a **US$ 0,00** cada.
Elas usaram 178 e 206 tokens de entrada e 220 tokens de saída em cada chamada.
Ambas encerraram com `length`, e nenhuma produziu um resumo entregue. A
terceira consulta usou a resposta extrativa sem uma nova geração registrada.
[Painel de registros do OpenRouter](https://openrouter.ai/logs)

Após o deploy `5b75ac2`, o cliente passou a reservar até 768 tokens para
geração, solicitando esforço leve de raciocínio. O tamanho máximo do resumo
continuou em 360 caracteres. O roteiro e o teto de preço zero foram mantidos.

| Reteste das 16h53 BRT | HTTP | Duração de ponta a ponta | Resultado |
| --- | ---: | ---: | --- |
| Compensação do custo de disponibilidade | 200 | 2.324 ms | Resumo aprovado, art. 290, § 2º |
| Bandeira tarifária e medição apropriada | 200 | 1.396 ms | Resumo aprovado, art. 307, § 1º |
| Aviso de reprogramação da leitura | 200 | 1.860 ms | Resumo aprovado, art. 260, § 2º |

As três consultas trouxeram uma citação cada, sem abstenções nem uso da
resposta extrativa. A mediana de ponta a ponta foi de 1.860 ms. O painel da
chave registrou três chamadas ao ERNIE-5.5-Flash-Preview (free), da Baidu
Qianfan, todas encerradas com `stop` e **custo total de US$ 0,00**. Foram
611 tokens de entrada e 549 de saída. O tempo até o primeiro token no
provedor teve mediana de 0,59 s (0,44 a 0,65 s). Somadas às duas gerações da
rodada anterior, foram cinco chamadas observadas a US$ 0,00. Cada ensaio
usou três perguntas sintéticas e mede o funcionamento do caminho autenticado.

## Demonstração anterior no Render com dois serviços

1. A partir da `dev` atual, crie um **Web Service Docker** para a API com
   `infra/Dockerfile.api` e contexto de build `.` (raiz do repositório).
   Configure `FA_API_PORT=8000`, `PORT=8000`, `FA_AMBIENTE=producao` e o health check `/ready`.
2. Anote a URL HTTPS da API. Crie outro **Web Service Docker** para a interface,
   com `apps/web/Dockerfile` e contexto de build `apps/web`. Configure
   `NEXT_PUBLIC_API_URL` com a URL HTTPS da API **antes do build** e `PORT=3000`.
3. Anote a URL HTTPS da interface. Na API, configure `FA_CORS_ORIGINS` com essa
   origem exata, sem caminho (por exemplo, `https://minha-interface.onrender.com`),
   e faça novo deploy da API. Não use `*`. A interface deve ser reconstruída se
   `NEXT_PUBLIC_API_URL` mudar. Se `FA_CORS_ORIGINS` contiver HTTP, caminho,
   credenciais ou outra origem inválida, a API não inicia e registra
   `ValueError: FA_CORS_ORIGINS deve conter apenas origens HTTPS exatas`.
4. Confirme `GET /ready`, abra a interface e envie uma fatura sintética pelo
   formulário. Confira o manifesto, o service worker e o fallback offline.
   Depois execute o teste de carga e a revisão de logs acima.

Na demonstração com dois serviços, os valores digitados eram enviados à API no
Render. A leitura de imagens via Ollama dependia de um servidor privado com o
modelo de visão instalado. No serviço único atual, o Tesseract processa fotos e
PDFs digitalizados dentro do contêiner. Use dados sintéticos na demonstração.
Configure segredos somente no painel do provedor, nunca em `NEXT_PUBLIC_*`
nem no Git.

A [interface da demonstração](https://fatura-aberta-web-s6.onrender.com/) e a
[API da demonstração](https://fatura-aberta-api-s6.onrender.com/saude) foram
publicadas no plano gratuito. Em 11/11/2026, o deploy manual do commit `f9e4135`
da branch `dev` deixou os dois serviços com status **Live**.

## Rollback no Render

Se o deploy apresentar falhas, no painel do Render abra o serviço afetado,
vá a **Deploys** e use **Rollback** em uma versão anterior aprovada. Confirme
`/api/ready` e o fluxo sintético depois da reversão no serviço único. O rollback
pelo painel desativa o deploy automático. Reative-o se ele fazia parte do fluxo
de publicação.
