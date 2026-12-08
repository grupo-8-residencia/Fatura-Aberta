# Interface web do Fatura Aberta: refatoração para acessibilidade e manutenção

Este arquivo orienta o Claude (e quem mais trabalhar em `apps/web`) na refatoração da interface.
São dois objetivos, nesta ordem de prioridade:

1. **Quem usa** consegue conferir a fatura sem ajuda: WCAG 2.2 nível AA e as heurísticas de IHC abaixo.
2. **Quem mantém** consegue mudar uma tela sem ler 2 mil linhas: arquivos pequenos, estado previsível,
   estilos por componente.

## Antes de começar

- O Next.js desta pasta (16.x) tem APIs diferentes das versões conhecidas. Antes de usar qualquer API do
  Next, leia o guia correspondente em `node_modules/next/dist/docs/` e respeite os avisos de
  depreciação.
- **Calendário:** o congelamento de código da S7 é em 09/12/2026 e a entrega é em 11/12/2026. Até a
  entrega, só entram correções pequenas de acessibilidade, uma por PR. A quebra de arquivos (Fase 1 em
  diante) começa depois da entrega, salvo decisão da equipe registrada em issue.
- Confira os PRs abertos em `apps/web` (`gh pr list --state open`) antes de mexer num arquivo. Uma
  refatoração em `FaturaAberta.tsx` conflita com qualquer PR de front aberto: combine a ordem com a
  equipe.

## Regras do produto que a refatoração não pode quebrar

- **Confirmação antes da conta:** a pessoa revisa os campos lidos antes de qualquer conferência. Nenhum
  atalho pula essa etapa.
- **Linguagem (RF-15):** nunca "ilegal", "indevido", "abusivo", "você tem direito a", estimativa de valor
  a receber ou sugestão de ação judicial. O texto diz que o valor **confere**, **difere** ou que há
  **dados insuficientes**, e encaminha para a distribuidora, o Procon-DF ou a Defensoria Pública.
  Não reescreva textos de resultado por conta própria: eles vêm da API ou de `lib/textos.ts` e foram revisados.
- **Níveis de evidência A, B e C** e as 5 categorias aparecem em todo cartão, com texto (não só cor).
- **Dados:** só fatura e foto sintéticas em testes, capturas e exemplos. Fatura real nunca entra no Git,
  nem em print de PR.
- **Contratos:** os tipos de `app/lib/api.ts` espelham `packages/contratos`. A refatoração não muda
  formato de requisição nem de resposta.

## Onde estamos (refatoração do #259)

A quebra em arquivos já foi feita. `FaturaAberta.tsx` só monta o layout e escolhe a tela. Nenhum
componente passa de 250 linhas. O formato das requisições e das respostas não mudou.

```
app/
  globals.css               # só importa app/estilos/*.css, nesta ordem (a ordem é a cascata)
  estilos/
    tokens.css              # cores dos dois temas (claro, escuro e o do sistema), do Faísca e raios dos cantos
    base.css                # reset, tipografia, foco, .sr-only, forced-colors, movimento reduzido
    controles.css           # botões, campos, selos
    layout.css              # cabeçalho, navegação, grade, aviso offline
    fatura.css              # etapas 1 e 2, formulário, resumo de erros
    conferencia.css         # cartões, filtros, resposta, menu de ações
    comum.css               # gaveta, modal, onboarding, instalação
    faisca.css              # ilustração do Faísca (Sistema Visual do Figma)
  estado/
    conferencia.ts          # reducer: editando → conferindo → pronto | erro (com teste)
    useConferencia.ts       # chamadas à API, cancelamento e o reducer
    preferencias.ts         # online, tema e onboarding (localStorage)
  lib/
    api.ts                  # chamadas HTTP e tipos (espelham packages/contratos)
    validacao.ts, filtros.ts, campos.ts, textos.ts, resposta.ts   # funções puras, com teste
  components/
    FaturaAberta.tsx        # layout e escolha da tela
    telas/                  # TelaConferencia, TelaHistorico, TelaAjuda, ColunaResumo
    fatura/                 # EtapaEntrada, FormularioConfirmacao, Campo, EnvioArquivo, ResumoDosErros
    conferencia/            # CartaoDecisao, BuscaEFiltros, RespostaPergunta, ResumoDaFatura, ações
    comum/                  # Cabecalho, Dialogos (Gaveta, Modal), Onboarding, Guia, Faisca, ui.tsx
```

