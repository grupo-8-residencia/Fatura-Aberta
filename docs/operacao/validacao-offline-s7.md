# Validação técnica da demonstração — S7

## 1. Identificação

| Campo | Informação |
|---|---|
| Projeto | Fatura Aberta — Grupo 8 |
| Responsável | Natália Evelin Maria dos Santos — F1 |
| Data | 09/12/2026 |
| Issue | #50 |
| Release | S7 |
| Commit testado | 31a9479 |
| Situação | Validação operacional com ressalvas |

## 2. Objetivo

Verificar a viabilidade da demonstração local em
caso de indisponibilidade do Render ou da internet,
conforme o plano de contingência do PR #283.

## 3. Ambiente

- macOS, Docker Desktop e Ollama.
- Worktree independente no commit 31a9479.
- Projeto Docker: fatura-aberta-demo-s7.
- Web: localhost:3001.
- API: localhost:8001.
- LLM: qwen2.5:3b.
- Digest: 357c53fb659c.
- VLM configurado: qwen2.5vl:3b.
- Sub-rede Docker: 172.29.20.0/24.

O ambiente de usabilidade da issue #47 foi preservado.

A API e a interface Web apresentaram estado healthy.
O endpoint /api/ready retornou status ok.

## 4. Fatura sintética

Foi utilizado o documento
[fatura-sintetica-demo.pdf](../assets/demo-s5/fatura-sintetica-demo.pdf).

| Campo | Valor |
|---|---|
| Distribuidora | Neoenergia Brasília |
| Grupo | B1 |
| Referência | 06/2026 |
| Consumo | 120 kWh |
| TUSD | R$ 60,00 |
| TE | R$ 56,40 |
| ICMS | R$ 14,33 |
| Total | R$ 130,40 |

Nenhuma fatura real de consumidor foi utilizada.

## 5. Resultados da conferência

As execuções online e offline apresentaram as mesmas
classificações nos sete cartões.

| Verificação | Nível | Resultado |
|---|---|---|
| Consumo medido | A | Compatível |
| Total da fatura | A | Compatível |
| TUSD | A | Compatível |
| TE | A | Compatível |
| ICMS | A | Compatível |
| Tarifa TUSD+TE | B | Divergência identificada |
| Bandeira tarifária | B | Dados insuficientes |

Tarifa sem tributos informada: R$ 0,82000/kWh.
Referência do motor: R$ 0,82672/kWh.
Diferença absoluta: R$ 0,00672/kWh.

A divergência não constitui conclusão sobre
cobrança indevida.

## 6. Inteligência artificial

### Teste online

Pergunta:

> Como o consumo desta fatura deve ser ajustado se
> o intervalo entre leituras passar de 33 dias?

Request ID:

`8dfb66d2-b88c-4ae4-86c7-eee0fc8624ab`

Origem final: analista_auditado.

### Teste offline

Pergunta:

> Qual é o intervalo regular de leitura do medidor
> previsto pela ANEEL e como isso se relaciona com
> o consumo desta fatura?

Request ID:

`281b674c-333a-4272-b1e3-df195533d2c5`

Origem final: pesquisador_extrativo.

### Resultados

| Indicador | Online | Offline |
|---|---:|---:|
| Extração do PDF | 17,39 ms | 6,88 ms |
| Inferência do LLM | 5250,49 ms | 3779,55 ms |
| Requisição da pergunta | 5271,03 ms | 3802,51 ms |
| Tokens gerados | 72 | 8 |
| Cache da resposta | Não | Não |
| Citações finais | 1 | 3 |
| HTTP | 200 | 200 |

Os agentes Pesquisador, Analista, Auditor e
Comunicador tiveram sua execução registrada.

Embora o LLM tenha sido executado offline, a resposta
final foi extrativa.

Os tempos são observações individuais de perguntas
distintas e não constituem benchmark de desempenho.

## 7. Execução offline

Às 14h56 e às 14h59, o acesso ao GitHub apresentou
falha de resolução DNS e retorno HTTP 000.

Nesse intervalo, os logs registraram novas operações
de extração, conferência e consulta normativa.

A inferência offline ocorreu sem cache da resposta.

O relatório correspondente foi exportado às 15h00.

A indisponibilidade do GitHub é evidência do cenário
testado, não uma auditoria completa de isolamento
de rede.

