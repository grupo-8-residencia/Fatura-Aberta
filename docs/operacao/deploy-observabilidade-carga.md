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

Para executar com o Ollama no host, instale o modelo auditado com
`ollama pull qwen2.5vl:3b`. O Compose usa `host.docker.internal:11434` como destino.
Em Linux, configure o Ollama para aceitar conexões da rede Docker e mantenha a
porta protegida do acesso público. No Docker Desktop, confirme que o contêiner
consegue alcançar o serviço do host.

Outra opção é o serviço privado do Compose. Execute:

```bash
docker compose -f infra/docker-compose.yml --profile visao up -d ollama
docker compose -f infra/docker-compose.yml exec ollama ollama pull qwen2.5vl:3b
FA_VLM_URL=http://ollama:11434 FA_PRONTIDAO_EXIGE_VISAO=1 \
  docker compose -f infra/docker-compose.yml up -d --build --wait api web
```

`GET /api/ready` informa separadamente a disponibilidade da tabela, do corpus, da
foto e do PDF digitalizado. `FA_PRONTIDAO_EXIGE_VISAO=1` torna a leitura de foto
obrigatória para a prontidão. Registre o identificador do modelo efetivamente
instalado e valide com arquivos sintéticos. A imagem padrão contém `pdftoppm` para
renderizar a primeira página de um PDF digitalizado em memória. Divida o arquivo
no aparelho quando os dados principais estiverem em outra página. Campos ausentes
podem ser corrigidos na tela antes da conferência. A leitura precisa de até 300 s
e a primeira chamada pode carregar o modelo. O parser de PDFs com texto e a
digitação também funcionam quando os modelos estão indisponíveis.

### Perfil HTTPS

Defina em `.env`:

```dotenv
FA_AMBIENTE=producao
FA_DOMINIO=fatura.example
FA_URL_PUBLICA=https://fatura.example
FA_ENDERECO_HTTPS=0.0.0.0
FA_PRONTIDAO_EXIGE_VISAO=1
```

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

## Observabilidade mínima

- `GET /saude` confirma que o processo responde. `GET /ready` distingue a
  disponibilidade das capacidades e sinaliza dependências com problema.
- `GET /metricas` expõe a contagem de análises e a duração média.
  `GET /metricas/processamento` expõe o p95 das até 256 últimas respostas de cada
  rota de processamento. Os valores são locais a um processo e excluem o tempo
  de upload e o conteúdo de faturas.
- Logs operacionais registram indisponibilidade dos agentes com um identificador da
  solicitação e detalhes sanitizados. O contêiner da API desabilita access logs brutos.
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
preencher os que ficaram pendentes.

A [interface em produção](https://fatura-aberta.onrender.com/) e a
[verificação de prontidão](https://fatura-aberta.onrender.com/api/ready) usam
o mesmo subdomínio do Render.

No Render, crie um **Web Service** a partir do repositório público com runtime
**Docker**, diretório raiz do repositório, caminho `infra/Dockerfile.render` e
plano **Free**. Configure `/api/ready` como health check. Use o subdomínio HTTPS
fornecido pelo Render. Em um workspace sem meio de pagamento, exceder as cotas
gratuitas pode suspender temporariamente o serviço ou os novos builds. A
instância também hiberna após inatividade.

Para testar com os mesmos limites de CPU e memória:

```bash
docker build -f infra/Dockerfile.render -t fatura-aberta-render:local .
docker run --rm --name fatura-aberta-render \
  --cpus=0.1 --memory=512m -p 127.0.0.1:3415:10000 fatura-aberta-render:local
```

Com o serviço ativo, confira `/api/ready` e teste foto, PDF digitalizado, PDF
com texto e conferência com dados sintéticos. Avalie a precisão da extração no
ambiente real conforme o [protocolo de acurácia](../avaliacao/acuracia-fotos.md)
antes de declarar concluída a homologação com faturas reais.

### Geração de texto opcional

Mantenha `FA_LLM_PROVEDOR=falso` ou deixe a variável ausente para usar as citações
extraídas do corpus local. O motor de conferência, a leitura de fotos e os PDFs
funcionam com este perfil. Ele é o padrão do serviço Render Free.

Para acrescentar um resumo normativo em perguntas avulsas, configure
`FA_LLM_PROVEDOR=openrouter` e `OPENROUTER_API_KEY` no ambiente privado da API.
O cliente usa [`openrouter/free`](https://openrouter.ai/openrouter/free) e
restringe [preço e coleta de dados](https://openrouter.ai/docs/guides/routing/provider-selection)
na seleção do provedor. A busca usa o índice local. A consulta remota inclui um
trecho público selecionado pela busca e instruções fixas. A pergunta, a data
informada e os dados e arquivos da fatura ficam no fluxo local. Sem chave,
modelo gratuito compatível, cota, disponibilidade ou aprovação do auditor,
a resposta usa as citações extraídas do corpus. O cache guarda resumos do
corpus em memória e há uma chamada remota por vez em cada processo.

Para gerar texto no próprio computador, instale o
[Qwen 2.5 de 1,5 bilhão de parâmetros](https://ollama.com/library/qwen2.5:1.5b)
com `ollama pull qwen2.5:1.5b` e configure `FA_LLM_PROVEDOR=ollama` na API.
No Compose, use `FA_LLM_URL=http://host.docker.internal:11434` quando o Ollama
estiver no host. O perfil da API usa contexto de 4.096 tokens, limita a geração
a 220 e pede ao [Ollama](https://docs.ollama.com/api/chat) que descarregue o
modelo após 30 segundos ociosos. Use este perfil em um host com memória para o
modelo. Os scripts de avaliação continuam com os respectivos modelos históricos.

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

Na demonstração pública, use apenas dados sintéticos. Os valores digitados
são enviados à API no Render. Câmera e PDF digitalizado exigem um Ollama
privado e capacidade compatível de processamento. Confirme essa capacidade
antes de ativar a prontidão estrita.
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