**Onde mexer:** cor nova vai só em `tokens.css`, nos três blocos de tema. O estilo de um componente
fica no arquivo de `estilos/` da sua área. Texto legal ou de resultado fica em `lib/textos.ts` e
não se reescreve sem revisão.

**Limites:** componente com até 250 linhas, uma responsabilidade por arquivo e no máximo 5 `useState`
por componente (passou disso, vira reducer). Funções puras ficam em `lib/` com teste em Vitest.

## Como refatorar: fases, uma por PR

Nunca misture mudança de comportamento com mudança de estrutura no mesmo PR. Numa refatoração, a tela
fica idêntica: mesmo HTML acessível, mesmos textos e mesmos testes passando.

0. **Linha de base.** Rode todas as checagens (abaixo) e guarde capturas em 360, 768 e 1280 px nos dois
   temas. Elas são a referência do "antes".
1. **Funções puras.** Mover `validar`, as regex, `passaFiltro`, `textoBusca`, `pedeAtencao`,
   `mensagemFalha` e a formatação para `lib/`, com testes.
2. **Componentes comuns.** Extrair `Gaveta`, `Modal`, `Onboarding` e `useFocoPreso` para `comum/`.
3. **Telas.** Extrair uma tela por PR, começando por Ajuda (a menor) e terminando em Conferência.
4. **Estado.** Trocar os `useState` da conferência por um reducer com as etapas explícitas.
5. **CSS.** Separar `tokens.css` e `base.css`, depois mover o estilo de cada componente para junto dele.
   Apagar as regras que ficarem sem uso.
6. **Acessibilidade e usabilidade.** Só depois da estrutura estável, um problema por PR, com a
   checagem que prova a correção.

Os textos visíveis são usados como seletores nos testes Playwright. Se um texto mudar, atualize o teste
no mesmo PR.

## WCAG 2.2 AA: o que conferir nesta interface

