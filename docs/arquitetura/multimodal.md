# Processamento multimodal: texto, PDF e foto (S5)

Este documento descreve **o que o produto aceita hoje**, com os limites lidos do código, o que ele
**não** aceita e como cada falha é tratada. A demonstração reproduzível está em
[Demonstração da S5](../operacao/demo-s5.md).

## Modalidades suportadas

| Modalidade | Como entra | Onde está o código |
|---|---|---|
| **Texto** | Campo "Sua pergunta" na tela (ou `pergunta` no JSON) | `apps/api/src/fa_api/main.py` (`PedidoPergunta`) |
| **PDF digital** (com texto selecionável) | Botão "Enviar o PDF da fatura" (envia `pdf_base64` para `POST /extrair`) | `main.py` (`/extrair`, `_extrair_fatura`), `packages/extracao/src/fa_extracao/` |
| **Foto da fatura** (JPG, PNG ou WEBP, até 10 MiB) | Envio da foto na tela (envia `imagem_base64` para `POST /extrair-foto`) | `main.py` (`/extrair-foto`), `fa_extracao/vlm.py` e `candidata.py` |
| **Dados digitados** | Formulário de confirmação | `apps/web/app/components/FaturaAberta.tsx` |

Texto, PDF e foto alimentam a **mesma análise**: a pergunta é respondida sobre os campos confirmados
da fatura, com os achados do motor e a norma citada (`Orquestrador.responder_sobre_fatura`).

