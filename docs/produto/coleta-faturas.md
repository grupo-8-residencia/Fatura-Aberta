# Coleta e organização das faturas reais para testes

Como parte das atividades da frente F1 — Produto, Pesquisa e Conformidade, foi realizada a coleta de 15 faturas reais de energia elétrica, disponibilizadas por voluntários para apoiar os testes do projeto Fatura Aberta.

Para organizar essa etapa, foi disponibilizado um formulário de consentimento, no qual os participantes puderam registrar sua autorização para utilização das faturas. Também foi realizada uma pesquisa com consumidores (19 respostas na síntese detalhada abaixo; 21 respostas no total registrado no [RIPD simplificado](../conformidade/ripd.md)), que permitiu identificar dificuldades relacionadas à compreensão dos valores cobrados, ao consumo de energia e à conferência de possíveis divergências.

As 15 faturas recebidas foram organizadas em uma pasta no Google Drive destinada à equipe, fora do repositório GitHub. Essa separação foi adotada para evitar a exposição de informações pessoais presentes nos documentos, como nomes, endereços e números de instalação.

Também foi elaborada uma lista de controle com identificadores de F001 a F015, permitindo acompanhar as faturas recebidas, a situação dos consentimentos e as etapas de armazenamento e exclusão, sem divulgar dados pessoais dos participantes.

O projeto prevê que a análise das faturas no produto seja realizada no dispositivo do usuário, mantendo apenas os resultados das verificações. As faturas reais coletadas nesta etapa serão utilizadas exclusivamente para testes e deverão ser excluídas ao término do Challenge, conforme o prazo definido pela equipe. No repositório público, serão utilizados apenas documentos sintéticos ou devidamente anonimizados.

A coleta das 15 faturas e sua organização no Google Drive foram concluídas, e a F1 concluiu a conferência dos termos e a vinculação individual de cada consentimento à respectiva fatura (registrado no [RIPD simplificado](../conformidade/ripd.md)). A exclusão dos arquivos está prevista para 18/12/2026. Permanecem pendentes a revisão formal das permissões de acesso à pasta e o registro do formato de cada fatura.

Esse trabalho contribui para a preparação dos testes com documentos reais e para a organização das evidências do projeto, considerando os cuidados necessários com a privacidade dos voluntários.

## Controle compartilhável de faturas (sem dados pessoais)

> Os arquivos originais e os termos de consentimento permanecem em pasta privada no Google Drive, fora do repositório.

| Código | Fatura recebida | No Drive privado | Consentimento vinculado | Termo conferido | Acesso restrito | Exclusão confirmada | Observações (sem dados pessoais) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| F001 a F015 | Sim (15/15) | Sim (15/15) | Sim (15/15) | Sim (15/15) | A verificar (revisão formal pendente) | Não (prazo: 18/12/2026) | — |

Os identificadores vão de F001 a F015. A situação é a mesma para as 15 faturas.

**Pendências da F1:**

- [x] Vincular individualmente os termos de consentimento às faturas F001 a F015.
- [ ] TODO (F1): confirmar e registrar a revisão formal das permissões de acesso à pasta do Google Drive.
- [x] Definir a data limite para a exclusão definitiva das faturas reais: **18/12/2026** (encerramento do semestre), no Drive e nas cópias locais, comprovada por registro de exclusão da F1 com evidência da lixeira esvaziada anexada na issue #3.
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
