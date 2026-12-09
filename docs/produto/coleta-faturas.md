# Coleta e organização das faturas reais para testes

Como parte das atividades da frente F1 — Produto, Pesquisa e Conformidade, foi realizada a coleta de 15 faturas reais de energia elétrica, disponibilizadas por voluntários para apoiar os testes do projeto Fatura Aberta.

Para organizar essa etapa, foi disponibilizado um formulário de consentimento, no qual os participantes puderam registrar sua autorização para utilização das faturas. Também foi realizada uma pesquisa com consumidores (19 respostas na síntese detalhada abaixo; 21 respostas no total registrado no [RIPD simplificado](../conformidade/ripd.md)), que permitiu identificar dificuldades relacionadas à compreensão dos valores cobrados, ao consumo de energia e à conferência de possíveis divergências.

As 15 faturas recebidas foram organizadas em uma pasta no Google Drive destinada à equipe, fora do repositório GitHub. Essa separação foi adotada para evitar a exposição de informações pessoais presentes nos documentos, como nomes, endereços e números de instalação.

Também foi elaborada uma lista de controle com identificadores de F001 a F015, permitindo acompanhar as faturas recebidas, a situação dos consentimentos e as etapas de armazenamento e exclusão, sem divulgar dados pessoais dos participantes.

Na arquitetura implementada do produto, a interface web envia o PDF ou a foto para processamento no backend (`apps/api`: extração documental via `pypdf`, `pdftoppm`/Tesseract ou Ollama local, motor determinístico, busca normativa e agentes) e mantém os dados da conferência apenas durante a sessão do navegador, até limpeza ou fechamento da aba. No perfil local (Docker Compose ou execução nativa), os modelos podem rodar localmente com Ollama; no ambiente publicado (Render), a extração de imagens utiliza Tesseract local ao contêiner, enquanto o OpenRouter opcional recebe apenas trechos públicos do corpus normativo para perguntas ou resumos (sem envio de faturas). O requisito RNF-01 e o objetivo arquitetural de retenção zero contam com controles implementados no código (`Cache-Control: no-store`, contrato `Fatura` sem identificadores pessoais, `anonimizar()` para remoção/mascaramento de identificadores diretos, silenciamento de logs do `pypdf` e testes automatizados de ausência de gravação em disco para extração de PDF sintético e para leitura de foto com extrator simulado — não abrangendo ainda testes de gravação/log com motores OCR/VLM reais), mas não configuram prova absoluta de ausência de persistência em todas as camadas, permanecendo pendentes as validações técnicas com OCR/VLM reais, buffers, logs de infraestrutura, caches e provedores descritas no [RIPD simplificado](../conformidade/ripd.md). As faturas reais coletadas nesta etapa serão utilizadas exclusivamente para testes e deverão ser excluídas até **18/12/2026**. No repositório público, entram apenas faturas sintéticas ou dados submetidos a processo de anonimização previamente avaliado.

A coleta das 15 faturas e sua organização no Google Drive foram concluídas, e a F1 registrou anteriormente a vinculação e a conferência documental de 15/15 termos de consentimento às respectivas faturas. Em alinhamento ao [RIPD simplificado](../conformidade/ripd.md), essas etapas documentais são diferenciadas da verificação individual de titularidade ou autorização de terceiros (quem autorizou e para qual finalidade) e da validação jurídica da suficiência dos consentimentos, que permanecem pendentes de conferência nos registros privados e de avaliação jurídica formal. Quanto ao Google Drive, a subpasta das faturas foi configurada em modo restrito em 25/11/2026, permanecendo pendentes a revalidação de permissões herdadas, links, histórico e acesso por conta não autorizada em ambiente privado, além do registro do formato de cada fatura. A exclusão definitiva dos arquivos está prevista até **18/12/2026**.

Esse trabalho contribui para a preparação dos testes com documentos reais e para a organização das evidências do projeto, considerando os cuidados necessários com a privacidade dos voluntários.

## Controle compartilhável de faturas (sem dados pessoais)

> Os arquivos originais e os termos de consentimento permanecem em pasta privada no Google Drive, fora do repositório.

| Código | Fatura recebida | No Drive privado | Consentimento vinculado | Termo conferido | Titularidade / terceiros e validação jurídica | Acesso restrito | Exclusão confirmada | Observações (sem dados pessoais) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| F001 a F015 | Sim (15/15) | Sim (15/15) | Sim (15/15 — registro F1) | Sim (15/15 — registro F1) | Pendente (verificação privada de titularidade/terceiros e validação jurídica) | Subpasta restrita em 25/11/2026; revalidação de herança/histórico pendente | Não (prazo máximo: 18/12/2026) | — |

