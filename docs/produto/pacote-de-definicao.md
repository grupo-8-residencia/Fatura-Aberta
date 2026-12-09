# Fatura Aberta — Especificação de Produto (PRD) e Arquitetura Técnica (RFC)

**Big Idea “Qualidade de Vida” · Residência Tecnológica em IA (UnB) · Grupo 8**

*Especificação técnica de arquitetura e produto para a plataforma Fatura Aberta, detalhando requisitos de engenharia, premissas operacionais, limites de escopo e métricas estatísticas rigorosas de desempenho.*

--8<-- "docs/produto/definicao/cenario.md"

--8<-- "docs/produto/definicao/problema.md"

--8<-- "docs/produto/definicao/stakeholders.md"

--8<-- "docs/produto/definicao/personas.md"

--8<-- "docs/produto/definicao/requisitos-funcionais.md"

--8<-- "docs/produto/definicao/requisitos-nao-funcionais.md"

--8<-- "docs/produto/definicao/riscos.md"

--8<-- "docs/produto/definicao/premissas.md"

--8<-- "docs/produto/definicao/metricas.md"

--8<-- "docs/produto/definicao/guiding-questions.md"

--8<-- "docs/produto/definicao/essential-question.md"

## 11. Atualização de implementação em 2 de dezembro de 2026

O serviço público opera no Render Free. O perfil de publicação reúne interface, API, Tesseract em
português e Poppler em uma instância. A aplicação recebe PDF com texto, PDF digitalizado e foto.
A interface apresenta os campos extraídos, sinaliza os dados pendentes e pede confirmação ou
correção antes das checagens. [Aplicação](https://fatura-aberta.onrender.com/) e
[documentação da publicação](../operacao/deploy-observabilidade-carga.md#publicacao-no-render-free-com-ocr).

| Verificação | Resultado observado | Condição da medição |
| --- | --- | --- |
| Testes Python (pytest) e Vitest | 644 e 26 testes aprovados, respectivamente | Suítes locais da versão integrada |
| Testes Playwright | 10 testes aprovados | Chromium e WebKit contra o serviço público |
| Memória do OCR | Pico de 142 MiB no contêiner | Teste local com limite de 0,1 CPU e 512 MiB |
| LCP móvel | De 2,07 s para 0,97 s | Uma execução do Lighthouse por versão |

As verificações dos três formatos usaram exemplos sintéticos. A medição de acurácia em faturas reais
autorizadas continua pendente. As metas de extração por campo e de latência p95 seguem como critérios
de avaliação. [Protocolo de acurácia](../avaliacao/acuracia-fotos.md) e
[condições das medições](../operacao/deploy-observabilidade-carga.md#publicacao-no-render-free-com-ocr).

O motor determinístico faz a conferência e o RAG extrativo fundamenta as respostas normativas em
fontes vigentes. A integração opcional com o OpenRouter pode redigir um resumo a partir de um
trecho público do corpus em perguntas sem fatura. No reteste de 02/12, após o ajuste de tokens,
as três consultas sintéticas responderam com um resumo aprovado pelo Auditor e uma citação cada.
O painel confirmou três gerações a US$ 0,00 no total. A mediana de ponta a ponta foi de 1,86 s.
As medidas de RAG e LLM permanecem documentadas com as amostras e condições das rodadas históricas.
[Arquitetura e ensaio do RAG](../arquitetura/rag.md) e
[relatório da S3](../avaliacao/relatorio-s3-final.md).

### Homologação exploratória com faturas reais

Em 02/12/2026, o lote recebido produziu até nove fotos candidatas ao recorte Neoenergia
Brasília B1, depois de excluir contas de outra distribuidora, uma fatura B3 e uma captura
de tela. A revisão do Tesseract elevou de 1/9 para 5/9 as fotos com pelo menos um campo-chave
preenchido. A transcrição visual conferiu mês em 1/7 e total em 0/7 após a revisão.
O PDF com texto extraiu seis campos-chave e cinco itens. A leitura completa das
fotos e a homologação formal continuam abertas. Mesmo com nove elegíveis, faltam pelo
menos 31 fotos e a confirmação do vínculo de consentimento no controle privado.
O Ollama local acertou mês em 5/7 e total em 4/7, com mediana de 42,25 s nas nove
tentativas do lote. O perfil do Render Free continua com Tesseract.
[Medições do lote real](../avaliacao/relatorio-s5.md#homologacao-com-faturas-reais-em-02122026).

Na rechecagem, a pasta de novas fotos estava vazia. O OCR reproduziu o resultado
exploratório nas nove fotos disponíveis, incluindo 5/9 com algum campo-chave e
0/9 com leitura completa. PDF com texto, PDF digitalizado e foto sintéticos
passaram na API pública do Render Free. [Detalhes da rechecagem](../avaliacao/relatorio-s5.md#rechecagem-do-lote-disponivel-e-do-render-free)

O reenvio trouxe 16 arquivos idênticos ao lote anterior. O responsável os reservou
para treinamento e desenvolvimento. A homologação do OCR permanece aberta e
requer um conjunto de validação separado, com 40 fotos avaliáveis e pelo menos
90% em cada campo-chave. Os arquivos ficaram na pasta privada local, excluída do
Git e do contexto de build. [Classificação do lote](../avaliacao/relatorio-s5.md#reenvio-e-classificacao-do-lote)
