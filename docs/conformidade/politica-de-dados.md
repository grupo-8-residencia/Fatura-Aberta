# Política de dados

## Regra central

**Fatura real nunca entra no Git.** Uma fatura tem nome, endereço e número da instalação. No repositório só entram faturas **sintéticas** ou submetidas a **processo de anonimização previamente avaliado**.

## O que pode e o que não pode

| Item | No repositório? |
|---|---|
| Fatura real (PDF, foto, texto) | **Não** |
| Notas brutas de entrevista | **Não** |
| Termos de consentimento | **Não** |
| Fatura sintética gerada pelo projeto | Sim, em `dados/benchmark/sinteticas/` |
| Síntese anonimizada de entrevistas | Sim, em `docs/` |
| Capturas de tela da documentação | Sim, em `docs/assets/` |
| Capturas de instalação da PWA | Apenas os dois arquivos do manifesto em `apps/web/public/pwa/`, produzidos com o exemplo fictício |
| Segredos, tokens e `.env` | **Não** (use `.env.example`) |

## Barreiras automáticas

1. **Hook de pre-commit** bloqueia PDF e imagens (`.pdf`, `.jpg`, `.jpeg`, `.png`, `.heic`, `.heif`, `.webp`, `.bmp`, `.tif`, `.tiff`, `.gif`) fora de `docs/assets/` e de `dados/benchmark/sinteticas/`.
2. **O CI repete essa checagem** em todo PR e em todo push (vale mesmo para quem não instalou o hook ou usou `--no-verify`). O **gitleaks** também roda no pre-commit e em todo PR.
3. **`.gitignore`** ignora `.env`, `.heic` e pastas de notas brutas.
4. **Revisão:** todo PR é conferido pelo par de revisão, com atenção a arquivos de dados.

!!! danger "Se uma fatura real for commitada"
    Avise o Tech Lead imediatamente. Apagar o arquivo em um novo commit não remove o histórico: é preciso reescrever o histórico e avisar quem já clonou. Como o repositório é público, trate como vazamento. O procedimento detalhado está em `.github/SECURITY.md`.

## Onde ficam as faturas reais

As 15 faturas reais coletadas para as atividades de desenvolvimento e validação do projeto permanecem em uma subpasta privada do Google Drive, fora do Git, com acesso restrito aos integrantes autorizados.

### Revisão das permissões de acesso

Em 25/11/2026, a F1 realizou a revisão das permissões de compartilhamento dos documentos coletados.

Durante essa revisão, identificou-se que a pasta principal do projeto possuía configuração de acesso geral por link.

Conforme registro da F1 no RIPD e revisão por pares realizada por Talita no PR #207, a subpasta destinada às 15 faturas reais foi configurada em modo restrito, com compartilhamento público por link desativado e acesso concedido exclusivamente aos integrantes autorizados.

Esse registro refere-se à subpasta das faturas reais e não constitui confirmação da regularização das permissões da pasta principal. A efetividade do controle deverá ser revalidada mediante verificação das permissões herdadas, da lista de usuários/grupos, dos links compartilhados, do histórico e de teste de acesso por conta não autorizada, com registro em ambiente privado.

A relação dos integrantes autorizados e os registros detalhados das permissões deverão permanecer no controle privado da equipe, sem divulgação de dados pessoais ou links de acesso no repositório.

As permissões deverão ser reavaliadas quando houver alterações nos compartilhamentos ou nos integrantes autorizados.

### Retenção e descarte

O armazenamento temporário das faturas reais destinadas à pesquisa não se confunde com a política de retenção zero da aplicação, estabelecida no RNF-01.

As faturas reais armazenadas no Google Drive (incluindo esvaziamento da lixeira), as respectivas cópias locais e eventuais cópias adicionais identificadas deverão ser excluídas ao término das atividades do Challenge 2, mediante confirmação dos integrantes e dentro do prazo máximo futuro de 18/12/2026.

Após a execução efetiva, as evidências detalhadas, capturas de tela, registros de consentimento e confirmações individuais deverão permanecer em ambiente privado, publicando-se na issue #3 somente uma síntese agregada, sem dados pessoais, links privados ou informações de acesso.

As informações sobre base legal, agentes de tratamento, procedimentos de exclusão, resposta a incidentes e canal dos titulares estão documentadas no [RIPD simplificado](ripd.md), observadas as pendências institucionais, técnicas e de validação jurídica formal nele registradas.
