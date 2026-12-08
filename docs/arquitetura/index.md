# Arquitetura

## Visão geral

A arquitetura mínima combina um **pipeline determinístico** (extração, depois motor tarifário) com **quatro agentes** coordenados por um Orquestrador: o Pesquisador, que busca a norma vigente com citação; o Analista Normativo, que redige com o LLM; o Auditor, que confere cada afirmação; e o Comunicador, que adapta a resposta à persona. O LLM só redige; o veredito é do motor ([Sistema multiagentes](agentes.md)).

```mermaid
flowchart TB
    U[Usuário] -->|PDF, foto ou digitação| W[Interface web<br/>Next.js - F6]
    W -->|PDF: /api/extrair| E[Extração<br/>pypdf, Poppler, VLM ou OCR - F4]
    W -->|foto: /api/extrair-foto| E
    W -->|digitação| C
    E -->|campos lidos| C{Confirmação<br/>dos campos}
    C -->|/api/analisar| M[Motor de regras<br/>níveis A e B - F3]
    M -->|tabela ANEEL<br/>versionada| B[Achados nível B]
    M -->|achados| O[Orquestrador<br/>de agentes - F5]
    W -->|/api/perguntar| O
    O --> P[Pesquisador]
    P <-->|busca híbrida<br/>com vigência| RAG[(Banco vetorial<br/>IndiceHibrido - F2)]
    P --> AN[Analista Normativo]
    AN <-->|evidências e achado do motor<br/>para explicar a fatura| LOCAL[Ollama local]
    AN <-->|pergunta avulsa<br/>só trecho público e instruções fixas| REMOTO[OpenRouter opcional]
    AN --> AU[Auditor]
    AU -->|afirmações conferidas<br/>ou abstenção| CO[Comunicador]
    M --> R[Cartão de decisão<br/>5 categorias]
    B --> R
    CO --> R
    R --> W
    W -.->|requisição à API| LOG[Monitoramento por request-id]
    O -.->|etapas dos agentes e duração| LOG
    RAG -.->|recuperação| LOG
    AN -.->|chamada ao modelo ou falha| LOG
```

!!! info "Multimodal"
    PDF com texto, PDF digitalizado e foto da fatura. Em produção, o Tesseract em português lê a foto e o PDF digitalizado dentro do próprio serviço; localmente, um VLM pelo Ollama é opcional. Em qualquer caso, a pessoa confirma os campos antes da análise. O relatório da S5 registra 40 fotos sintéticas. O reteste de 02/12 também avaliou fotos reais de um lote privado de desenvolvimento. A homologação exige um lote independente e segue pendente na #41. [Relatório da S5](../avaliacao/relatorio-s5.md).

!!! info "Onde entra o LLM"
    O motor decide o resultado da conferência. Na jornada com fatura, o Analista pode explicar um achado com o Ollama local e as evidências recuperadas. Na pergunta avulsa, o OpenRouter opcional recebe apenas o trecho normativo público e instruções fixas. O Auditor confere o rascunho. Se o Auditor rejeitar o texto, o Pesquisador pode responder com os trechos recuperados. Se o Ollama estiver fora do ar, a pergunta devolve uma abstenção com origem `llm_indisponivel` e preserva a conferência do motor. Os testes de CI podem usar um cliente simulado.

## Pacotes

| Pasta | Frente | Papel |
|---|---|---|
| `packages/contratos` | todas | Modelos Pydantic compartilhados |
| `packages/rag` | F2 | Corpus normativo e busca com citação |
| `packages/motor` | F3 | Checagens determinísticas (níveis A e B) |
| `packages/extracao` | F4 | PDF e foto para `Fatura` |
| `packages/agentes` | F5 | Orquestrador, Pesquisador, Analista Normativo, Auditor e Comunicador |
| `apps/api` | F6 | API FastAPI |
| `apps/web` | F6 | Web app Next.js (interface) |
| `avaliacao` | F5 | Harness B1–B5 |

## Implantação

```mermaid
flowchart LR
    N[Navegador] -->|HTTPS| R
    subgraph R[Render, plano gratuito: um serviço Docker]
        W[Next.js<br/>interface] -->|/api, mesma origem| A[FastAPI<br/>porta interna]
        A --- T[Tesseract<br/>e Poppler]
        A --- D[(dados/normas<br/>dados/tarifas)]
    end
    A -.->|opcional: trecho público<br/>da norma| OR[OpenRouter<br/>perfil gratuito]
    GH[GitHub Actions<br/>CI verde] -->|release dev → main| R
```

A aplicação roda em um único contêiner (`infra/Dockerfile.render`) em [fatura-aberta.onrender.com](https://fatura-aberta.onrender.com/). A API escuta só dentro do contêiner e a interface a chama pela mesma origem. Nenhum dado da fatura sai do serviço: ao OpenRouter vai apenas um trecho público da norma. Passo a passo em [Deploy, observabilidade e carga](../operacao/deploy-observabilidade-carga.md); tecnologias e versões em [Stack tecnológica](stack.md).

## Princípios

1. **Determinístico primeiro.** O que dá para calcular com a própria fatura não passa por LLM.
2. **Citação ou abstenção.** Afirmação normativa sem citação com vigência não sai.
3. **Privacidade por construção.** O contrato `Fatura` nem tem campos para dados pessoais.

## Mais detalhes

- [Stack tecnológica](stack.md)
- [Contratos](contratos.md)
- [Agentes](agentes.md)
- [Decisões (ADRs)](decisoes/index.md)