Os identificadores vão de F001 a F015. Os registros históricos de vinculação e conferência documental (15/15) permanecem sujeitos à consulta das evidências privadas da F1 (termos assinados/formulário, identificação do remetente vs. titular na fatura e finalidade declarada) antes de qualquer alteração de status das verificações complementares.

**Pendências da F1:**

- [x] Vincular individualmente os termos de consentimento às faturas F001 a F015 (registro histórico F1).
- [x] Conferir documentalmente os 15 termos de consentimento coletados (registro histórico F1; não substitui verificação de titularidade/terceiros nem validação jurídica).
- [ ] Verificar e documentar em ambiente privado a titularidade ou autorização de terceiros e a finalidade específica autorizada para cada fatura (F001 a F015), consultando os termos e arquivos no Drive privado (RIPD § 1.1, § 1.3 e § 5.2).
- [ ] Obter validação jurídica sobre a suficiência dos consentimentos coletados para cada finalidade de tratamento.
- [x] Configurar a subpasta das 15 faturas reais no Google Drive em modo restrito, com compartilhamento público por link desativado (registro F1 de 25/11/2026).
- [ ] Revalidar em ambiente privado as permissões herdadas da pasta principal, a lista de usuários/grupos, os links compartilhados, o histórico de compartilhamento e o acesso por conta não autorizada (RIPD § 2.1 e [política de dados](../conformidade/politica-de-dados.md)).
- [x] Definir a data limite para a exclusão definitiva das faturas reais: **18/12/2026** (encerramento do semestre), abrangendo Google Drive, lixeira, cópias locais, confirmação dos integrantes e eventuais cópias adicionais identificadas; após a execução efetiva, as evidências detalhadas, capturas de tela, registros de consentimento e confirmações nominais permanecem em ambiente privado, publicando-se na issue #3 somente uma síntese agregada sem dados pessoais, links privados ou informações de acesso.
- [ ] TODO (F1): registrar o formato de cada fatura (PDF com texto selecionável, foto ou digitalização), sem dados pessoais.

## Lote para homologação do OCR

Selecione no Drive privado as faturas da **Neoenergia Brasília, grupo B1 residencial**,
do layout vigente a partir de maio de 2026, com termo vinculado a cada fatura. Para o
gate de foto, priorize a primeira página inteira e legível, com diversidade de meses,
aparelhos e condições de captura. Use `faturas-reais/fotos/` para JPEG, PNG e WEBP e
`faturas-reais/pdfs/` para PDFs originais. Ambas ficam fora do Git e do contexto Docker.
Nomeie as fotos com códigos neutros, como `F001-01.jpg`. Coloque o manifesto e o
gabarito em `faturas-reais/avaliacao/`, mantendo no controle privado o vínculo com
o termo. Evite nomes de titulares e links de compartilhamento nos arquivos públicos.

Repita a captura de uma mesma fatura em condições distintas quando necessário para
completar o lote, conservando o mesmo código de fatura. Documente o número de faturas
distintas e separe por fatura os grupos de desenvolvimento e validação. O relatório
publica somente agregados. [Protocolo e comando local](../avaliacao/acuracia-fotos.md#como-rodar-local-fora-do-git)

## Pesquisa de consumidores: síntese agregada

> Pesquisa anônima. Ela não substitui nem comprova o termo de consentimento individual para uso das faturas.
> Os números detalhados abaixo referem-se ao corte de **19 respostas**; no [RIPD simplificado](../conformidade/ripd.md) já constam **21 respostas** (17 com conta impressa e 12 relatando dificuldade para compreender o cálculo). **TODO (F1):** atualizar a tabela abaixo com o detalhamento completo das 21 respostas.

| Indicador | Resultado |
| :--- | :---: |
| Questionários informados | 19 |
| Distrito Federal | 14 |
| Entorno do DF | 5 |
| Recebem conta impressa | 15 |
| Recebem PDF por e-mail ou app | 1 |
| Consultam app ou site | 3 |
| Usariam o aplicativo: sim | 16 |
| Usariam o aplicativo: não | 2 |
| Usariam o aplicativo: talvez | 1 |

Com 19 respostas não é possível generalizar. Ainda assim, 15 dos 19 respondentes recebem a conta impressa, o que sugere que a leitura de foto pode pesar mais do que a de PDF.
