# Plano de contingência offline — Sprint 7

## 1. Identificação

- Projeto: Fatura Aberta — Grupo 8
- Sprint: S7
- Issue: #50 — Preparar a apresentação e ensaiar a demo com plano offline
- Frente responsável: F1 — Produto, Pesquisa e Conformidade
- Responsável: Natália Evelin Maria dos Santos
- Data do teste: 07/12/2026
- Commit testado: `e200f4a`
- Commit-base da documentação: `33229c2`
- Status: teste funcional offline realizado; documentação e ensaio em andamento.

## 2. Objetivo

Garantir a continuidade da apresentação do Fatura Aberta diante de falhas de conectividade, indisponibilidade do ambiente publicado ou problemas nos serviços externos.

O plano contempla três estratégias de demonstração, priorizando a continuidade da apresentação e a transparência sobre as funcionalidades efetivamente executadas.

## 3. Estratégias de demonstração

### Plano A — Ambiente publicado

Utilizar a aplicação publicada como primeira opção de demonstração.

Procedimentos:

- Verificar a disponibilidade da aplicação antes da apresentação.
- Carregar uma fatura sintética.
- Demonstrar a extração e a confirmação dos dados.
- Apresentar os cartões de decisão dos níveis A e B.
- Demonstrar a fundamentação normativa.
- Apresentar as limitações e possibilidades de exportação do relatório.

Caso a aplicação publicada esteja indisponível, utilizar o Plano B.

### Plano B — Ambiente local offline

Executar a aplicação localmente utilizando Docker Compose e Ollama, com os modelos previamente instalados.

#### Pré-requisitos

- Docker em execução.
- Imagens dos serviços previamente construídas.
- Ollama instalado e em execução.
- Modelos de linguagem previamente baixados.
- Base tarifária e corpus normativo disponíveis localmente.
- Fatura sintética disponível no computador.

#### Configuração

O arquivo `.env` deve conter:

    FA_LLM_PROVEDOR=ollama
    FA_LLM_MODELO=qwen2.5:3b
    FA_VLM_MODELO=qwen2.5vl:3b

O arquivo `.env` não deve ser versionado.

#### Inicialização

Com o Ollama em execução, iniciar os serviços locais:

    docker compose up -d --no-build --pull never

Verificar a situação dos serviços:

    docker compose ps

Verificar a prontidão da API:

    curl http://127.0.0.1:8000/ready

Acessar a aplicação:

    http://127.0.0.1:3000

A preparação das imagens e o download dos modelos devem ocorrer antes da interrupção da conexão externa.

A configuração do Ollama está detalhada em [Ollama local](ollama-local.md).

### Plano C — Demonstração por evidências previamente gravadas

Caso os ambientes publicado e local estejam indisponíveis, utilizar:

- Apresentação armazenada localmente.
- Vídeo previamente gravado da jornada de demonstração.
- Capturas de tela da extração e da conferência.
- Capturas da fundamentação normativa.
- Exemplos de relatórios gerados.
- Evidências técnicas da execução.

O vídeo da Sprint 6 poderá ser utilizado como contingência, desde que sua versão seja identificada durante a apresentação.

A utilização desses materiais deverá ser comunicada ao público como demonstração previamente registrada, e não como execução em tempo real.

A disponibilidade e a reprodução offline desses materiais deverão ser verificadas durante o ensaio.

## 4. Teste funcional offline

### 4.1. Ambiente utilizado

| Componente | Configuração |
| --- | --- |
| Sistema operacional | macOS |
| Hardware | Apple M4 |
| Backend | Docker Compose |
| Frontend | Ambiente local |
| Provedor de IA | Ollama |
| Modelo de linguagem | qwen2.5:3b |
| Modelo de visão instalado | qwen2.5vl:3b |
| Commit testado | e200f4a |
| Data | 07/12/2026 |

### 4.2. Verificação de conectividade

A conexão de rede externa foi desativada durante o teste, conforme procedimento executado pela responsável.

Antes e depois da demonstração, foi executado:

    curl -I --max-time 10 github.com

Resultado observado:

    curl: (6) Could not resolve host: github.com

A falha de resolução DNS constitui evidência complementar da indisponibilidade de acesso externo durante o teste, embora isoladamente não comprove o bloqueio de todas as conexões possíveis.

### 4.3. Cenário utilizado

Foi utilizada a fatura sintética disponível em:

[PDF sintético de demonstração](../assets/demo-s5/fatura-sintetica-demo.pdf)

| Informação | Valor |
| --- | --- |
| Distribuidora | Neoenergia Brasília |
| Mês de referência | 06/2026 |
| Consumo | 120 kWh |
| Total informado | R$ 130,40 |
| Grupo tarifário | B1 |
| Bandeira | Amarela |

