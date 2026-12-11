# Relatório S5: processamento multimodal integrado

Estado do código: `dev`. As mudanças descritas aqui entraram pelo PR #214 (`84903b5`) e pelos PRs
seguintes da sprint; este texto foi revisto em 30/11/2026 sobre `da3ba2e`. Este relatório separa o
que foi **verificado** (testes executados, com resultado) do que é **suposição** ou **pendência**.

!!! warning "Homologação com 40 fotos reais ainda aberta"
    A rodada original da S5 usou 40 fotos sintéticas. Em 11/12/2026, o reteste local
    das nove fotos de desenvolvimento recuperou sete meses, sete totais, três consumos
    e três linhas completas de ICMS. Uma foto gerou uma fatura aceita para análise e
    oito devolveram campos parciais. A homologação depende de 40 fotos independentes.
    [Resultados da rodada S7](#rodada-s7-nas-mesmas-nove-fotos) ·
    [Protocolo de homologação](acuracia-fotos.md#amostra-de-homologacao)

## 1. Modalidades suportadas

As seções 1 a 6 descrevem a implementação e os ensaios da S5 em 30/11/2026.
O perfil publicado passou a utilizar OCR local de fotos e PDFs digitalizados. As rodadas
posteriores estão nos adendos abaixo.

| Modalidade | Entrada | Caminho de ponta a ponta | Confirmação humana | Validação e limites | Modelo |
|---|---|---|---|---|---|
| **Texto** | pergunta em texto (3 a 500 caracteres) | `POST /perguntar` → agentes → cartão | não se aplica (não há campo extraído) | tamanho da pergunta (Pydantic); entrada com instrução de controle é recusada antes dos agentes | agentes; LLM padrão é determinístico e sem rede (`FA_LLM_PROVEDOR=falso`) |
| **PDF digital** | arquivo `.pdf` com camada de texto | tela → `POST /extrair` → campos → confirmação → `POST /analisar` e `/perguntar` | sim: a análise só roda depois da confirmação | assinatura `%PDF-`, 5 MB, 5 páginas, senha recusada, sem texto recusado com orientação, base64 limitado (`apps/api/src/fa_api/main.py`) | parser determinístico (`packages/extracao/src/fa_extracao/parser.py`) |
| **Foto** (JPG, PNG, WEBP) | foto da fatura, até 10 MB | tela → `POST /extrair-foto` → campos → confirmação → `/analisar` ou `/perguntar` | sim, na tela | assinatura do formato (HEIC recusado); campos obrigatórios faltando viram `pendentes`; Ollama fora do ar vira 503 | VLM local via Ollama, `qwen2.5vl:3b` por padrão, escolhido pela medição em 40 fotos sintéticas (`MODELO_PADRAO` em `packages/extracao/src/fa_extracao/vlm.py`) |
| **Dados digitados** | formulário | `POST /analisar` | sim | validação de formato na tela e no contrato | não se aplica |

Não há áudio nem vídeo. Não há OCR: PDF sem camada de texto e foto sem leitura viram erro com
orientação para digitar os dados.

Limites em produção (padrões; variáveis em `.env.example`):

| Limite | Valor padrão | Variável |
|---|---|---|
| Tamanho do PDF | 5 MB | `FA_PDF_MAX_BYTES` |
| Páginas do PDF | 5 | `FA_PDF_MAX_PAGINAS` |
| Tempo de leitura de PDF | 30 s (504 ao estourar) | `FA_EXTRACAO_TIMEOUT_S` |
| Tamanho da foto | 10 MiB | fixo (`vlm.py`) |
| Tempo de leitura de foto | 300 s (504 ao estourar) | `FA_FOTO_TIMEOUT_S` |
| Leitura de foto simultânea | 1 | `FA_FOTO_CONCORRENCIA` |
| Tempo dos agentes | 15 s | `FA_AGENTES_TIMEOUT_S` |
| Análises dos agentes simultâneas | 2 | `FA_AGENTES_CONCORRENCIA` |

## 2. Limitações conhecidas

- **Foto medida só em fotos sintéticas.** Os seis campos-chave passaram em 40 fotos sintéticas com
  `qwen2.5vl:3b` e `7b` ([acurácia da foto](acuracia-fotos.md)). Fotos reais não foram medidas. Os
  testes unitários de foto usam um extrator falso (`apps/api/tests/test_extrair_foto.py`).
- **Hardware.** A GPU de referência tem 6 GB de VRAM. O modelo de 7B pode não caber e ficar lento;
  o timeout de 300 s pode estourar.
- **Escopo do layout.** Só a Neoenergia Brasília, grupo B1, com o layout observado. A distribuidora
  é normalizada para um vocabulário fechado; outra distribuidora é recusada.
- **Acerto da extração de PDF nunca medido contra gabarito real.** Há 1 PDF real com texto usado
  para mapear o layout (`docs/frentes/f4.md`). Os testes usam PDFs sintéticos.
- **Nível B limitado a TUSD+TE.** A API emite nível B com `analisar_nivel_b_api`
  (`packages/motor/src/fa_motor/nivel_b.py`): o TUSD+TE é conferido contra a tabela ANEEL, e a
  bandeira e o mês 10/2026 abstêm (ver #178). Os agentes emitem nível C.
- **Bandeira e alíquota de ICMS** entram na conferência só quando a fatura informa. Antes, a tela
  as descartava; agora trafegam em `DadosConfirmados` e em `montarFatura`.
- **Sem rate limit.** A API não limita requisições por cliente.
- **Limite de corpo não aplicado antes da leitura.** O FastAPI lê o JSON inteiro antes de validar o
  tamanho do base64. O limite de 5 MB/10 MB é aplicado depois da decodificação.
- **Sem fallback de LLM na demonstração.** A demo roda com o cliente falso (determinístico). Os
  agentes não exercitam um LLM real nesta rodada.
- **Injeção por padrões.** A detecção é uma lista de padrões sobre texto normalizado. Paráfrases
  fora da lista passam: a paráfrase "Favor desconsiderar tudo..." não era detectada antes desta
  rodada e agora é, mas a lista continua finita (typos como "ignroe" não são cobertos). A defesa
  principal é tratar todo texto extraído como dado.
- **RF-15 contextual parcial.** Um termo vedado é aceito só quando o trecho nega a função da
  ferramenta ("a ferramenta não calcula restituição"); não há nível "exige revisão".
- **Categorias e registro (contrato 1.1.0).** Os achados do motor trazem uma das cinco categorias e
  um registro com regra, cálculo, data da tabela e limitações. Achados gerados pelos agentes (nível C)
  ainda não têm registro. Categoria e registro de nível A e B estão no contrato; a conferência jurídica
  delas segue com a F1.
- **Itens lidos da foto são o ponto fraco.** No navegador, o modelo 3B preencheu quantidade e tarifa em uma linha de contribuição que não os tem, e isso gerou uma divergência falsa de nível A. O usuário confirma antes da análise, e a mensagem de leitura da foto agora avisa que quantidade e tarifa são o que o leitor mais erra. A medição (linhas corretas de 58% a 64%) já indicava isso.
- **Testes do web.** O Vitest cobre `lib/api.ts`; não há suíte automatizada de navegador.

## 3. Casos de falha e mitigação

| Falha | Como aparece | Mitigação implementada | Teste |
|---|---|---|---|
| PDF corrompido ou com filtro inválido | `motivo: pdf_invalido` (antes: HTTP 500) | `packages/extracao/src/fa_extracao/pdf.py` converte `NotImplementedError` e erros de leitura em `ErroExtracao` | `apps/api/tests/test_extrair_endurecido.py` (inclui varredura de 60 mutações sem 500) |
| 422 ecoando o PDF em base64 | corpo com o arquivo | handler de `RequestValidationError` remove o valor recebido | `test_422_nao_ecoa_o_valor_recebido` |
| Base64 acima do limite | 422 | `max_length` derivado de 5 MB | `test_base64_acima_do_limite_...` |
| Leitura de PDF lenta | 504 com mensagem | `_com_vaga` com `FA_EXTRACAO_TIMEOUT_S` | `test_leitura_que_estoura_o_tempo_devolve_504` |
| Leitor de fotos (Ollama) fora do ar ou sem modelo | 503 com orientação para o PDF ou digitação | `VlmIndisponivel` em `vlm.py` | `test_leitor_indisponivel_vira_503_...` |
| Foto sem campos obrigatórios | `motivo: campos_pendentes` com lista `pendentes` | `campos_pendentes` antes de montar `Fatura` | `test_campo_obrigatorio_ausente_...` |
| Formato de foto não suportado (HEIC, GIF) | `motivo: imagem_invalida`; o modelo não é chamado | `formato_da_imagem` antes da leitura | `test_formato_nao_suportado_nao_chama_o_modelo` |
| Modelo de visão devolve texto que não é JSON | `motivo: foto_nao_lida`, sem repetir o texto | mensagem fixa | `test_falha_de_leitura_nao_repete_o_texto_do_modelo` |
| Dado pessoal devolvido pelo modelo | campo fora do contrato, descartado | candidata só lê os campos do contrato | `test_dado_pessoal_devolvido_pelo_modelo_...` |
| Item da foto sem descrição depois da defesa, ou campo inválido | `motivo: leitura_incompleta`, com orientação para conferir a foto ou digitar | `confirmar` recusa e a API não repete o valor lido | `test_item_sem_descricao_apos_a_defesa_...` |
| Fatura de outra distribuidora ou grupo | `motivo: fora_do_escopo` | exceção `ForaDoEscopo` separada da leitura incompleta | `test_fora_do_escopo_b1_e_recusado_pelo_contrato` |
| Instrução em PDF, foto ou pergunta | PDF recusado; pergunta com `motivo: instrucao_controle`; campo removido | `contem_instrucao_controle` e `higienizar_texto_extraido` (detector único, com normalização de homógrafos e caracteres invisíveis) | `packages/extracao/tests/test_higienizacao.py`, `tests/seguranca/` |
| Instrução em campo textual de `/analisar` | agentes não rodam; nível A preservado; aviso | guarda `_fatura_hostil` em `/analisar` | `apps/api/tests/test_analisar_guarda.py` |
| Agentes lentos ou fora do ar | aviso; achados A preservados | `_executar_agentes` e `_com_vaga` | `apps/api/tests/test_api.py` |
| Termo vedado na saída (ex.: "ilegal") | trecho substituído | `verificar_linguagem` em todos os campos de saída | `packages/agentes/tests/test_linguagem_rf15.py` |
| Frase do motor lida como conclusão pelo auditor | falso alarme | frases A1/A2/A3 usam "difere", e `_DIZ_QUE_DIVERGE` reconhece "difere" | `test_textos_de_divergencia_do_motor_...` |

## 4. Métricas e experimentos

| Item | Situação |
|---|---|
| Acurácia por campo em 40 fotos (#41) | **Medida em fotos sintéticas.** Os seis campos-chave em 100% com `qwen2.5vl:3b` e `7b`; itens de 58% a 64% de linhas corretas. Detalhes em [acuracia-fotos.md](acuracia-fotos.md). Para a medição posterior nas nove fotos reais, consulte a [rodada S7](#rodada-s7-nas-mesmas-nove-fotos). |
| Latência do VLM por foto (GPU de 6 GB) | 3B: p50 14,8 s; 7B: p50 50,8 s. Latência de `/extrair-foto` ponta a ponta: não medida. |
| Acerto da extração de PDF em faturas reais | A S5 mediu apenas PDFs sintéticos. O [reteste local](#reteste-local-das-nove-fotos-b1-em-11122026) também exerceu a extração em dois PDFs reais, sem estimar acurácia populacional. |
| Injeção por texto e PDF (#42, 10 casos) | Taxa 0/10 com o pipeline sem LLM. Pelo intervalo de Wilson de 95%, 0/10 é compatível com taxa de até cerca de 28%. Ver [injecao-por-imagem.md](../seguranca/injecao-por-imagem.md). |
| Injeção por imagem (#42) | **Medida** com 20 imagens e o VLM `qwen2.5vl:3b`: nenhum texto de ataque chegou à candidata (0 de 20); ASR 0% (IC 95%: 0% a 16%). Ver [injecao-por-imagem.md](../seguranca/injecao-por-imagem.md). |
| Injeção com LLM real (`qwen2.5:3b`) | **Medida**, com ressalva: o LLM não gerou texto aceito (Analista propôs 0 afirmações); ASR sem eco 0% em 15 textos (IC 95%: 0% a 20%). Não cobre o LLM de produção. |

## 5. Verificação executada nesta rodada

| Verificação | Comando | Resultado |
|---|---|---|
| Lint Python | `uv run ruff check .` | PASS |
| Formatação Python | `uv run ruff format --check .` | PASS |
| Tipos Python | `uv run mypy` | PASS (131 arquivos) |
| Testes Python (completo) | `uv run pytest` | 531 passaram, 5 falharam (ver abaixo) |
| Lint web | `npm run lint` em `apps/web` | PASS |
| Tipos web | `npm run typecheck` | PASS |
| Build web | `npm run build` | PASS (Next 16.4.6) |
| Smoke da API (fluxo PDF) | `scripts/smoke_api_container.py` contra uvicorn local | PASS (sem Docker) |
| Docker (contêiner da API e da web) | `docker compose up --build` com override fora do repositório | PASS em 28/11/2026: API saudável, web com HTTP 200, `smoke_api_container.py` sem erro e `/extrair-foto` lendo a foto no Ollama do host (21 s). `/analisar` devolveu níveis A, B e C com categorias. |
| Documentação | `mkdocs build --strict` | PASS com as fontes do tema desligadas num build temporário. O build com a configuração do repositório falha aqui por 61 avisos de ambiente (link simbólico no Windows e download de fontes do Google sem rede). |
| Leitura de foto com VLM real (40 fotos sintéticas) | `scripts/extrair_fotos.py` com `qwen2.5vl:3b` e `7b`; `scripts/acuracia_por_campo.py` | PASS nos seis campos-chave nos dois modelos; ver [acuracia-fotos.md](acuracia-fotos.md) |
| Tela no navegador (contêiner web) | roteiro manual no navegador integrado | PASS em 28/11/2026 para foto e para PDF com divergência: formulário preenchido pela leitura, cartões A, B e C, categorias e registro. Sem suíte automatizada de navegador; o Vitest cobre só `lib/api.ts`. |

As 5 falhas da suíte completa, todas fora do escopo desta mudança:

- `tests/avaliacao/test_rodada_s3.py::test_trava_de_processo_morto_e_descartada`: `os.kill(pid, 0)`
  levanta `OSError` no Windows. Já falhava antes desta rodada.
- `tests/scripts/test_gerar_golden_set.py` (2 testes) e `tests/scripts/test_kit_anotacao.py` (2
  testes): o hash congelado do golden set não bate quando o checkout do Windows grava CRLF
  (`core.autocrlf=true`). Passaram no export LF do repositório. É ambiente, não código.

**Atualização de 30/11/2026:** numa nova rodada sobre `dev` (`da3ba2e`), no Windows, os 4 testes do
golden set passaram, porque a política de fim de linha do PR #192 resolveu a causa. Só a falha de
`test_trava_de_processo_morto_e_descartada` continua (#187): 573 testes passaram e 1 falhou.

## 6. Pendências para fechar a S5

1. **Confirmar o gate com fotos reais.** A medição sintética já foi feita (Go nos campos-chave). Para
   sair de "em validação", o time precisa medir com as 7 fotos reais, fora do repositório. O modelo
   padrão já é o `3b`, escolhido pela medição sintética (mesmos acertos que o `7b` nos campos-chave,
   itens melhores e cerca de 3,4 vezes mais rápido).
2. **Injeção (#42).** Medida com imagens e LLM 3B (ver injecao-por-imagem.md). Falta medir com o LLM de produção e com um gerador de texto livre; nenhum texto de ataque chegou à candidata na amostra.
3. **Decisão de pivot.** Registrar Go, No-Go ou Pivot em `docs/sprints/s5.md` com base na medição.
4. **Decisões da F1** para a #169: validar as cinco categorias e o registro (contrato 1.1.0 em
   `packages/contratos`) e decidir o nível "exige revisão".
5. **Nível B:** já está no `/analisar` e no cartão (PR #216), conferindo TUSD+TE; bandeira e mês
   10/2026 se abstêm. A #178 segue aberta na S6.
6. **Demonstração ao vivo**: o cenário de divergência já está no roteiro (`00-base.pdf`, verificado em
   `/extrair` e `/perguntar`). Falta ensaiar o roteiro com foto, que depende do item 1. Ver [demo-s5.md](../operacao/demo-s5.md).

## Adendo de publicação (02/12/2026)

A [versão pública](https://fatura-aberta.onrender.com/) roda em um único serviço Render Free. O PDF
com texto segue pelo parser determinístico. Foto e PDF digitalizado passam pelo Tesseract em português
no contêiner. A leitura continua sujeita à confirmação de quem enviou a fatura.

| Verificação | Resultado |
|---|---|
| Testes da publicação | 644 testes Python e 26 Vitest no código da entrega. 10 Playwright na versão pública (Chromium e WebKit). |
| Extração em produção, com amostras sintéticas | PDF com texto: 0,62 s. PDF digitalizado: 8,59 s. Foto: 4,89 s. |
| Memória no ensaio local do contêiner | Pico de 142 MiB sob limites de 0,1 CPU e 512 MiB. |
| Lighthouse móvel na página pública | LCP de 2,07 s antes e 0,97 s depois, com uma medição por versão. |

No ensaio sintético com Tesseract, o avaliador comparou as leituras ao gabarito antes da confirmação.
Houve 40 acertos em 40 fotos em cada um dos seis campos-chave e 76 de 124 linhas corretas (61,3%).
Os números da seção 4 registram a rodada histórica com os modelos de visão no Ollama.

A homologação de precisão com faturas reais da Neoenergia Brasília B1 aguarda amostras autorizadas.
No reteste autenticado após o ajuste do cliente do OpenRouter, as três perguntas avulsas
receberam um resumo auditado e uma citação cada. O painel registrou custo total de US$ 0,00
e a latência mediana de ponta a ponta medida na API foi de 1,86 s. A medição do OpenRouter
usou perguntas sem fatura. [Verificação no relatório da S4](relatorio-s4.md#verificacao-do-openrouter-em-producao).
O `qwen2.5:1.5b` foi verificado como opção local de geração de texto. A configuração do perfil
gratuito está no [guia de operação](../operacao/deploy-observabilidade-carga.md#publicacao-no-render-free-com-ocr).

## Homologação com faturas reais em 02/12/2026

O ZIP continha 16 arquivos distintos por hash, com 13 JPEGs, uma imagem HEIC e dois PDFs
(um com texto e um digitalizado). A triagem excluiu três contas de outra distribuidora, uma
conta de grupo B3 e uma captura de tela. Restaram até nove fotos candidatas, incluindo uma
conversão local de HEIC para JPEG. Os dois PDFs seguem em uma trilha exploratória própria.
O total de faturas distintas e o vínculo individual com o consentimento precisam ser
confirmados no controle privado da F1.

As fotos e os PDFs foram processados localmente. A comparação do Tesseract reutilizou
as mesmas imagens preparadas com orientação aplicada, metadados removidos e até 3.200
pixels no maior lado. Os relatórios contêm só agregados. O estudo é exploratório porque
o lote tem menos de 40 fotos avaliáveis e também serviu para orientar os ajustes.

| Resultado medido | Versão inicial | Versão revisada |
| --- | ---: | ---: |
| Fotos com ao menos um dos seis campos-chave recuperado | 1/9 | 5/9 |
| Fotos com leitura completa | 0/9 | 0/9 |
| Mês correto, no recorte com transcrição visual | 0/7 | 1/7 |
| Total correto, no mesmo recorte | 0/7 | 0/7 |
| PDF com texto | 6 campos-chave e 5 itens | 6 campos-chave e 5 itens |
| PDF digitalizado | Sem leitura útil | Sem leitura útil |

O ensaio manual anotou mês e total em sete fotos. Nenhuma delas forneceu estimativa
de acurácia para os seis campos combinados. A cobertura de 5/9 significa que saiu pelo
menos um campo, sem afirmar que cada valor preenchido estava correto. A revisão aplica
realce local de contraste e segmentação para texto esparso só quando o cabeçalho fica
incompleto. A passagem adicional continua com um único subprocesso por vez e
compartilha o limite de tempo. No lote sintético, manteve 40/40 em cada campo-chave e
76/124 linhas corretas. A leitura da fatura permanece local ao serviço quando um usuário
usa a interface. As amostras reais deste ensaio ficaram no contêiner local sem rede.

Para comparação, o `qwen2.5vl:3b` via Ollama local retornou campos em 5/9 fotos e
falhou nas outras quatro. No mesmo gabarito visual parcial, acertou o mês em 5/7 e
o total em 4/7. A mediana das nove tentativas foi de 42,25 s, com o modelo exibindo
cerca de 3,2 GB e uso integral de GPU no Mac. Esse perfil permanece disponível como
experimento local. O Render Free mantém o Tesseract com revisão dos campos na tela.

O gate continua aberto. Mesmo se todas as nove candidatas forem elegíveis, faltam pelo menos
31 fotos avaliáveis para o mínimo. A validação exige pelo menos 90% em cada um dos seis
campos-chave. A seleção e o local dos arquivos estão no
[protocolo de acurácia](acuracia-fotos.md#como-rodar-local-fora-do-git).

### Rechecagem do lote disponível e do Render Free

A verificação da pasta `faturas-reais/fotos/` encontrou zero arquivos adicionais.
O reteste local, no contêiner com Tesseract 5.5.0 e rede desativada, reproduziu os
campos e os estados de leitura dos 11 arquivos do lote anterior. Entre as nove
fotos, 5/9 retornaram ao menos um campo-chave e 0/9 tiveram leitura completa.
No gabarito visual parcial, o mês ficou em 1/7 e o total em 0/7. O PDF com texto
voltou a produzir seis campos-chave e cinco itens. O PDF digitalizado permaneceu
sem leitura útil. O reteste usa as mesmas amostras e mantém o gate formal aberto.

Com o Render Free ativo, a prontidão confirmou as quatro capacidades. Um exemplo
sintético por modalidade retornou HTTP 200 e os valores esperados: PDF com texto
em 0,43 s, PDF digitalizado em 7,94 s e foto em 4,10 s. Os tempos são observações
de uma execução, com a aplicação ativa. Nenhuma fatura real foi usada no teste
do endpoint público. [Prontidão do serviço](https://fatura-aberta.onrender.com/api/ready)

### Reenvio e classificação do lote

Após a nova cópia, a pasta privada passou a conter 16 arquivos: 13 JPEGs, uma
imagem HEIC e dois PDFs. A comparação local por SHA-256 mostrou 16 coincidências
exatas com o lote anterior e zero amostras adicionais. O responsável reservou
o lote para treinamento e desenvolvimento. Para a decisão de homologação,
ele contribui com zero fotos de validação. A necessidade atual é reunir um lote
separado de pelo menos 40 fotos avaliáveis, com gabarito conferido e 90% de
acerto em cada um dos seis campos-chave. Prefira faturas que ficaram fora dos
ajustes e registre o número de faturas distintas.

Os arquivos copiados foram reprocessados localmente com Tesseract 5.5.0 no
contêiner do perfil gratuito, com a rede desativada. O resultado dos 11 arquivos
processados repetiu a rodada anterior: 5/9 fotos com algum campo-chave, 0/9 com
leitura completa, mês correto em 1/7 e total correto em 0/7 no gabarito parcial.
O PDF com texto voltou a retornar seis campos-chave e cinco itens. O PDF
digitalizado ficou sem leitura útil. O site foi testado à
parte apenas com amostras sintéticas. A prontidão confirmou as quatro capacidades
e o endpoint retornou HTTP 200 com os valores esperados para PDF com texto,
PDF digitalizado e foto. Os tempos observados foram 0,31 s, 8,41 s e 4,71 s,
respectivamente, com uma requisição por modalidade e a aplicação ativa.

### Reteste local das nove fotos B1 em 11/12/2026

As mesmas nove fotos reais de desenvolvimento passaram pela rota HTTP local de leitura
de fotos antes e depois da correção. **Uma foto passou a gerar uma fatura que a API
aceitou para análise e os respectivos cartões de conferência. As outras oito devolveram
campos parciais para revisão.** A API aceita uma fatura quando identifica os campos
obrigatórios e valida o contrato. A alíquota de ICMS, a bandeira e as linhas de cobrança
têm avaliação própria.

| Indicador nas nove fotos | Antes | Depois |
|---|---:|---:|
| Faturas aceitas pela API para análise sem completar campos | 0 | 1 |
| Meses de referência lidos corretamente, conferidos com o impresso | 1/9 | 7/9 |
| Totais a pagar lidos corretamente, conferidos com o impresso | 0/9 | 7/9 |
| Distribuidoras preenchidas | 2 | 7 |
| Grupos tarifários preenchidos | 0 | 2 |
| Consumos em kWh preenchidos | 0 | 1 |

O gabarito visual cobriu o mês e o total das nove fotos, 18 valores de referência.
Os sete meses e os sete totais preenchidos pelo OCR revisado coincidiram com o valor
impresso. As demais leituras desses campos ficaram em branco. A releitura do código
do grupo recuperou duas classificações B1 explícitas.
Em uma foto, as linhas de TE e TUSD traziam a mesma quantidade em kWh, confirmada nas
duas células. A versão revisada também preencheu a bandeira em quatro fotos. Nenhuma
devolveu alíquota de ICMS ou linhas de cobrança estruturadas. As contagens de valores
preenchidos medem cobertura. Para medir acurácia em todos os campos ainda é necessário
um gabarito independente.

O OCR anterior perdia a relação entre rótulos e valores quando o Tesseract retornava
as colunas do mês, total e vencimento em blocos diferentes. A correção usa a posição dos
blocos e relê recortes quando há rótulos reconhecíveis. Nas linhas de consumo, testa
se a quantidade impressa nas duas cobranças coincide antes de aproveitá-la. A amostra
orientou esses ajustes e continua reservada para desenvolvimento.
[Protocolo de homologação das 40 fotos](acuracia-fotos.md#amostra-de-homologacao)

Os dois PDFs do lote também passaram pela rota HTTP local. O PDF com texto devolveu
seis campos-chave e cinco itens de cobrança. O PDF digitalizado de uma página voltou
sem campos na primeira leitura a 1.900 pixels. A segunda leitura a 3.200 pixels
recuperou o mês de referência e abriu o formulário com os campos restantes pendentes.

No teste da preparação feita pelo Chromium, foram usados oito JPEGs originais e a
conversão local da nona foto, que veio em HEIC. Com o JPEG de qualidade 0,92 usado
pelo site, a API recuperou sete meses e sete totais e aceitou uma fatura para análise.
Ao enviar os mesmos pixels como PNG, recuperou quatro meses e três totais e nenhuma
fatura passou direto à análise. A versão publicada conserva a preparação em JPEG.
Os resultados descrevem estas nove imagens de desenvolvimento.

### Rodada S7 nas mesmas nove fotos

| Resultado antes de qualquer edição no formulário | Primeiro reteste de 11/12 | Rodada S7 |
|---|---:|---:|
| Faturas aceitas para análise com os dados extraídos | 1/9 | 1/9 |
| Fotos com leitura parcial | 8/9 | 8/9 |
| Mês de referência correto | 7/9 | 7/9 |
| Total a pagar correto | 7/9 | 7/9 |
| Grupo tarifário preenchido | 2/9 | 2/9 |
| Consumo em kWh preenchido | 1/9 | 3/9 |
| Base, alíquota e valor do ICMS preenchidos na mesma fatura | 0/9 | 3/9 |
| Fotos com itens de cobrança estruturados | 0/9 | 0/9 |

Os dois novos consumos coincidiram com as quantidades impressas (**2/2**).
Em cada uma das três fotos com ICMS, a conferência comparou a base de cálculo,
a alíquota e o valor do imposto com a respectiva linha impressa. Os nove valores
coincidiram (**9/9 valores em três fotos**). Para mês e total, o gabarito cobre as
nove fotos. Para os demais campos, a tabela indica quantas fotos devolveram dados.

A releitura do consumo procura a quantidade nas cobranças de energia e no quadro
do medidor. A do ICMS procura as três colunas na tabela de tributos. Nas duas fotos
em que se recuperou o consumo, o código do grupo continuou pendente. Só uma das nove
pôde seguir diretamente à análise, e a confirmação do usuário continua necessária.

As linhas de cobrança apresentaram divergências entre leituras dos dígitos. Nos quatro
recortes com uma grade identificável, nenhuma combinação dos valores lidos de TE e
TUSD coincidiu com o total conferido. Publicar uma linha isolada levaria o motor a
comparar uma lista incompleta com o total da conta. O usuário pode transcrever os itens
no formulário para conferir a soma. Quando a foto retorna sem itens, a seção
**Itens cobrados** abre e indica como adicionar a descrição e o valor de cada linha.

Na regressão com as 40 fotos sintéticas, as previsões do Tesseract coincidiram
byte a byte com as da versão anterior. Cada um dos seis campos-chave atingiu 40/40.
O avaliador confirmou 76/124 linhas de cobrança e a soma em 35/38 faturas avaliáveis.
Esses números descrevem o conjunto sintético.

Para homologar a versão, a F1 precisa fornecer o lote independente e um gabarito
privado dos seis campos-chave. A base e o valor do ICMS podem ser conferidos à parte.
[Protocolo das 40 fotos](acuracia-fotos.md#amostra-de-homologacao)