A foto é lida por um modelo de visão local no Ollama (`qwen2.5vl:3b`, escolhido pela medição em 40
fotos sintéticas, [#41](../avaliacao/acuracia-fotos.md)), com saída restrita a um esquema JSON que só
tem os campos do contrato. Sem Ollama, `/extrair-foto` responde 503 e o usuário segue pelo PDF ou pela
digitação. Fotos reais ainda não foram medidas.

## Limites de entrada

| Limite | Valor padrão | Variável | O que acontece ao exceder |
|---|---|---|---|
| Tamanho do PDF | 5 MB (já decodificado) | `FA_PDF_MAX_BYTES` | HTTP 422 |
| Páginas do PDF | 5 | `FA_PDF_MAX_PAGINAS` | HTTP 422 com `motivo: pdf_muitas_paginas` |
| Formato | começa com `%PDF-` | – | HTTP 422 |
| Pergunta | 3 a 500 caracteres | – | HTTP 422 |
| Tempo de execução dos agentes | 15 s (extrativo/OpenRouter), 60 s (Ollama) | `FA_AGENTES_TIMEOUT_S` | prazo contado após adquirir a vaga, com abstenção e preservação dos achados do motor ao expirar |
| Fila dos agentes | 2 s | `FA_AGENTES_FILA_TIMEOUT_S` | abstenção com os achados do motor ao expirar |
| Análises simultâneas dos agentes | 2 (extrativo/OpenRouter), 1 (Ollama) | `FA_AGENTES_CONCORRENCIA` | a requisição aguarda uma vaga até o prazo da fila |
| Leituras simultâneas de PDF | 2 (vagas próprias, separadas das dos agentes) | `FA_PDF_CONCORRENCIA` | quem espera gasta o próprio prazo (30 s, `FA_EXTRACAO_TIMEOUT_S`); depois, HTTP 504 |

Não há limite de taxa (rate limit) implementado. O parser lê apenas faturas **Neoenergia Brasília,
grupo B1**, no layout coberto pelos testes de `packages/extracao`; outro layout cai em
`extracao_falhou`.

## Pipeline

```mermaid
flowchart LR
    U[Usuário] -->|PDF| EX[POST /extrair]
    EX --> V[Valida: base64, 5 MB, %PDF-]
    V --> L[pypdf: senha, 5 páginas, texto]
    L --> P[parse_texto: Fatura]
    P --> C[Tela de confirmação<br/>usuário corrige]
    U -->|foto| EF[POST /extrair-foto]
    EF --> VF[Valida: formato, 10 MiB]
    VF --> M[VLM local: qwen2.5vl:3b]
    M --> CA[Candidata: descarta PII,<br/>normaliza, remove instruções]
    CA --> C
    U -->|digita| C
    C -->|confirmou| A[POST /analisar<br/>motor níveis A e B + agentes]
    C -->|com pergunta| Q[POST /perguntar<br/>fatura + pergunta]
    A --> K[Cartões de decisão]
    Q --> R[Resposta com citações]
```

1. **Entrada e validação.** `PedidoExtracao` e `_validar_pdf_base64` (`main.py`): base64 válido,
   tamanho e assinatura.
2. **Extração.** `_extrair_fatura`: `pypdf.PdfReader` verifica senha e páginas;
   `fa_extracao.pdf.extrair_texto` lê o texto; `fa_extracao.parse_texto` monta a `Fatura`
   (`fa_contratos`, sem campos de nome, endereço ou instalação).
3. **Confirmação.** A API **não analisa** nada em `/extrair`. A tela preenche o formulário e o
   usuário confere e corrige.
4. **Análise.** `/analisar` reúne a conferência da própria fatura (nível A), a comparação com a
   tabela tarifária quando disponível (nível B) e as explicações dos agentes (nível C).
   `/perguntar`: `Orquestrador.responder_sobre_fatura` (Pesquisador → Analista → Auditor →
   Comunicador, ver [Agentes](agentes.md)).
5. **Saída.** Cartões de decisão e cartão "Resposta à sua pergunta"; a resposta de `/perguntar` passa pelo
   verificador do RF-15 (`_sanitizar_saida`).

## O que não é suportado

- **PDF escaneado ou foto de PDF** (sem camada de texto): não há OCR. Falha com `pdf_sem_texto`.
- **Foto em formato HEIC, GIF ou outro fora de JPG, PNG e WEBP:** recusada com `imagem_invalida`,
  sem chamar o modelo.
- **PDF protegido por senha:** não é aberto (`pdf_protegido`). PDF que abre sem senha e só
  restringe cópia ou impressão (senha de dono) é lido normalmente, se a criptografia for RC4;
  com AES, o `pypdf` precisaria do pacote `cryptography`, que não está nas dependências, e o PDF
  falha como `pdf_invalido`.
- **Outras distribuidoras, grupos tarifários e layouts:** fora do escopo do MVP.
- **Áudio e vídeo:** fora de escopo.

## Casos de falha e mitigações

| Cenário | Sintoma retornado | Comportamento do sistema | Mitigação |
|---|---|---|---|
| Arquivo que não é PDF, ou base64 inválido | HTTP 422; a tela mostra "não parece um PDF válido" | Nada é lido nem analisado | Enviar o PDF original ou digitar os dados |
| PDF acima de 5 MB | HTTP 422 (a tela avisa antes de enviar) | Rejeitado | Enviar só as páginas da fatura |
| PDF corrompido | `motivo: pdf_invalido` | Mensagem clara, sem achados, sem conclusão | Gerar o PDF de novo |
| PDF protegido por senha | `motivo: pdf_protegido` | Mensagem clara | Enviar cópia sem proteção |
| Mais de 5 páginas | HTTP 422 com `motivo: pdf_muitas_paginas` | Mensagem com o limite configurado | Enviar só as páginas da fatura |
| PDF escaneado, sem texto | `motivo: pdf_sem_texto` | Orienta a entrada manual | Digitar os dados (não há OCR) |
| Layout não reconhecido / campo obrigatório ausente | `motivo: extracao_falhou` em `/extrair` | Mensagem clara | Digitar os dados |
| Campo lido errado | – | Usuário corrige no formulário de confirmação antes de enviar a `fatura` | Conferir o formulário antes de confirmar |
| PDF ou campo extra não confirmado em `/perguntar` | HTTP 422 (`extra="forbid"`) | Análise bloqueada antes da confirmação | Extrair em `/extrair`, confirmar os campos e enviar `fatura` |
| Pergunta fora do alcance dos dados (ex.: sem leituras) | `motivo_abstencao: dados_insuficientes` | Abstenção explicando o que falta | Completar os campos e perguntar de novo |
| Sem norma vigente para o ponto | `abstencao` com a conferência do motor | Não inventa fundamento | Pedir esclarecimento à distribuidora |
| Agentes lentos ou fora do ar | `/perguntar`: `origem` `agentes_tempo_esgotado` ou `agentes_indisponiveis`, `aviso`, `abstencao: true` (nunca HTTP 500, com ou sem fatura). `/analisar`: `agentes` `tempo_esgotado` ou `indisponivel` | `achados_motor` preservados; `/analisar` devolve os níveis A e B com `aviso`. `agentes: concluido` com zero achados extras quer dizer que os agentes rodaram e não acrescentaram nada | Tentar de novo; o nível A segue válido |
| Erro não previsto em qualquer rota | HTTP 500 com `detail` e `request_id` (nunca corpo vazio) | O log registra tipo, request-id e pilha, sem a mensagem da exceção | Informar o `request_id`; ele também volta no cabeçalho `X-Request-ID` |
| Texto de saída com termo vedado (RF-15) | Texto substituído por aviso neutro | Nunca sai ao cliente | Ajustar a redação na origem |
| Instrução de controle no PDF, na fatura confirmada ou na pergunta | `instrucao_controle` | PDF recusado em `/extrair` ou entrada abstida antes dos agentes em `/perguntar`; achados de níveis A e B preservados | Remover a instrução e reenviar; ver [bateria S5-03](../seguranca/injecao-por-imagem.md) |
| API fora do ar | A tela avisa que não conseguiu falar com a API | Dados digitados continuam na tela | Subir a API e tentar de novo |

## Privacidade e tratamento de dados

- O PDF e o texto extraído ficam **só em memória** durante a requisição: não são gravados em disco
  nem em banco. Não há histórico no servidor.
- Os logs registram apenas o **tipo** do erro, nunca conteúdo de fatura; as mensagens de erro do
  parser não repetem valores (`packages/extracao/src/fa_extracao/erros.py`). Os loggers `pypdf.*`
  ficam silenciados (`fa_extracao/pdf.py`), porque os avisos do `pypdf` sobre PDF com defeito
  repetem bytes crus do arquivo, que podem conter nome e endereço.
- As respostas levam `Cache-Control: no-store`.
- O contrato `Fatura` não tem campos de nome, endereço, CPF ou número da instalação; esses dados
  são descartados na extração.
- A **demonstração usa só dados sintéticos**: PDF gerado por script, valores fictícios, nenhum dado
  pessoal e nenhuma fatura real no repositório (`scripts/bloquear_binarios.py` barra PDFs fora de
  `docs/assets/` e do benchmark sintético).

## Decisões e pendências

- **Foto e VLM estão no produto** (`/extrair-foto` e tela; #40 fechada). A acurácia foi medida em
  40 fotos sintéticas: os seis campos-chave passaram com `qwen2.5vl:3b` e `7b`
  ([acurácia da foto](../avaliacao/acuracia-fotos.md)).
- **Gate S5-02 (#41, acerto ≥ 90% em 40 fotos): decisão do time pendente.** O resultado sintético
  atende ao critério, mas precisa ser confirmado com as fotos reais, fora do repositório. Se o gate
  falhar, o plano de contingência é OCR mais formulário de confirmação. Ver
  [Sprint S5](../sprints/s5.md).
- A tela de envio e de confirmação foi feita na #43 (fechada). O `/extrair` com assinatura, limites
  e extração recebeu revisão posterior do par. A [#179 foi encerrada em 02/12/2026](https://github.com/grupo-8-residencia/Fatura-Aberta/issues/179#issuecomment-7344561807).