A utilização de uma fatura sintética evita a exposição de dados pessoais de consumidores reais durante a demonstração.

### 4.4. Pergunta de fundamentação normativa

> Como o consumo desta fatura deve ser ajustado se o intervalo entre leituras passar de 33 dias?

A aplicação apresentou uma resposta fundamentada no art. 285 da REN ANEEL nº 1.000/2021, acompanhada da ressalva de que a aplicação da norma depende dos dados específicos da fatura.

## 5. Resultados observados

### 5.1. Motor de conferência

| Verificação | Nível | Resultado |
| --- | --- | --- |
| Consumo medido | A | Compatível |
| Total da fatura | A | Compatível |
| Linha Consumo-TUSD | A | Compatível |
| Linha Consumo-TE | A | Compatível |
| ICMS | A | Compatível |
| Tarifa TUSD+TE | B | Divergência identificada |
| Bandeira tarifária | B | Dados insuficientes |

A divergência tarifária identificada não constitui, por si só, confirmação de cobrança indevida.

A abstenção de conclusão sobre a bandeira tarifária preserva a transparência quanto às limitações dos dados e das regras implementadas.

### 5.2. Evidências da execução local

| Indicador | Resultado |
| --- | --- |
| Extração do PDF | HTTP 200 |
| Análise da fatura | HTTP 200 |
| Fundamentação normativa | HTTP 200 |
| Provedor de IA | Ollama |
| Modelo | qwen2.5:3b |
| Digest | 357c53fb659c |
| Utilização de cache | false |
| Tokens de saída | 72 |
| Pesquisador | status ok |
| Analista | status ok |
| Auditor | status ok |
| Comunicador | status ok |
| Origem da resposta | analista_auditado |
| Abstenção da resposta | false |
| Citações normativas | 1 |

### 5.3. Tempos registrados

| Operação | Tempo |
| --- | --- |
| Extração do PDF | 8,07 ms |
| Análise final da fatura | 3,13 ms |
| Inferência do modelo | 5.201,62 ms |
| Resposta completa | 5.214,87 ms |

Identificador da requisição de fundamentação normativa:

    2857d6be-8958-47d7-ba9d-2f0e5d1198f2

Horário de conclusão:

- UTC: 07/12/2026, 14:46:06.
- Horário de Brasília: 07/12/2026, 11:46:06.

Os tempos correspondem a uma execução específica e não constituem um benchmark de desempenho.

### 5.4. Recuperação normativa

Os logs registraram a recuperação dos seguintes fragmentos:

- `ren1000-art-285`
- `ren1000-art-260::p2`
- `ren956-mod8-s82-234-235`

A resposta final foi registrada com origem `analista_auditado`, uma citação normativa e ausência de utilização do cache de respostas do modelo.

Esses registros demonstram a realização de uma nova inferência local durante a jornada testada.

## 6. Matriz de contingência

| Risco | Ação de contingência |
| --- | --- |
| Falha de internet | Migrar para o ambiente local |
| Indisponibilidade da aplicação publicada | Utilizar o Plano B |
| Indisponibilidade do Docker | Utilizar o Plano C |
| Falha do Ollama | Apresentar a conferência determinística, se disponível, e utilizar evidências gravadas para a fundamentação normativa |
| Falha na extração | Utilizar preenchimento manual dos dados sintéticos |
| Falha na projeção | Utilizar apresentação em PDF armazenada localmente |

## 7. Registro de evidências

Os seguintes arquivos foram gerados durante os testes no Mac:

- `evidencia-demo-local-s7.txt`
- `evidencia-demo-offline-s7.txt`
- `evidencia-rede-offline-s7.txt`

Destino previsto no repositório:

    docs/assets/demo-s7/evidencias/

Os arquivos originais permanecem no computador utilizado para os testes e deverão ser incorporados ao repositório após revisão de seu conteúdo.

Não incluir credenciais, tokens de acesso, faturas reais ou dados pessoais de consumidores.

## 8. Limitações e pontos de atenção

- A interface permaneceu exibindo o indicador "Online" durante o teste offline. O significado e o comportamento desse indicador devem ser verificados pela frente responsável.
- O teste funcional foi realizado com uma fatura sintética em PDF.
- A extração de fotografias em modo offline não foi validada nesta execução.
- A inicialização a frio sem internet ainda não foi validada.
- A reprodução offline dos materiais de contingência deverá ser verificada durante o ensaio.
- O teste foi realizado no commit `e200f4a`, não devendo seus resultados ser automaticamente atribuídos a versões posteriores.
- A ferramenta possui finalidade acadêmica e informativa, não substituindo os órgãos oficiais ou os canais de atendimento da distribuidora.

## 9. Checklist histórico — 07/12/2026