## 8. Reinicialização offline

Teste realizado entre 15h05min16s e 15h05min28s.

Comando de inicialização:

    docker compose -p fatura-aberta-demo-s7 up -d --no-build --pull never --wait

Resultados:

- GitHub indisponível antes da inicialização.
- Imagens Docker locais reutilizadas.
- API e Web saudáveis.
- Endpoint /api/ready com status ok.
- GitHub indisponível após a inicialização.
- Duração total do procedimento: 12 segundos.

O teste não incluiu reinicialização do computador,
do Docker Desktop ou do serviço Ollama.

## 9. Ressalvas

- Ausência de explicação normativa direta.
- Trecho do art. 285 apresentado de forma incompleta.
- Recuperação de referências com pertinência limitada.
- Necessidade de melhorar a linguagem das respostas.
- Resposta final offline de natureza extrativa.

Recomenda-se encaminhamento às frentes F2 e F5.

A execução do modelo não garante a utilização do
texto gerado na resposta entregue ao usuário.

Foto e PDF digitalizado não foram testados nesta
rodada de validação.

## 10. Evidências

- [Relatório online](../assets/demo-s7/evidencias/relatorio-online.txt)
- [Relatório offline](../assets/demo-s7/evidencias/relatorio-offline.txt)
- [Logs online](../assets/demo-s7/evidencias/logs-api-online.txt)
- [Logs acumulados online e offline](../assets/demo-s7/evidencias/logs-api-offline.txt)
- [Reinicialização offline](../assets/demo-s7/evidencias/inicializacao-offline.txt)

O relatório online foi exportado antes da consulta
normativa das 14h52. A consulta está registrada
nos logs da API.

As cinco evidências foram comparadas com os
arquivos originais por meio do comando cmp,
sem diferenças identificadas.

Os logs revisados não apresentaram credenciais
ou dados pessoais de consumidores.


### Integridade das evidências

O manifesto [SHA256SUMS](../assets/demo-s7/evidencias/SHA256SUMS)
registra os hashes SHA-256 dos cinco arquivos de evidência.

Todos os arquivos passaram na verificação de integridade.


Para adequação à validação do Git, foram removidos exclusivamente espaços finais das linhas 6 a 19 de `inicializacao-offline.txt`. O arquivo original permanece preservado localmente. Nenhum registro operacional foi alterado.

SHA-256 do arquivo original: `80c19b976bc7ed11cfa52b7c17d42e3b0bcad6f28756cf75d65b7a85fc106542`.

Para reproduzir a verificação:

    cd docs/assets/demo-s7/evidencias
    shasum -a 256 -c SHA256SUMS

## 11. Planos de contingência

| Plano | Estratégia | Situação |
|---|---|---|
| A | Render | Aguardando confirmação da F6 |
| B | Docker e Ollama local | Validado no cenário testado |
| C | Vídeo local | Reprodução confirmada pela F1 |

O vídeo reproduzido pertence aos registros da S6.
A identificação exata do arquivo e sua adequação
aos slides ainda devem ser registradas.

## 12. Pendências

- [ ] Confirmação da publicação no Render.
- [ ] Definição do ambiente final da demonstração.
- [ ] Revisão normativa pela F2 e F5.
- [ ] Identificação do vídeo de contingência.
- [ ] Revisão dos slides.
- [ ] Realização de um ensaio completo.
- [ ] Registro do resultado do ensaio.

## 13. Conclusão

A release S7 apresentou viabilidade operacional
para a demonstração local no cenário testado.

Foram verificadas a extração do PDF, a conferência,
a inferência local sem cache, a exportação do
relatório e a reinicialização dos contêineres
durante a indisponibilidade externa observada.

As ressalvas sobre a resposta normativa permanecem.

A validação técnica não substitui o ensaio completo.

A issue #50 permanece em andamento.

## 14. Referências

- [Plano offline](plano-offline-s7.md)
- [Roteiro de apresentação](roteiro-apresentacao-s7.md)
- [Issue #50](https://github.com/grupo-8-residencia/Fatura-Aberta/issues/50)
- [PR #283](https://github.com/grupo-8-residencia/Fatura-Aberta/pull/283)
- [Release S7 — PR #286](https://github.com/grupo-8-residencia/Fatura-Aberta/pull/286)
