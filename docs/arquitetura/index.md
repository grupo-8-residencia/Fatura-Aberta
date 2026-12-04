# Arquitetura

## Visão geral

A arquitetura mínima combina um **pipeline determinístico** (extração, depois motor tarifário) com **quatro agentes** coordenados por um Orquestrador: o Pesquisador, que busca a norma vigente com citação; o Analista Normativo, que redige com o LLM; o Auditor, que confere cada afirmação; e o Comunicador, que adapta a resposta à persona. O LLM só redige; o veredito é do motor ([Sistema multiagentes](agentes.md)).

```mermaid
flowchart TB
    U[Usuário] -->|PDF, foto ou digitação| W[Interface web<br/>Next.js - F6]
    W -->|/api/extrair| E[Extração<br/>pypdf, Tesseract - F4]
    E -->|campos lidos| C{Confirmação<br/>dos campos}
    C -->|/api/analisar| M[Motor de regras<br/>níveis A e B - F3]
    M -->|tabela ANEEL<br/>versionada| B[Achados nível B]
    M -->|achados| O[Orquestrador<br/>de agentes - F5]
    W -->|/api/perguntar| O
    O --> P[Pesquisador]
    P <-->|busca híbrida<br/>com vigência| RAG[(Banco vetorial<br/>IndiceHibrido - F2)]
    P --> AN[Analista Normativo]
    AN <-->|só trecho público<br/>da norma| LLM[LLM<br/>OpenRouter, Ollama<br/>ou cliente falso]
    AN --> AU[Auditor]
    AU -->|afirmações conferidas<br/>ou abstenção| CO[Comunicador]
    M --> R[Cartão de decisão<br/>5 categorias]
    B --> R
    CO --> R
    R --> W
```

!!! info "Multimodal"
    PDF com texto, PDF digitalizado e foto da fatura. Em produção, o Tesseract em português lê a foto e o PDF digitalizado dentro do próprio serviço; localmente, um VLM pelo Ollama é opcional. Em qualquer caso, a pessoa confirma os campos antes da análise. A leitura de foto foi medida em 40 fotos sintéticas; fotos reais ainda não foram medidas (#41): ver [relatório da S5](../avaliacao/relatorio-s5.md).

!!! info "Onde entra o LLM"
    O veredito é sempre do motor. O LLM só redige a explicação a partir das citações recuperadas, e o Auditor confere cada afirmação antes de ela chegar à tela. Se o LLM falha, demora ou não está configurado, a resposta usa as citações extraídas do corpus e a tela avisa (#189).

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
