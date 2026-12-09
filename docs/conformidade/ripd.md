# RIPD simplificado

**Projeto:** Fatura Aberta
**Responsável:** F1 — Produto, Pesquisa e Conformidade (Sprint 1)
**Par de revisão:** Talita (`@TalitaaNunes`)
**Situação:** Aprovado com ressalvas como documento técnico preliminar (revisão técnico-documental de Sarah Gleice em 07/12/2026; aprovação por pares no PR #207 e no PR #261); validação jurídica formal e confirmações institucionais e técnicas pendentes.

> Este relatório apresenta os riscos relacionados ao tratamento de dados pessoais no Fatura Aberta e as medidas previstas para sua mitigação no âmbito do Challenge 2. Sua elaboração considera a arquitetura do projeto, a política de dados e as recomendações jurídico-regulatórias disponíveis. As questões que dependem de validação institucional, técnica ou jurídica permanecem identificadas neste documento. Este documento não substitui parecer jurídico formal nem comprova conformidade integral.

## 1. Descrição do tratamento

O Fatura Aberta é uma ferramenta desenvolvida para auxiliar consumidores residenciais na compreensão e conferência de suas contas de energia elétrica. O escopo inicial do MVP contempla faturas residenciais do grupo B1 da Neoenergia Brasília e busca identificar possíveis divergências aritméticas ou tarifárias, apresentar explicações acessíveis e orientar o consumidor sobre como solicitar esclarecimentos à distribuidora, sem transformar resultados em conclusões jurídicas.

As faturas podem conter dados pessoais, como nome do titular, endereço, número da instalação e CPF, além de informações sobre leituras, consumo em kWh, bandeiras tarifárias, impostos, itens de cobrança e valor total.

O contrato estruturado `Fatura` não possui campos destinados à identificação pessoal do consumidor. A arquitetura prevê que apenas as informações necessárias à conferência sejam encaminhadas aos componentes responsáveis pela análise.

Os titulares envolvidos no tratamento são os consumidores que eventualmente utilizarem a ferramenta e os voluntários que disponibilizaram faturas reais para as atividades de pesquisa e validação acadêmica.

### 1.1. Titular da fatura e envio por terceiros

Antes do tratamento, deverá ser verificado se a pessoa que disponibiliza a fatura é o próprio titular dos dados ou se possui autorização ou outra justificativa legítima para fazê-lo. Quando essa condição não puder ser confirmada, o documento não deverá ser utilizado para testes ou análise.

### 1.2. Níveis de evidência

A análise está organizada em três níveis de evidência:

- **Nível A:** verificar a coerência aritmética dos cálculos apresentados na fatura.
- **Nível B:** comparar as informações de cobrança com tarifas e referências oficiais da ANEEL.
- **Nível C:** quando não for possível confirmar uma cobrança ou houver atipicidade, orientar o consumidor sobre como solicitar esclarecimentos à distribuidora, utilizando linguagem baseada em evidências.

### 1.3. Coleta de faturas reais e pesquisa exploratória

Durante a preparação dos testes, a frente F1 realizou a coleta de 15 faturas reais, identificadas pelos códigos F001 a F015. Os documentos foram disponibilizados voluntariamente e permanecem organizados em ambiente privado, fora do repositório público. Em [coleta-faturas.md](../produto/coleta-faturas.md), a F1 registrou anteriormente a vinculação e a conferência documental de 15/15 termos de consentimento às respectivas faturas; essa etapa documental não se confunde com a verificação individual de titularidade ou autorização de terceiros (quem autorizou e para qual finalidade) nem com a validação jurídica da suficiência dos consentimentos, que permanecem pendentes de conferência contra os registros privados da F1 e de avaliação jurídica formal.

O formulário de consentimento registrou 22 respostas, enquanto a pesquisa com consumidores contabilizou 21 participantes. Esses quantitativos correspondem a instrumentos de coleta distintos e não se deve presumir que correspondem às mesmas pessoas.

Entre os 21 participantes da pesquisa, 17 informaram receber a conta de energia impressa e 12 relataram dificuldade para compreender como os valores são calculados. Esses resultados reforçam a necessidade de considerar diferentes formatos de entrada e apresentar explicações acessíveis sobre as cobranças.

As respostas aos formulários de pesquisa não substituem a autorização individual necessária para utilização das faturas reais recebidas para testes.

### 1.4. Bases legais e finalidade acadêmica

As bases legais serão avaliadas separadamente para cada finalidade e operação. Na etapa de pesquisa e validação acadêmica, deverá ser verificado se o tratamento se enquadra efetivamente na hipótese do art. 4º, II, "b", da Lei nº 13.709/2018 (LGPD), observada a aplicação dos arts. 7º e 11. A eventual disponibilização operacional da ferramenta ao público deverá possuir análise própria de finalidade, agentes de tratamento e base legal. O consentimento, quando adotado, deverá ser livre, informado, específico, demonstrável e passível de revogação, sem ser tratado como autorização genérica para finalidades distintas.

### 1.5. Controlador e operadores

A identificação do controlador deverá considerar a pessoa natural ou jurídica que efetivamente determina as finalidades e os elementos essenciais de cada operação de tratamento. A participação da UnB/FGA, da coordenação acadêmica e dos integrantes da equipe deverá ser esclarecida formalmente, inclusive quanto à existência de decisões institucionais sobre a coleta, o armazenamento, o acesso, o uso e o descarte das faturas. Até essa confirmação, a identificação do controlador permanece pendente.

Os fornecedores de infraestrutura e serviços eventualmente utilizados no ciclo do projeto — incluindo Google Drive (armazenamento privado da coleta de pesquisa), Render (hospedagem da aplicação), Ollama (execução local de modelos) e OpenRouter (consulta normativa/resumo sem envio intencional de dados pessoais identificáveis, quando habilitado) — deverão ser classificados conforme as atividades e decisões que efetivamente realizam em cada tratamento, e não apenas pelo nome do serviço contratado.

A identificação formal dos agentes de tratamento e a validação das bases legais por operação permanecem sujeitas à confirmação institucional e jurídica.

## 2. Fluxo dos dados

O fluxo de tratamento previsto na arquitetura do Fatura Aberta compreende as seguintes etapas:

1. **Entrada:** o usuário envia uma fatura em PDF ou imagem por meio da interface web, que encaminha a solicitação aos endpoints de extração e análise (`POST /extrair`, `POST /extrair-foto` e `POST /analisar`). Quando o remetente não for o próprio titular da fatura, aplica-se a condição de verificação de legitimidade ou autorização prevista na seção 1.1.

2. **Extração e remoção/mascaramento de identificadores:** o componente `fa_extracao` identifica os campos necessários à conferência. A função `anonimizar()` é destinada à remoção ou ao mascaramento de identificadores diretos (como nome, endereço, número da instalação, CPF, CNPJ e e-mail) antes do encaminhamento dos dados estruturados aos componentes de análise. Essa operação, isoladamente, não comprova anonimização nos termos do art. 12 da LGPD. Até que seja realizada avaliação específica de risco de reidentificação, os dados resultantes deverão ser tratados como potencialmente pessoais. Para imagens, a arquitetura prevê processamento local e higienização de instruções incorporadas ao documento. A conversão do resultado para o contrato `Fatura` ocorre após a confirmação do usuário, por meio de `confirmar()`.

3. **Análise:** os componentes `fa_motor` e `fa_rag` trabalham com as informações estruturadas no contrato `Fatura`. O motor realiza as verificações aritméticas e tarifárias de forma determinística e a busca normativa consulta as referências oficiais necessárias. Quando utilizado, o modelo de linguagem recebe os dados estruturados, conforme a arquitetura do projeto (execução local com Ollama ou camada configurada de resumo sobre dados estruturados/normas).

4. **Saída:** o sistema apresenta um cartão de decisão com o nível de evidência, a categoria de resultado, a descrição objetiva, o registro auditável e as referências normativas utilizadas, incluindo informações sobre sua vigência quando aplicável.

5. **Armazenamento e descarte técnico:** a arquitetura foi projetada para processamento efêmero e para evitar armazenamento permanente da fatura original pela API. O código contempla `Cache-Control: no-store` e métricas operacionais em memória. Esses elementos não são, isoladamente, comprovação de ausência de persistência em todas as camadas. A equipe deverá validar, por testes e inspeção dos ambientes, a existência de arquivos temporários, buffers, logs, filas, rastros de erro, backups, caches e retenção por serviços de infraestrutura. Até a conclusão dessa validação, a ausência de armazenamento permanente deverá ser descrita como objetivo de arquitetura, e não como garantia absoluta.

6. **Faturas reais utilizadas nos testes:** as 15 faturas recebidas pela F1 estão armazenadas em uma subpasta exclusiva no Google Drive, fora do repositório GitHub, destinadas exclusivamente às atividades de teste abrangidas pelas autorizações concedidas.

### 2.1. Revisão das permissões de acesso

Durante a revisão realizada pela F1 em 25/11/2026, identificou-se que a pasta principal do projeto no Google Drive possuía configuração de acesso geral por link, representando risco potencial de acesso indevido aos documentos armazenados.

Conforme confirmação registrada pela F1 em 25/11/2026, a subpasta destinada às 15 faturas reais foi configurada em modo restrito, com compartilhamento público por link desativado e acesso concedido exclusivamente aos integrantes autorizados da equipe.

A efetividade do controle deverá ser confirmada mediante verificação das permissões herdadas da pasta principal, da lista de usuários e grupos com acesso, dos links compartilhados, do histórico de compartilhamento e de teste de acesso por conta não autorizada. A revisão deverá ser documentada em ambiente privado, sem incluir links ou dados pessoais no repositório público.

A identificação desse risco não constitui, por si só, evidência de acesso indevido ou incidente de segurança.

### 2.2. Retenção e exclusão das faturas reais

As faturas reais serão utilizadas exclusivamente para as atividades de desenvolvimento e validação autorizadas.

Conforme decisão registrada em 18/11/2026, os documentos deverão ser excluídos ao término das atividades do Challenge 2, respeitando o prazo máximo futuro de **18/12/2026**. O descarte **não** deverá ser registrado como concluído antes de sua efetiva execução e comprovação.

O procedimento deverá abranger:

- Exclusão das faturas armazenadas no Google Drive.
- Exclusão definitiva dos arquivos correspondentes da lixeira do Google Drive.
- Exclusão das cópias locais utilizadas pelos integrantes da equipe e de eventuais cópias adicionais identificadas.
- Confirmação do descarte por todos os integrantes que possuírem cópias.
- Registro completo da execução pela F1 em ambiente privado, preservando nele evidências detalhadas, capturas de tela, registros de consentimento e confirmações individuais.
- Publicação na issue #3, somente após a execução efetiva, de síntese agregada da conclusão, sem dados pessoais, capturas detalhadas, documentos originais, links privados ou informações de acesso.

A eventual necessidade de retenção dos registros de consentimento deverá ser avaliada separadamente, considerando sua finalidade e as obrigações legais aplicáveis.

No repositório público, a política de dados permite apenas dados sintéticos ou dados submetidos a processo de anonimização previamente avaliado.

## 3. Riscos, medidas e resposta a incidentes

O tratamento de faturas reais exige cuidados específicos, considerando a possibilidade de identificação dos consumidores e a exposição de informações relacionadas ao consumo de energia elétrica.

Na matriz abaixo, os campos de **Probabilidade**, **Impacto**, **Risco inerente** e **Risco residual** permanecem marcados como *Pendente de avaliação formal pela equipe*, evitando classificações presumidas sem deliberação dos responsáveis.

| Risco e cenário | Probabilidade | Impacto | Risco inerente | Controles existentes (implementados × planejados) | Evidência | Risco residual | Responsável e prazo |
|---|---|---|---|---|---|---|---|
| Publicação acidental de faturas reais no repositório público GitHub | Pendente de avaliação | Pendente de avaliação | Pendente de avaliação | **Implementados:** proibição na política de dados, hook pre-commit, bloqueio de binários no CI, Gitleaks e revisão por pares. | `docs/conformidade/politica-de-dados.md`; CI `privacy-lgpd` e `gitleaks` | Pendente de avaliação | F6 / Todas as frentes · contínuo |
| Exposição de dados pessoais em logs, rastros de erro ou arquivos temporários | Pendente de avaliação | Pendente de avaliação | Pendente de avaliação | **Implementados:** testes de ausência de PII em log na API (`test_extrair_endurecido.py`), remoção/mascaramento de identificadores (`anonimizar()`) e `Cache-Control: no-store`. **Planejados:** inspeção de arquivos temporários, buffers, filas, backups e retenção em infraestrutura. | `apps/api/tests/test_extrair_endurecido.py`; checklist de ambiente pendente | Pendente de avaliação | F6 / F4 · antes de operação pública |
| Envio de dados pessoais a serviços externos ou provedores de infraestrutura | Pendente de avaliação | Pendente de avaliação | Pendente de avaliação | **Implementados:** execução local de modelos com Ollama (ADR-002); ausência de campos identificáveis no contrato `Fatura`. **Planejados:** validação técnica e contratual de cada provedor utilizado (Render, OpenRouter, Google Drive), inclusive eventual transferência internacional. | `packages/contratos/`; avaliação de provedores pendente | Pendente de avaliação | F5 / F6 / F1 · antes de operação pública |
| Encaminhamento de identificadores pessoais ao motor de cálculo | Pendente de avaliação | Pendente de avaliação | Pendente de avaliação | **Implementados:** contrato estruturado `Fatura` sem campos de nome/CPF/endereço/instalação (`extra="forbid"`) e `anonimizar()` para remoção/mascaramento de identificadores diretos. **Planejados:** avaliação de risco de reidentificação (art. 12 LGPD). | `packages/contratos/src/fa_contratos/`; avaliação de reidentificação pendente | Pendente de avaliação | F3 / F4 · S7 / pós-validação |
| Instruções maliciosas (prompt injection) inseridas em PDFs ou imagens | Pendente de avaliação | Pendente de avaliação | Pendente de avaliação | **Implementados:** higienização do texto extraído, detector unificado em `/analisar` e suíte de testes de injeção com VLM/LLM reais (35 casos). | `docs/seguranca/injecao-por-imagem.md`; PR #213, #214 e #215 | Pendente de avaliação | F5 / F6 · contínuo |
| Acesso indevido às 15 faturas reais armazenadas no Google Drive | Pendente de avaliação | Pendente de avaliação | Pendente de avaliação | **Implementados:** configuração restrita da subpasta registrada pela F1 em 25/11/2026. **Planejados:** verificação de permissões herdadas da pasta principal, links, histórico e teste de acesso com conta não autorizada em registro privado. | Registro F1 (PR #207 e #261); revalidação independente pendente | Pendente de avaliação | F1 · até 18/12/2026 |
| Utilização de fatura sem autorização individual ou enviada por terceiro sem legitimidade | Pendente de avaliação | Pendente de avaliação | Pendente de avaliação | **Implementados:** coleta voluntária com formulário de consentimento fora do Git; vinculação e conferência documental de 15/15 termos registradas em `coleta-faturas.md`. **Planejados:** verificação individual de titularidade/autorização de terceiros e finalidade nos registros privados da F1 e validação jurídica da suficiência dos consentimentos. | `docs/produto/coleta-faturas.md`; controle privado da F1 e validação jurídica pendentes | Pendente de avaliação | F1 · até 18/12/2026 |
| Permanência de cópias locais ou em lixeira após o término dos testes | Pendente de avaliação | Pendente de avaliação | Pendente de avaliação | **Planejados:** exclusão no Drive, esvaziamento da lixeira, remoção de cópias locais e eventuais cópias adicionais, confirmação pelos integrantes, arquivamento de evidências em ambiente privado e síntese agregada pública sem PII. | Registro privado futuro + síntese agregada na issue #3 | Pendente de avaliação | F1 / Todas as frentes · até 18/12/2026 |
| Orientação incorreta sobre cobranças ou conclusão jurídica indevida | Pendente de avaliação | Pendente de avaliação | Pendente de avaliação | **Implementados:** níveis A, B e C, cinco categorias de resultado, `RegistroAuditavel`, verificador RF-15 e diretrizes de fronteira jurídica. **Planejados:** revisão contínua de testes textuais e nível intermediário contextual do RF-15 (#195). | `docs/conformidade/fronteira-juridica.md`; PR #214, #217 e #237 | Pendente de avaliação | F1 / F3 / F5 · contínuo |

As medidas descritas distinguem controles implementados no código/documentação de controles planejados que ainda dependem de validação técnica, institucional ou operacional. Controles previstos não equivalem, automaticamente, a controles testados e eficazes.

### 3.1. Procedimento de resposta a incidentes de segurança

Em caso de suspeita ou ocorrência de incidente de segurança envolvendo dados pessoais (como exposição indevida no repositório, acesso não autorizado à pasta do Google Drive ou vazamento em logs), a equipe deverá observar o seguinte fluxo mínimo:

1. **Canal interno imediato:** comunicação imediata à liderança da Frente F1, ao Tech Lead e aos responsáveis pela infraestrutura (F6), além da notificação via `faturaaberta@gmail.com` e do procedimento de emergência previsto em `.github/SECURITY.md` (no caso de exposição em repositório Git).
2. **Coordenação da resposta:** a Frente F1 e o Tech Lead (até a confirmação formal do controlador e do encarregado/ponto focal institucional) atuam no recebimento, registro, classificação inicial e coordenação das ações.
3. **Contenção e preservação de evidências:** revogação imediata de acessos ou links, remoção segura (incluindo reescrita de histórico em caso de commit acidental, conforme `.github/SECURITY.md`), bloqueio do vetor de exposição e preservação de registros para apuração.
4. **Avaliação de risco e dano relevante:** apuração da natureza e categoria dos dados afetados, número de titulares envolvidos, volume, contexto, consequências potenciais e existência de risco ou dano relevante aos titulares.
5. **Comunicação à ANPD e aos titulares:** decisão fundamentada sobre a necessidade de comunicação, conforme o **art. 48 da LGPD** e a **Resolução CD/ANPD nº 15/2024**. Nem todo incidente exige comunicação obrigatória; quando o incidente puder acarretar risco ou dano relevante aos titulares, a regra geral da Resolução CD/ANPD nº 15/2024 estabelece o prazo de **3 dias úteis**, observada a disciplina específica aplicável a agentes de pequeno porte que preencham os requisitos regulamentares.
6. **Registro e lições aprendidas:** documentação privada do incidente, das decisões adotadas, das medidas corretivas implementadas e das lições aprendidas, sem expor dados pessoais em repositório público.

## 4. Direitos dos titulares

Os consumidores e voluntários envolvidos no projeto deverão receber informações claras sobre as finalidades do tratamento, as condições de utilização dos documentos e os canais disponíveis para exercício dos direitos previstos nos arts. 18 e 19 da LGPD.

Esses direitos incluem confirmação da existência de tratamento, acesso e correção de dados, eliminação nas hipóteses previstas em lei e revogação do consentimento, quando aplicável.

**Canal dos titulares:** `faturaaberta@gmail.com`.

A equipe adotará prazo interno de até **5 dias úteis** para retorno inicial às solicitações recebidas pelo canal de privacidade, sempre que possível. Esse prazo constitui **meta interna de atendimento** e **não substitui os prazos e procedimentos previstos na LGPD**, inclusive o **art. 19** (resposta em formato simplificado imediato ou declaração clara e completa em até 15 dias, observadas as condições legais), nem impede o atendimento imediato quando legalmente exigido.

### 4.1. Aviso de privacidade (versão preliminar — não publicar como versão final)

> **Nota de governança:** o texto abaixo constitui **rascunho preliminar** estruturado conforme os requisitos de transparência do art. 9º da LGPD. **Não deve ser publicado como versão final** antes da confirmação formal do controlador, das bases legais por finalidade, dos fornecedores de infraestrutura efetivamente utilizados, das validações de retenção e da confirmação operacional do canal de atendimento.

> **Aviso de Privacidade Preliminar — Fatura Aberta**
>
> **Controlador e canal de contato:** identificação formal do controlador pendente de confirmação institucional (UnB/FGA e coordenação acadêmica). Canal de atendimento para dúvidas e solicitações de privacidade: `faturaaberta@gmail.com`.
>
> **Finalidades (separadas por contexto):**
> - *Pesquisa e validação acadêmica:* desenvolvimento, calibração e teste do projeto acadêmico Fatura Aberta (Challenge 2), mediante documentação específica de participação.
> - *Eventual uso informativo da ferramenta:* auxiliar consumidores residenciais (Grupo B1 — Neoenergia Brasília) na compreensão e conferência aritmética/tarifária de suas contas de energia elétrica.
>
> **Categorias de dados tratados e minimização:** as faturas podem conter dados pessoais (nome, endereço, CPF, número da instalação) e dados de consumo/cobrança. Apenas as informações necessárias à conferência (consumo, leituras, tarifas, tributos, períodos e valores) são previstas para uso na análise; recomenda-se ao titular ocultar dados identificadores não necessários quando possível. Caso o envio seja feito por terceiro, exige-se autorização legítima do titular da fatura.
>
> **Bases legais por finalidade:** sujeitas a confirmação jurídica formal para cada operação (enquadramento acadêmico do art. 4º, II, "b" c/c arts. 7º e 11 da LGPD na etapa de pesquisa; análise específica de base legal e consentimento livre, informado, específico e revogável para eventual operação pública).
>
> **Fluxo, armazenamento, retenção e descarte:** a aplicação foi projetada com o objetivo arquitetural de processamento efêmero e ausência de armazenamento permanente da fatura original (validação técnica completa de temporários, logs, buffers, backups e infraestrutura pendente). Na etapa de pesquisa acadêmica, as faturas reais coletadas ficam em ambiente privado fora do repositório público, com exclusão definitiva prevista até **18/12/2026**.
>
> **Compartilhamentos e serviços de infraestrutura:** os modelos de análise têm execução local prevista (Ollama). A classificação e as garantias de serviços de infraestrutura ou apoio eventualmente utilizados (como Google Drive na etapa de pesquisa, Render na hospedagem e OpenRouter para consulta normativa/resumo, incluindo eventual transferência internacional) dependem de validação técnica e institucional antes de uso operacional amplo.
>
> **Direitos dos titulares e prazos:** o titular pode exercer os direitos previstos nos arts. 18 e 19 da LGPD (confirmação, acesso, correção, eliminação e revogação de consentimento, quando aplicável) pelo e-mail `faturaaberta@gmail.com`. A equipe adota meta interna de retorno inicial em até **5 dias úteis**, sem prejuízo dos prazos legais do art. 19 da LGPD (atendimento imediato em formato simplificado ou declaração completa em até 15 dias, conforme aplicável).
>
> **Limites da análise:** os resultados têm caráter exclusivamente informativo, possuem limitações técnicas e não constituem garantia de correção integral da fatura, conclusão jurídica ou substituição de avaliação técnica ou jurídica especializada.

### 4.2. Atendimento aos voluntários da coleta

Os voluntários que disponibilizaram faturas reais para os testes poderão solicitar informações sobre o tratamento de seus dados, revogar o consentimento ou requerer a eliminação dos documentos, observadas as condições legais aplicáveis.

As solicitações deverão ser encaminhadas ao e-mail `faturaaberta@gmail.com` e acompanhadas pela frente F1.

Quando aplicável, a exclusão deverá abranger o documento armazenado no Google Drive (incluindo esvaziamento da lixeira) e as eventuais cópias locais utilizadas pela equipe.

A conferência das autorizações, o atendimento das solicitações e os registros de exclusão deverão ser mantidos em ambiente privado, sem exposição de informações pessoais no GitHub.

## 5. Revisão, histórico e pendências

Este RIPD foi atualizado considerando a documentação técnica do Fatura Aberta, a política de dados, as recomendações jurídico-regulatórias, a auditoria interna de 02/12/2026 e a revisão técnico-documental realizada em 07/12/2026.

### 5.1. Histórico documental

- **13/11/2026:** revisão inicial do rascunho técnico do RIPD (PR #127 / #143).
- **18/11/2026:** registro das decisões preliminares da equipe (descarte máximo até 18/12/2026, canal de titulares) e recebimento do relatório técnico-regulatório de Sarah Gleice (issue #4).
- **25/11/2026:** registro da revisão das permissões da subpasta privada no Google Drive, identificação do canal `faturaaberta@gmail.com`, redação inicial do aviso de privacidade e aprovação em revisão por pares por Talita (`@TalitaaNunes`) no PR #207 (integrado à `dev` em 25/11/2026).
- **26/11/2026:** integração do registro da consulta informal e fronteira jurídica no PR #209 (`4a00b82`), cujo escopo não equivale à aprovação jurídica integral deste RIPD.
- **02/12/2026:** auditoria interna reabriu a issue #3 apontando pendências de situação do RIPD, validação jurídica específica e item pendente na política de dados.
- **04/12/2026 (integrado à `dev` em 07/12/2026):** regularização do item pendente na política de dados e harmonização da situação do RIPD no PR #261 (aprovado por `@TalitaaNunes` e `@pedrohpsantos`).
- **07/12/2026:** realizada revisão técnico-documental do RIPD simplificado por Sarah Gleice (*"RIPD Simplificado — O que ajustar, o que preservar e por quê"*), com veredito de **aprovado com ressalvas como documento técnico preliminar**. Foram incorporados ajustes na identificação dos agentes de tratamento, na separação das finalidades acadêmicas e operacionais, na descrição das bases legais, na verificação de titularidade em envios por terceiros, no uso da expressão `anonimizar()`, na transparência do aviso de privacidade preliminar e na distinção entre meta interna e prazos legais. Foram também detalhadas as validações técnicas pendentes, incluído o procedimento de resposta a incidentes (art. 48 LGPD / Res. CD/ANPD nº 15/2024) e estruturada a matriz de riscos verificável. As alterações não representam, por si só, comprovação de implementação integral dos controles nem validação jurídica formal concluída.

### 5.2. Pendências abertas para acompanhamento

Marcar um item como concluído somente após a respectiva evidência estar disponível:

- [ ] Confirmar formalmente quem é o controlador em cada finalidade de tratamento (esclarecendo o papel institucional da UnB/FGA e da coordenação acadêmica).
- [ ] Validar formalmente as bases legais por operação (pesquisa acadêmica vs. eventual operação pública) e documentar a decisão.
- [ ] Conferir e documentar em ambiente privado a autorização e legitimidade/titularidade individual de cada uma das 15 faturas reais (F001 a F015).
- [ ] Realizar avaliação específica de risco de reidentificação caso se pretenda classificar saídas de `anonimizar()` como anonimizadas (art. 12 LGPD).
- [ ] Validar tecnicamente arquivos temporários, logs, buffers, filas, rastros de erro, backups, caches e políticas de retenção/transferência internacional dos serviços de infraestrutura (Render, OpenRouter, Google Drive).
- [ ] Revalidar permissões herdadas da pasta principal, links, histórico e acesso por conta não autorizada na subpasta do Google Drive (com registro em ambiente privado).
- [ ] Preencher e aprovar em equipe as classificações de probabilidade, impacto, risco inerente e risco residual da matriz de riscos (seção 3).
- [ ] Revisar e aprovar a versão final do Aviso de Privacidade após confirmação dos dados institucionais, bases legais, fornecedores e canal operacional.
- [ ] Executar e comprovar o descarte definitivo das 15 faturas reais (Drive, lixeira, cópias locais e eventuais cópias adicionais) até **18/12/2026**, mantendo evidências detalhadas em ambiente privado e publicando somente síntese agregada sem PII na issue #3.

### 5.3. Referências normativas

- Lei nº 13.709/2018 (LGPD): arts. 4º, II, "b"; 5º; 6º; 7º; 9º; 11; 12; 18; 19; 37 a 39; 42; 46 a 49.
- Resolução CD/ANPD nº 15/2024: Regulamento de Comunicação de Incidente de Segurança.
- Guias e orientações da ANPD sobre agentes de tratamento, controlador, operador, direitos dos titulares e segurança da informação.

---

**Responsável:** F1 — Produto, Pesquisa e Conformidade
**Par de revisão:** Talita (`@TalitaaNunes`)
**Revisão técnico-documental:** Sarah Gleice (07/12/2026 — *aprovado com ressalvas como documento técnico preliminar*)
**Data da revisão anterior:** 13/11/2026
**Data das atualizações anteriores:** 25/11/2026 (PR #207) e 04/12/2026 (PR #261)
**Data desta atualização documental:** 07/12/2026
**Situação:** Aprovado com ressalvas como documento técnico preliminar (revisão técnico-documental de Sarah Gleice em 07/12/2026); validação jurídica formal e confirmações institucionais e técnicas pendentes.

Este documento apresenta uma avaliação preliminar dos riscos relacionados à proteção de dados pessoais e não substitui parecer jurídico formal, decisão institucional sobre os agentes de tratamento nem testes técnicos de segurança e privacidade.