| Critério | O que exigir aqui |
|---|---|
| 1.3.1 Informação e relações | Um `h1` por tela, títulos sem pular nível, `label` ligado a cada campo, grupos com `fieldset` e `legend` |
| 1.4.1 Uso de cor | Resultado (confere, difere, insuficiente) sempre com texto e ícone, nunca só cor |
| 1.4.3 e 1.4.11 Contraste | Texto ≥ 4,5:1 e bordas, ícones e foco ≥ 3:1, **nos dois temas**. Mudou um token, meça de novo |
| 1.4.4 e 1.4.10 Zoom e reflow | Funciona a 200% e a 320 px de largura sem rolagem horizontal (o painel do #277 vazava entre 360 e 480 px) |
| 1.4.12 Espaçamento de texto | Nada corta quando a pessoa aumenta o espaço entre linhas e letras |
| 1.4.13 Conteúdo em hover ou foco | Dicas e menus fecham com Esc e não somem quando o ponteiro passa sobre eles |
| 2.1.1 e 2.1.2 Teclado | Tudo funciona só com teclado. Diálogos prendem o foco e fecham com Esc |
| 2.4.3 Ordem do foco | Segue a ordem visual. Ao abrir um diálogo, o foco vai para ele. Ao fechar, volta ao botão que o abriu |
| 2.4.7 e 2.4.11 Foco visível e não encoberto | O contorno de foco aparece sempre e não fica atrás do cabeçalho fixo nem da coluna de resumo |
| 2.5.8 Tamanho do alvo | Alvos de pelo menos 24 × 24 px (o projeto prefere 44 × 44 px no celular) |
| 3.3.1 e 3.3.3 Erros | O erro fica junto do campo, ligado por `aria-describedby`, e diz como corrigir ("Use vírgula para centavos: 130,40") |
| 3.3.2 Rótulos | Todo campo tem rótulo visível e exemplo de formato |
| 3.3.7 Entrada redundante | Não pedir de novo o que já foi lido do PDF ou da foto |
| 4.1.2 Nome, função e valor | Controles nativos primeiro. ARIA só quando não existe elemento nativo |
| 4.1.3 Mensagens de status | Carregando, concluído e erro anunciados com `role="status"` ou `role="alert"`, sem mover o foco |

Além do AA: respeitar `prefers-reduced-motion` e não usar avisos que somem sozinhos com informação
necessária.

**Padrões de código:**

- `<button>` para ação e `<a>` para navegação. Nunca `div` com `onClick`.
- `<details>` para conteúdo recolhível.
- `tabIndex` só `0` ou `-1`, nunca positivo.
- Ícone decorativo com `aria-hidden="true"`. Ícone sozinho num botão precisa de `aria-label`.

## IHC: heurísticas aplicadas a esta interface

| Heurística | Como aparece aqui |
|---|---|
| Visibilidade do estado | Indicador de etapa (Enviar, Confirmar, Conferir, Perguntar) sempre visível, com a etapa atual marcada |
| Linguagem do mundo real | Palavras da conta de luz: "consumo", "leitura", "tarifa", "bandeira". Termos técnicos ("nível B", "RAG") vêm com explicação curta |
| Controle e liberdade | Voltar para corrigir um campo sem perder o resto. "Limpar tudo" pede confirmação |
| Consistência | O mesmo nome para a mesma coisa em todas as telas (glossário abaixo) e um só estilo de botão principal |
| Prevenção de erros | Máscara e exemplo nos campos numéricos. Validar ao sair do campo, não a cada tecla |
| Reconhecer em vez de lembrar | Resumo da fatura visível durante a conferência |
| Estética minimalista | **Uma ação principal por tela.** Detalhes (cálculo, registro, fontes) ficam recolhidos e abrem sob demanda |
| Recuperação de erros | Mensagem diz o que houve e o que fazer, sem código técnico. Falha da API oferece tentar de novo |
| Ajuda | A ajuda explica a tarefa que a pessoa está fazendo, não o sistema |

**Linguagem simples:** frases com até 20 palavras, voz ativa, uma ideia por frase, verbos no imperativo
nos botões ("Conferir fatura", não "Submeter").

**Glossário da interface:**

- **Conferência:** o processo inteiro.
- **Achado:** cada cartão de resultado.
- **Nível A, B ou C:** a força da evidência.
- **Confere, difere ou dados insuficientes:** o resultado de um achado.
- **Fatura:** nunca "conta" e "fatura" misturados na mesma tela.

## Checagens: rode todas antes de dizer que terminou

```bash
cd apps/web
npm run lint && npm run typecheck && npm test
npm run build && PORT=3002 HOSTNAME=127.0.0.1 npm run start   # em outro terminal, com a API em :8000
PLAYWRIGHT_BASE_URL=http://127.0.0.1:3002 npx playwright test   # axe com as tags do WCAG 2.2 AA
```

O axe cobre só parte do WCAG. Em todo PR de interface, faça também a checagem manual e escreva o
resultado no PR:

- [ ] A jornada inteira só com teclado (Tab, Shift+Tab, Enter, Espaço, Esc).
- [ ] VoiceOver (Cmd+F5 no Mac): títulos, campos, erros e avisos de carregamento são lidos.
- [ ] Zoom de 200% e janela com 320 px: sem rolagem horizontal e sem texto cortado.
- [ ] Tema claro e tema escuro.
- [ ] Movimento reduzido ativado no sistema.
- [ ] Capturas antes e depois em 360, 768 e 1280 px.

Quando o PR muda contraste, meça o par de cores e escreva a razão no PR.

## Como trabalhar com a equipe

- Branch `tipo/numero-descricao` saindo da `dev`, PR para a `dev`, Conventional Commits em português.
  Code owners de `apps/`: Raissa e Maria Eduarda.
- PR pequeno: até cerca de 300 linhas alteradas, fora arquivos movidos. A descrição lista o critério WCAG
  ou a heurística tratada e a evidência.
- Não adicione biblioteca de componentes, CSS-in-JS nem framework de estado sem decisão da equipe em
  issue. A dependência mínima atual é intencional.
- Não faça merge, não feche issue e não publique revisão sem pedido explícito.