- [x] Configurar Docker e Ollama.
- [x] Disponibilizar os modelos locais.
- [x] Executar a conferência de uma fatura sintética sem internet.
- [x] Executar nova inferência local sem cache.
- [x] Registrar a indisponibilidade de acesso externo antes e depois da demonstração.
- [x] Gerar os arquivos de evidência.
- [ ] Incorporar e revisar os arquivos originais no repositório.
- [ ] Verificar a inicialização do ambiente sem internet.
- [ ] Preparar apresentação em formato editável e PDF.
- [ ] Verificar a reprodução dos materiais de contingência sem internet.
- [ ] Realizar pelo menos um ensaio completo.
- [ ] Registrar os resultados do ensaio.
- [ ] Submeter a documentação para revisão.

## 10. Situação histórica dos critérios de aceite — 07/12/2026

| Critério | Situação |
| --- | --- |
| Plano offline testado sem rede | Jornada principal executada; evidências originais pendentes de incorporação |
| Pelo menos um ensaio completo | Pendente |

## 11. Conclusão do teste de 07/12/2026

O teste funcional realizado em 07/12/2026 demonstrou a viabilidade da execução local da jornada principal do Fatura Aberta, incluindo extração de PDF, conferência determinística, comparação tarifária e fundamentação normativa com inferência local pelo Ollama.

A configuração constitui uma alternativa de contingência para a apresentação da Sprint 7 em caso de indisponibilidade da conexão externa.

A conclusão da issue #50 permanece condicionada à consolidação das evidências, à preparação da apresentação e à realização do ensaio completo.

## 12. Atualização da validação — 09/12/2026

A F1 realizou uma nova rodada de validação operacional
utilizando a release S7, commit `31a9479` da main.

Os resultados anteriores permanecem como registro
histórico do teste realizado em 07/12/2026.

### 12.1. Resultados da release S7

- [x] Ambiente independente com Docker e Ollama.
- [x] Disponibilidade da API e da interface Web.
- [x] Extração da fatura sintética em PDF.
- [x] Conferência aritmética e tarifária.
- [x] Inferência local online sem cache.
- [x] Inferência local offline sem cache.
- [x] Exportação dos relatórios online e offline.
- [x] Reinicialização dos contêineres offline.
- [x] Reprodução local de vídeo de contingência.
- [x] Organização e verificação das novas evidências.
- [ ] Identificação definitiva do vídeo selecionado.
- [ ] Confirmação da atualização do Render.
- [ ] Revisão dos slides.
- [ ] Realização do ensaio completo.
- [ ] Registro do resultado do ensaio.

### 12.2. Ambiente local de contingência

O ambiente de demonstração foi configurado
separadamente do ambiente de usabilidade.

| Componente | Configuração |
|---|---|
| Commit | 31a9479 |
| Projeto Docker | fatura-aberta-demo-s7 |
| Interface Web | localhost:3001 |
| API | localhost:8001 |
| LLM | qwen2.5:3b |
| Provedor | Ollama |

Comando validado para reinicialização offline:

    docker compose -p fatura-aberta-demo-s7 up -d --no-build --pull never --wait

Verificação de disponibilidade:

    curl -fsS http://localhost:3001/api/ready

Acesso à aplicação:

    http://localhost:3001

A reinicialização dos contêineres foi concluída
com sucesso em um procedimento de 12 segundos.

O acesso externo ao GitHub estava indisponível
antes e depois da inicialização.

O teste não incluiu a reinicialização do computador,
do Docker Desktop ou do serviço Ollama.

### 12.3. Ressalvas sobre a inteligência artificial

A execução do modelo local foi comprovada pelos logs.

A resposta final online apresentou origem
`analista_auditado`, enquanto a resposta offline
apresentou origem `pesquisador_extrativo`.

A execução do LLM não implica necessariamente
a utilização do texto gerado na resposta final.

As limitações de clareza e pertinência das
referências normativas deverão ser encaminhadas
às frentes F2 e F5.

### 12.4. Relatório e evidências

Os resultados detalhados desta rodada estão disponíveis
no documento:

[Validação técnica da demonstração S7](validacao-offline-s7.md).

As cinco novas evidências foram organizadas em:

    docs/assets/demo-s7/evidencias/

As cópias foram comparadas com os arquivos preservados
localmente, sem diferenças identificadas.

As evidências originais de 07/12 constituem registros
separados e não foram substituídas por esta rodada.

### 12.5. Situação atual dos critérios de aceite

| Critério | Situação |
|---|---|
| Plano offline testado sem rede | Validado no cenário de contingência testado em 09/12 |
| Pelo menos um ensaio completo | Pendente |

O Plano B encontra-se operacionalmente validado
no cenário testado, com as ressalvas documentadas.

A utilização do Plano A depende da confirmação
da versão publicada no Render pela F6.

A issue #50 permanece em andamento até a realização
do ensaio completo e o registro de seus resultados.
