"use client";

import { useCallback, useEffect, useRef, useState, useSyncExternalStore } from "react";
import type { ReactNode } from "react";
import { Faisca, type EstadoFaisca } from "./Faisca";
import { Botao, SeloNivel } from "./ui";
import {
  analisarFatura,
  extrairFoto,
  extrairPdf,
  faturaParaDados,
  RESULTADOS_SEM_CONCLUSAO,
  formatarData,
  type RegistroAuditavel,
  montarDecisoes,
  perguntar,
  somarItens,
  type DadosConfirmados,
  type RespostaPergunta,
  type ItemDigitado,
  type Decisao,
  type Resultado,
} from "../lib/api";

type Tema = "light" | "dark";
type Destino = "fatura" | "conferencia" | "historico" | "ajuda";
type Filtro =
  | "todos"
  | "confere"
  | "divergencia"
  | "verificacao"
  | "dados_insuficientes"
  | "fora_do_escopo"
  | "A"
  | "B"
  | "C";
type Visao = "compacta" | "detalhada";
type Estado = "editando" | "conferindo" | "pronto" | "erro";

const CHAVE_TEMA = "fatura-aberta-tema";
const CHAVE_ONBOARDING = "fatura-aberta-onboarding-visto";

function ler(chave: string): string | null {
  try {
    return window.localStorage.getItem(chave);
  } catch {
    return null;
  }
}

function gravar(chave: string, valor: string): void {
  try {
    window.localStorage.setItem(chave, valor);
  } catch {
    // Modo privado ou armazenamento bloqueado: a preferência só vale nesta sessão.
  }
}

function temaInicial(): Tema {
  const salvo = ler(CHAVE_TEMA);
  if (salvo === "light" || salvo === "dark") return salvo;
  return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}

function assinarConexao(aviso: () => void) {
  window.addEventListener("online", aviso);
  window.addEventListener("offline", aviso);
  return () => {
    window.removeEventListener("online", aviso);
    window.removeEventListener("offline", aviso);
  };
}

function useOnline(): boolean {
  return useSyncExternalStore(
    assinarConexao,
    () => navigator.onLine,
    () => true,
  );
}

const DESTINOS: { id: Destino; rotulo: string }[] = [
  { id: "fatura", rotulo: "Fatura" },
  { id: "conferencia", rotulo: "Conferência" },
  { id: "historico", rotulo: "Histórico" },
  { id: "ajuda", rotulo: "Ajuda" },
];

type CampoSimples = Exclude<keyof DadosConfirmados, "itens">;
type CampoItem = Exclude<keyof ItemDigitado, "id">;
type Erros = Record<string, string>;

const ITENS_EXEMPLO: ItemDigitado[] = [
  { id: 1, descricao: "Energia elétrica", quantidade: "262", tarifa: "0,78000", valor: "204,36" },
  {
    id: 2,
    descricao: "Adicional de bandeira amarela",
    quantidade: "262",
    tarifa: "0,01885",
    valor: "4,94",
  },
  { id: 3, descricao: "Contribuição de iluminação pública", quantidade: "", tarifa: "", valor: "18,70" },
];

const DADOS_EXEMPLO: DadosConfirmados = {
  distribuidora: "Neoenergia Brasília",
  mesReferencia: "10/2026",
  leituraAnterior: "14.250",
  leituraAtual: "14.512",
  consumo: "262",
  bandeira: "",
  aliquotaIcms: "",
  itens: ITENS_EXEMPLO,
  total: "228,00",
};

const CAMPOS: Record<CampoSimples, { rotulo: string; ajuda: string; modo: "text" | "numeric" | "decimal" }> =
  {
    distribuidora: {
      rotulo: "Distribuidora",
      ajuda: "Confira o nome impresso no topo da fatura.",
      modo: "text",
    },
    mesReferencia: {
      rotulo: "Mês de referência",
      ajuda: "Use o formato MM/AAAA, como 10/2026.",
      modo: "numeric",
    },
    leituraAnterior: {
      rotulo: "Leitura anterior",
      ajuda: "Só números; o ponto de milhar é opcional.",
      modo: "numeric",
    },
    leituraAtual: {
      rotulo: "Leitura atual",
      ajuda: "Só números; o ponto de milhar é opcional.",
      modo: "numeric",
    },
    consumo: { rotulo: "Consumo (kWh)", ajuda: "O consumo total impresso na fatura.", modo: "numeric" },
    bandeira: {
      rotulo: "Bandeira tarifária (opcional)",
      ajuda: "Como aparece na fatura, por exemplo Amarela. Deixe em branco se a fatura não informar.",
      modo: "text",
    },
    aliquotaIcms: {
      rotulo: "Alíquota de ICMS em % (opcional)",
      ajuda: "Como impressa na fatura, por exemplo 12,00. Sem ela, a conferência de ICMS não roda.",
      modo: "decimal",
    },
    total: {
      rotulo: "Total da fatura (R$)",
      ajuda: "Use vírgula para os centavos, como 228,00.",
      modo: "decimal",
    },
  };

const CAMPOS_ITEM: Record<CampoItem, { rotulo: string; modo: "text" | "numeric" | "decimal" }> = {
  descricao: { rotulo: "Descrição", modo: "text" },
  quantidade: { rotulo: "Quantidade (kWh, opcional)", modo: "decimal" },
  tarifa: { rotulo: "Tarifa (R$, opcional)", modo: "decimal" },
  valor: { rotulo: "Valor (R$)", modo: "decimal" },
};

const LEITURA = /^(?:\d+|\d{1,3}(?:\.\d{3})+)$/;
const MOEDA = /^(?:\d+|\d{1,3}(?:\.\d{3})+),\d{2}$/;
// Itens podem ser créditos (valor negativo, como "-1,00"); o total da fatura não.
const MOEDA_ITEM = /^-?(?:\d+|\d{1,3}(?:\.\d{3})+),\d{2}$/;
const DECIMAL = /^(?:\d+|\d{1,3}(?:\.\d{3})+)(?:,\d{1,6})?$/;

export function validar(d: DadosConfirmados): Erros {
  const erros: Erros = {};
  if (!d.distribuidora.trim()) erros.distribuidora = "Informe o nome da distribuidora.";
  if (!/^(0[1-9]|1[0-2])\/\d{4}$/.test(d.mesReferencia))
    erros.mesReferencia = "Informe o mês com números, como 10/2026.";
  if (!LEITURA.test(d.leituraAnterior))
    erros.leituraAnterior = "Informe a leitura anterior com números, como 14.250.";
  if (!LEITURA.test(d.leituraAtual))
    erros.leituraAtual = "Informe a leitura atual com números, como 14.512.";
  if (!LEITURA.test(d.consumo)) erros.consumo = "Informe o consumo em números, como 262.";
  if (d.aliquotaIcms.trim() && !DECIMAL.test(d.aliquotaIcms))
    erros.aliquotaIcms = "Informe a alíquota com vírgula, como 12,00, ou deixe em branco.";
  if (!MOEDA.test(d.total)) erros.total = "Informe o total, como 228,00.";
  if (d.itens.length === 0) erros.itens = "Informe pelo menos um item cobrado.";
  d.itens.forEach((item, i) => {
    const n = i + 1;
    if (!item.descricao.trim()) erros[`item-${item.id}-descricao`] = `Informe a descrição do item ${n}.`;
    if (item.quantidade.trim() && !DECIMAL.test(item.quantidade))
      erros[`item-${item.id}-quantidade`] = `Use só números na quantidade do item ${n}, como 262.`;
    if (item.tarifa.trim() && !DECIMAL.test(item.tarifa))
      erros[`item-${item.id}-tarifa`] = `Use vírgula na tarifa do item ${n}, como 0,78000.`;
    if (!MOEDA_ITEM.test(item.valor)) erros[`item-${item.id}-valor`] = `Informe o valor do item ${n}, como 204,36.`;
  });
  return erros;
}

// Textos do relatório jurídico-regulatório do Grupo 8 (nov/2026): G1, P05, C2, C3, C4, P02, P08,
// P12 e P13. Mudar estes textos exige revisão de conformidade (F1).
const AVISO_GERAL =
  "Esta ferramenta realiza conferências informativas com base nos dados identificados na fatura e nas fontes regulatórias indicadas. Os resultados estão limitados às verificações efetivamente realizadas e não representam garantia de correção integral da cobrança, conclusão sobre sua legalidade ou reconhecimento de direitos individuais. A análise não substitui avaliação técnica ou jurídica especializada.";
const AVISO_RESULTADO =
  "Esta conferência considera apenas os dados e as fontes indicados. A ausência de divergência identificada não significa que todos os componentes da fatura foram validados.";
const AVISO_MINUTA =
  "Revise as informações e altere o texto conforme necessário. A minuta é um modelo informativo, e o envio à distribuidora depende exclusivamente da decisão do consumidor.";
const ORIGEM_DIVERGENCIA = "Não foi possível determinar a origem da diferença.";
const ABSTENCAO_NAO_VALIDA = "Isso não significa que o valor tenha sido validado.";
const CANAIS_DISTRIBUIDORA =
  "Caso deseje compreender melhor a composição deste valor, os canais de atendimento da distribuidora podem fornecer esclarecimentos e informações complementares.";
const ORGAOS_PUBLICOS =
  "Para obter informações sobre direitos do consumidor e conhecer os serviços de atendimento disponíveis, consulte o Procon-DF ou a Defensoria Pública do Distrito Federal.";
const REFERENCIA_NAO_CONCLUI =
  "A referência indica a fonte considerada e não representa, isoladamente, conclusão sobre a legalidade da cobrança.";

/** Modelo de minuta da pergunta 08 do relatório, preenchido com o item e o período. */
function textoPedido(d: Decisao, mes: string): string {
  const diferenca = d.valores ? `${d.titulo} (${d.valores})` : d.titulo;
  return [
    `Solicito, por gentileza, esclarecimentos sobre os valores apresentados na fatura referente ao período de ${mes}, especialmente quanto a: ${diferenca}.`,
    "Se possível, solicito o envio da memória de cálculo utilizada, do histórico de leituras considerado e de informações sobre eventuais ajustes, compensações ou critérios de faturamento aplicados.",
    "O objetivo desta solicitação é compreender a composição dos valores apresentados.",
  ].join("\n\n");
}

function useFocoPreso(
  aberto: boolean,
  ref: React.RefObject<HTMLElement | null>,
  aoFechar?: () => void,
) {
  useEffect(() => {
    if (!aberto) return;
    const anterior = document.activeElement as HTMLElement | null;
    ref.current?.querySelector<HTMLElement>("[data-foco-inicial]")?.focus();
    const teclado = (evento: KeyboardEvent) => {
      if (evento.key === "Escape" && aoFechar) {
        evento.preventDefault();
        aoFechar();
        return;
      }
      if (evento.key !== "Tab") return;
      const focaveis = Array.from(
        ref.current?.querySelectorAll<HTMLElement>(
          'button:not([disabled]), a[href], input:not([disabled]), [tabindex]:not([tabindex="-1"])',
        ) ?? [],
      );
      if (focaveis.length === 0) return;
      const primeiro = focaveis[0];
      const ultimo = focaveis[focaveis.length - 1];
      if (evento.shiftKey && document.activeElement === primeiro) {
        evento.preventDefault();
        ultimo.focus();
      } else if (!evento.shiftKey && document.activeElement === ultimo) {
        evento.preventDefault();
        primeiro.focus();
      }
    };
    document.addEventListener("keydown", teclado);
    return () => {
      document.removeEventListener("keydown", teclado);
      anterior?.focus();
    };
  }, [aberto, aoFechar, ref]);
}

function Gaveta({
  aberta,
  titulo,
  aoFechar,
  lateral = false,
  children,
}: {
  aberta: boolean;
  titulo: string;
  aoFechar: () => void;
  lateral?: boolean;
  children: ReactNode;
}) {
  const ref = useRef<HTMLDivElement>(null);
  useFocoPreso(aberta, ref, aoFechar);
  if (!aberta) return null;
  return (
    <div
      ref={ref}
      className={`side-sheet ${lateral ? "side-sheet--side" : ""}`}
      role="dialog"
      aria-modal="true"
      aria-labelledby="gaveta-titulo"
    >
      <div className="side-sheet-header">
        <h2 id="gaveta-titulo">{titulo}</h2>
        <Botao variante="secondary" data-foco-inicial onClick={aoFechar}>
          Fechar
        </Botao>
      </div>
      <div className="side-sheet-content">{children}</div>
    </div>
  );
}

function Modal({
  aberto,
  titulo,
  aoFechar,
  acoes,
  children,
}: {
  aberto: boolean;
  titulo: string;
  aoFechar: () => void;
  acoes: ReactNode;
  children: ReactNode;
}) {
  const ref = useRef<HTMLDivElement>(null);
  useFocoPreso(aberto, ref, aoFechar);
  if (!aberto) return null;
  return (
    <div className="modal-layer">
      <div
        ref={ref}
        className="modal"
        role="alertdialog"
        aria-modal="true"
        aria-labelledby="modal-titulo"
        aria-describedby="modal-descricao"
      >
        <h2 id="modal-titulo">{titulo}</h2>
        <div id="modal-descricao" className="modal-content">
          {children}
        </div>
        <div className="modal-actions">{acoes}</div>
      </div>
    </div>
  );
}

function Onboarding({ aoConcluir }: { aoConcluir: () => void }) {
  const ref = useRef<HTMLDivElement>(null);
  useFocoPreso(true, ref);
  const passos = [
    { titulo: "Enviar", texto: "Informe só os dados necessários para a conferência." },
    { titulo: "Confirmar", texto: "Revise os valores antes de qualquer cálculo." },
    { titulo: "Entender", texto: "Veja o que confere e onde cabe pedir esclarecimento." },
  ];
  return (
    <div
      ref={ref}
      className="onboarding"
      role="dialog"
      aria-modal="true"
      aria-labelledby="onboarding-titulo"
    >
      <div className="onboarding-card">
        <Faisca estado="guiding" mensagem="Vamos entender sua fatura." />
        <div className="onboarding-heading">
          <p className="section-kicker">Boas-vindas</p>
          <h1 id="onboarding-titulo">Entenda sua fatura</h1>
          <p>Três passos simples. Nesta demonstração, use apenas dados fictícios.</p>
        </div>
        <ol className="onboarding-steps">
          {passos.map((p, i) => (
            <li key={p.titulo}>
              <span aria-hidden="true">{i + 1}</span>
              <div>
                <strong>{p.titulo}</strong>
                <p>{p.texto}</p>
              </div>
            </li>
          ))}
        </ol>
        <div className="onboarding-actions">
          <Botao data-foco-inicial onClick={aoConcluir}>
            Começar
          </Botao>
          <Botao variante="secondary" onClick={aoConcluir}>
            Pular
          </Botao>
        </div>
      </div>
    </div>
  );
}

function Guia() {
  return (
    <>
      <Faisca estado="guiding" mensagem="Vou explicar estes termos." />
      <div className="guide-terms">
        <section>
          <h3>Bandeira tarifária</h3>
          <p>
            A bandeira mostra o custo de gerar energia no período. Na amarela e na vermelha, há
            um adicional por kWh consumido.
          </p>
        </section>
        <section>
          <h3>ICMS</h3>
          <p>
            ICMS é um imposto estadual que entra na conta de energia. A fatura informa a
            porcentagem usada no cálculo.
          </p>
        </section>
        <section>
          <h3>kWh</h3>
          <p>
            kWh é a unidade da energia consumida. O consumo do mês é a diferença entre a leitura
            atual e a anterior.
          </p>
        </section>
        <section>
          <h3>Níveis A, B e C</h3>
          <p>
            A é conta feita com os dados da própria fatura. B compara com a tabela oficial da
            ANEEL, com ato, vigência e fonte. C é a análise complementar: a referência normativa
            sobre o item ou, quando os dados não permitem concluir, a abstenção explícita. Uma
            divergência constatada no nível A continua constatada; a referência normativa
            isolada não conclui sobre a legalidade da cobrança.
          </p>
        </section>
      </div>
    </>
  );
}

/** Um desenho por resultado, para a categoria não depender só do texto nem da cor. */
const MARCA_DO_RESULTADO: Record<Resultado, string> = {
  Compatível: "m6.5 10 2.25 2.25 4.75-4.75", // ✓
  "Divergência identificada": "M10 6.5v4M10 13.5v.25", // !
  "Verificação necessária": "M8 8.2a2 2 0 1 1 2.6 1.9c-.4.15-.6.5-.6.9v.7M10 13.6v.2", // ?
  "Dados insuficientes": "M6.5 10h.01M10 10h.01M13.5 10h.01", // …
  "Fora do escopo": "m6 14 8-8", // ⊘
  "Não foi possível concluir": "M6.5 10h7", // –
  "Referência normativa": "M10 9v4.5M10 6.5v.25", // i
};

function IconeResultado({ resultado }: { resultado: Resultado }) {
  return (
    <svg aria-hidden="true" viewBox="0 0 20 20" fill="none">
      <circle cx="10" cy="10" r="7.5" stroke="currentColor" />
      <path d={MARCA_DO_RESULTADO[resultado]} stroke="currentColor" />
    </svg>
  );
}

function ListaFontes({ decisao }: { decisao: Decisao }) {
  return (
    <div className="decision-source">
      <strong>Fonte:</strong>{" "}
      {decisao.fontes.length === 0 ? (
        "dados informados nesta fatura."
      ) : (
        <ul>
          {decisao.fontes.map((c) => (
            <li key={`${c.ato}-${c.dispositivo}`}>
              <a href={c.url} target="_blank" rel="noreferrer">
                {c.ato}, {c.dispositivo}
              </a>
              , vigente desde {formatarData(c.vigencia_inicio)}
              {c.vigencia_fim ? ` até ${formatarData(c.vigencia_fim)}` : ""}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

/** Uma cor por categoria (cada uma com contraste AA nos dois temas). */
function classeResultado(resultado: Resultado): string {
  switch (resultado) {
    case "Divergência identificada":
      return "decision-result--divergence";
    case "Verificação necessária":
    case "Referência normativa":
      return "decision-result--norma";
    case "Dados insuficientes":
    case "Não foi possível concluir":
      return "decision-result--inconclusive";
    case "Fora do escopo":
      return "decision-result--fora-escopo";
    default:
      return "";
  }
}

function RegistroDoAchado({ registro }: { registro: RegistroAuditavel }) {
  return (
    <details className="decision-registro">
      <summary>Registro da conferência</summary>
      <p>
        <strong>Regra aplicada:</strong> {registro.regra_aplicada}
      </p>
      {registro.calculo && (
        <p>
          <strong>Cálculo:</strong> {registro.calculo}
        </p>
      )}
      {registro.data_consulta && (
        <p>
          <strong>Tabela consultada em:</strong> {formatarData(registro.data_consulta)}
        </p>
      )}
      {registro.limitacoes && registro.limitacoes.length > 0 && (
        <>
          <p>
            <strong>Limitações:</strong>
          </p>
          <ul>
            {registro.limitacoes.map((limitacao) => (
              <li key={limitacao}>{limitacao}</li>
            ))}
          </ul>
        </>
      )}
    </details>
  );
}

function CartaoDecisao({
  decisao,
  revisado,
  aoPedir,
  aoRevisar,
}: {
  decisao: Decisao;
  revisado: boolean;
  aoPedir: () => void;
  aoRevisar: () => void;
}) {
  const semConclusao = RESULTADOS_SEM_CONCLUSAO.includes(decisao.resultado);
  const diverge = decisao.resultado === "Divergência identificada";
  return (
    <article className={`decision-card ${revisado ? "decision-card--reviewed" : ""}`}>
      <div className="decision-card-heading">
        <h3>{decisao.titulo}</h3>
        <SeloNivel nivel={decisao.nivel} />
      </div>
      <p className={`decision-result ${classeResultado(decisao.resultado)}`}>
        <IconeResultado resultado={decisao.resultado} />
        <strong>{decisao.resultado}</strong>
      </p>
      <p className="decision-explanation">{decisao.explicacao}</p>
      {decisao.valores && <p className="decision-values">{decisao.valores}</p>}
      {decisao.registro && <RegistroDoAchado registro={decisao.registro} />}
      {(diverge || semConclusao) && (
        <div className="decision-guidance">
          <p>{diverge ? ORIGEM_DIVERGENCIA : ABSTENCAO_NAO_VALIDA}</p>
          <p>{CANAIS_DISTRIBUIDORA}</p>
          <p>{ORGAOS_PUBLICOS}</p>
        </div>
      )}
      <ListaFontes decisao={decisao} />
      {decisao.explicacoes.length > 0 && (
        <section className="agent-explanations" aria-label={`Explicação dos agentes sobre ${decisao.titulo}`}>
          <h4>Explicação dos agentes</h4>
          {decisao.explicacoes.map((e) => (
            <div className="agent-explanation" key={e.chave}>
              <div className="agent-explanation-heading">
                <SeloNivel nivel={e.nivel} />
                <p className={`decision-result ${classeResultado(e.resultado)}`}>
                  <IconeResultado resultado={e.resultado} />
                  <strong>{e.resultado}</strong>
                </p>
              </div>
              <p className="decision-explanation">{e.explicacao}</p>
              <ListaFontes decisao={e} />
              {e.resultado === "Referência normativa" && (
                <p className="decision-values">{REFERENCIA_NAO_CONCLUI}</p>
              )}
            </div>
          ))}
        </section>
      )}
      <div className="decision-actions">
        {(diverge || semConclusao) && (
          <Botao variante="secondary" onClick={aoPedir}>
            Pedir esclarecimento
          </Botao>
        )}
        <Botao variante="secondary" disabled={revisado} onClick={aoRevisar}>
          {revisado ? "Revisado" : "Marcar como revisado"}
        </Botao>
      </div>
    </article>
  );
}

function Campo({
  id,
  rotulo,
  ajuda,
  modo,
  valor,
  erro,
  aoMudar,
}: {
  id: string;
  rotulo: string;
  ajuda?: string;
  modo: "text" | "numeric" | "decimal";
  valor: string;
  erro?: string;
  aoMudar: (valor: string) => void;
}) {
  const descritores = [ajuda ? `${id}-ajuda` : "", erro ? `${id}-erro` : ""].filter(Boolean).join(" ");
  return (
    <div className="field">
      <label htmlFor={id}>{rotulo}</label>
      <input
        className="input"
        id={id}
        value={valor}
        inputMode={modo}
        autoComplete="off"
        onChange={(e) => aoMudar(e.target.value)}
        aria-describedby={descritores || undefined}
        aria-invalid={Boolean(erro)}
      />
      {ajuda && (
        <span className="field-hint" id={`${id}-ajuda`}>
          {ajuda}
        </span>
      )}
      {erro && (
        <span className="field-error" id={`${id}-erro`}>
          {erro}
        </span>
      )}
    </div>
  );
}

function FormularioConfirmacao({
  dados,
  online,
  conferindo,
  aoMudar,
  aoMudarItem,
  aoAdicionarItem,
  aoRemoverItem,
  aoConfirmar,
  pergunta,
  aoMudarPergunta,
  aoEnviarPdf,
  aoEnviarFoto,
  envioPdf,
}: {
  pergunta: string;
  aoMudarPergunta: (valor: string) => void;
  aoEnviarPdf: (arquivo: File) => void;
  aoEnviarFoto: (arquivo: File) => void;
  envioPdf: { estado: "ocioso" | "lendo" | "ok" | "erro"; mensagem: string };
  dados: DadosConfirmados;
  online: boolean;
  conferindo: boolean;
  aoMudar: (campo: CampoSimples, valor: string) => void;
  aoMudarItem: (id: number, campo: CampoItem, valor: string) => void;
  aoAdicionarItem: () => void;
  aoRemoverItem: (id: number) => void;
  aoConfirmar: () => void;
}) {
  const erros = validar(dados);
  const perguntaCurta = pergunta.trim().length > 0 && pergunta.trim().length < 3;
  if (perguntaCurta) erros.pergunta = "Escreva a pergunta com pelo menos 3 caracteres.";
  const valido = Object.keys(erros).length === 0;
  const campo = (nome: CampoSimples) => (
    <Campo
      key={nome}
      id={nome}
      rotulo={CAMPOS[nome].rotulo}
      ajuda={CAMPOS[nome].ajuda}
      modo={CAMPOS[nome].modo}
      valor={dados[nome]}
      erro={erros[nome]}
      aoMudar={(valor) => aoMudar(nome, valor)}
    />
  );
  return (
    <section className="content-card confirmation-card" aria-labelledby="confirmacao-titulo">
      <div className="confirmation-intro">
        <span className="step-marker" aria-hidden="true">
          1
        </span>
        <div>
          <p className="section-kicker">Antes da conferência</p>
          <h2 id="confirmacao-titulo">Confirme os dados da fatura</h2>
          <p>Nenhuma conta é feita antes da confirmação. Os campos começam com um exemplo fictício, que você troca pelos seus dados.</p>
          {dados === DADOS_EXEMPLO && (
            <p className="field-hint" role="note">
              <strong>Exemplo fictício.</strong> Substitua pelos dados da sua fatura, ou envie o PDF
              ou a foto abaixo.
            </p>
          )}
          <p className="aviso-conformidade">{AVISO_GERAL}</p>
        </div>
      </div>
      <div className="field pdf-upload">
        <label htmlFor="pdf-fatura">Enviar o PDF da fatura (opcional)</label>
        <input
          id="pdf-fatura"
          className="input"
          type="file"
          accept="application/pdf"
          aria-describedby="pdf-fatura-ajuda"
          disabled={envioPdf.estado === "lendo"}
          onChange={(e) => {
            const arquivo = e.target.files?.[0];
            if (arquivo) aoEnviarPdf(arquivo);
            e.target.value = "";
          }}
        />
        <span className="field-hint" id="pdf-fatura-ajuda">
          Só PDF digital (com texto selecionável), até 5 MB e 5 páginas. Os campos lidos aparecem
          abaixo para você conferir e corrigir; nada é analisado antes da sua confirmação.
        </span>
        {envioPdf.mensagem && (
          <p
            className={envioPdf.estado === "erro" ? "field-error" : "field-hint"}
            role={envioPdf.estado === "erro" ? "alert" : "status"}
          >
            {envioPdf.mensagem}
          </p>
        )}
      </div>
      <div className="field pdf-upload">
        <label htmlFor="foto-fatura">Enviar uma foto da fatura (opcional)</label>
        <input
          id="foto-fatura"
          className="input"
          type="file"
          accept="image/jpeg,image/png,image/webp"
          capture="environment"
          aria-describedby="foto-fatura-ajuda"
          disabled={envioPdf.estado === "lendo"}
          onChange={(e) => {
            const arquivo = e.target.files?.[0];
            if (arquivo) aoEnviarFoto(arquivo);
            e.target.value = "";
          }}
        />
        <span className="field-hint" id="foto-fatura-ajuda">
          JPG, PNG ou WEBP, até 10 MB, com a fatura inteira e legível. A leitura acontece no
          modelo de visão local da API; os campos aparecem abaixo para você conferir. Fotos HEIC
          do iPhone não são aceitas.
        </span>
      </div>
      <form
        className="confirmation-form"
        noValidate
        onSubmit={(evento) => {
          evento.preventDefault();
          if (valido && online && !conferindo) aoConfirmar();
        }}
      >
        {(
          [
            "distribuidora",
            "mesReferencia",
            "leituraAnterior",
            "leituraAtual",
            "consumo",
            "bandeira",
            "aliquotaIcms",
          ] as const
        ).map(campo)}

        <fieldset className="items-fieldset">
          <legend>Itens cobrados</legend>
          <p className="field-hint">
            Copie cada linha da fatura. Com quantidade e tarifa, a conferência também refaz a conta
            de cada linha.
          </p>
          {dados.itens.map((item, i) => (
            <div className="item-row" key={item.id}>
              <div className="item-row-heading">
                <strong>Item {i + 1}</strong>
                <Botao
                  variante="secondary"
                  onClick={() => aoRemoverItem(item.id)}
                  disabled={dados.itens.length === 1}
                  aria-label={`Remover o item ${i + 1}${item.descricao ? `, ${item.descricao}` : ""}`}
                >
                  Remover
                </Botao>
              </div>
              <div className="item-row-fields">
                {(Object.keys(CAMPOS_ITEM) as CampoItem[]).map((nome) => (
                  <Campo
                    key={nome}
                    id={`item-${item.id}-${nome}`}
                    rotulo={CAMPOS_ITEM[nome].rotulo}
                    modo={CAMPOS_ITEM[nome].modo}
                    valor={item[nome]}
                    erro={erros[`item-${item.id}-${nome}`]}
                    aoMudar={(valor) => aoMudarItem(item.id, nome, valor)}
                  />
                ))}
              </div>
            </div>
          ))}
          {erros.itens && <p className="field-error">{erros.itens}</p>}
          <div className="items-footer">
            <Botao variante="secondary" onClick={aoAdicionarItem}>
              Adicionar item
            </Botao>
            <p aria-live="polite">
              Soma dos itens: <strong>R$ {somarItens(dados.itens)}</strong>
            </p>
          </div>
        </fieldset>

        {campo("total")}

        <Campo
          id="pergunta"
          rotulo="Sua pergunta sobre esta fatura (opcional)"
          ajuda="Ex.: O consumo informado confere com as leituras do medidor?"
          modo="text"
          valor={pergunta}
          erro={erros.pergunta}
          aoMudar={aoMudarPergunta}
        />

        <p className="privacy-note">
          <span aria-hidden="true">i</span>
          Nome, endereço, CPF e número da instalação não são pedidos nem guardados.
        </p>
        <div className="confirmation-actions">
          <Botao type="submit" disabled={!valido || !online || conferindo}>
            {conferindo ? "Conferindo os dados…" : "Confirmar e conferir"}
          </Botao>
          <p aria-live="polite">
            {!online
              ? "Sem conexão: a conferência precisa da internet."
              : valido
                ? "Campos prontos para a conferência."
                : "Revise os campos indicados antes de continuar."}
          </p>
        </div>
      </form>
    </section>
  );
}

function IconeDestino({ destino }: { destino: Destino }) {
  const caminhos: Record<Destino, string> = {
    fatura: "M6 3h10l2 2v16l-3-1.5L12 21l-3-1.5L6 21V3ZM9 8h6M9 12h6M9 16h3",
    conferencia: "M17 11a6 6 0 1 1-12 0 6 6 0 0 1 12 0ZM8 11l2 2 4-4M15.5 15.5 20 20",
    historico: "M4 7h16v13H4zM7 4h10v3M8 11h8M8 15h5",
    ajuda: "M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0ZM9.5 9a2.5 2.5 0 1 1 3.2 2.4c-.7.25-.7.9-.7 1.6M12 17v.1",
  };
  return (
    <svg className="navigation-icon" aria-hidden="true" viewBox="0 0 24 24" fill="none">
      <path d={caminhos[destino]} stroke="currentColor" />
    </svg>
  );
}

type EventoInstalacao = Event & {
  prompt: () => Promise<void>;
  userChoice: Promise<{ outcome: "accepted" | "dismissed" }>;
};

const CHAVE_INSTALACAO = "fatura-aberta-instalacao-dispensada";

function CartaoInstalacao() {
  const [evento, setEvento] = useState<EventoInstalacao | null>(null);
  const [dispensado, setDispensado] = useState(() => ler(CHAVE_INSTALACAO) === "1");
  const [retorno, setRetorno] = useState("");

  useEffect(() => {
    const guardar = (e: Event) => {
      e.preventDefault();
      setEvento(e as EventoInstalacao);
    };
    const instalado = () => {
      setEvento(null);
      setRetorno("Aplicativo instalado neste aparelho.");
    };
    window.addEventListener("beforeinstallprompt", guardar);
    window.addEventListener("appinstalled", instalado);
    return () => {
      window.removeEventListener("beforeinstallprompt", guardar);
      window.removeEventListener("appinstalled", instalado);
    };
  }, []);

  // Só aparece quando o navegador oferece a instalação e a pessoa não dispensou.
  if (dispensado || (!evento && !retorno)) return null;

  return (
    <section className="pwa-card" aria-labelledby="instalar-titulo">
      <h2 id="instalar-titulo">Instalar aplicativo (PWA)</h2>
      <p>Use o Fatura Aberta como aplicativo neste aparelho.</p>
      {evento && (
        <div className="pwa-actions">
          <Botao
            onClick={() => {
              void evento.prompt().then(() =>
                evento.userChoice.then(({ outcome }) => {
                  setRetorno(outcome === "accepted" ? "Instalação iniciada." : "Instalação adiada.");
                  setEvento(null);
                }),
              );
            }}
          >
            Instalar
          </Botao>
          <Botao
            variante="secondary"
            onClick={() => {
              gravar(CHAVE_INSTALACAO, "1");
              setDispensado(true);
            }}
          >
            Agora não
          </Botao>
        </div>
      )}
      <p className="pwa-feedback" role="status">
        {retorno}
      </p>
    </section>
  );
}

function ItensConferidos({ dados }: { dados: DadosConfirmados }) {
  return (
    <section className="content-card" aria-labelledby="itens-titulo">
      <h2 id="itens-titulo">Itens cobrados</h2>
      <ul className="bill-items-list">
        {dados.itens.map((item) => (
          <li className="bill-item" key={item.id}>
            <div>
              <h3>{item.descricao}</h3>
              {item.quantidade && item.tarifa && (
                <p>
                  {item.quantidade} kWh × R$ {item.tarifa}
                </p>
              )}
            </div>
            <strong>R$ {item.valor}</strong>
          </li>
        ))}
        <li className="bill-total-row">
          <span>Soma dos itens</span>
          <strong>R$ {somarItens(dados.itens)}</strong>
        </li>
        <li className="bill-total-row">
          <span>Total impresso</span>
          <strong>R$ {dados.total}</strong>
        </li>
      </ul>
    </section>
  );
}

const FILTROS: { id: Filtro; rotulo: string }[] = [
  { id: "todos", rotulo: "Todos" },
  { id: "confere", rotulo: "Compatível" },
  { id: "divergencia", rotulo: "Divergência" },
  { id: "verificacao", rotulo: "Verificação necessária" },
  { id: "dados_insuficientes", rotulo: "Dados insuficientes" },
  { id: "fora_do_escopo", rotulo: "Fora do escopo" },
  { id: "A", rotulo: "Nível A" },
  { id: "B", rotulo: "Nível B" },
  { id: "C", rotulo: "Nível C" },
];

function passaFiltro(d: Decisao, filtro: Filtro): boolean {
  if (filtro === "todos") return true;
  if (filtro === "confere") return d.resultado === "Compatível";
  if (filtro === "divergencia") return d.resultado === "Divergência identificada";
  if (filtro === "verificacao") return d.resultado === "Verificação necessária";
  // Achado antigo, sem categoria, que se absteve: entra em "Dados insuficientes".
  if (filtro === "dados_insuficientes")
    return d.resultado === "Dados insuficientes" || d.resultado === "Não foi possível concluir";
  if (filtro === "fora_do_escopo") return d.resultado === "Fora do escopo";
  return d.nivel === filtro || d.explicacoes.some((e) => e.nivel === filtro);
}

function textoBusca(d: Decisao): string {
  return [d, ...d.explicacoes]
    .map((x) => `${x.titulo} ${x.resultado} ${x.explicacao}`)
    .join(" ")
    .toLocaleLowerCase("pt-BR");
}

function pedeAtencao(d: Decisao): boolean {
  return d.resultado === "Divergência identificada" || RESULTADOS_SEM_CONCLUSAO.includes(d.resultado);
}

export default function FaturaAberta() {
  const [tema, setTema] = useState<Tema>(temaInicial);
  const [destino, setDestino] = useState<Destino>("fatura");
  const online = useOnline();
  const [mostrarOnboarding, setMostrarOnboarding] = useState(() => ler(CHAVE_ONBOARDING) !== "1");
  const [dados, setDados] = useState<DadosConfirmados>(DADOS_EXEMPLO);
  const [estado, setEstado] = useState<Estado>("editando");
  const [decisoes, setDecisoes] = useState<Decisao[]>([]);
  // Dados que geraram os cartões: o resumo e o pedido de esclarecimento usam esta cópia.
  const [conferidos, setConferidos] = useState<DadosConfirmados>(DADOS_EXEMPLO);
  // Sobe a cada edição e a cada nova conferência: uma resposta que chega depois de uma edição
  // pertence a dados antigos e é descartada.
  const versaoRef = useRef(0);
  const [aviso, setAviso] = useState<string | null>(null);
  const [pergunta, setPergunta] = useState("");
  const [respostaPergunta, setRespostaPergunta] = useState<RespostaPergunta | null>(null);
  const [erroPergunta, setErroPergunta] = useState<string | null>(null);
  const [envioPdf, setEnvioPdf] = useState<{
    estado: "ocioso" | "lendo" | "ok" | "erro";
    mensagem: string;
  }>({ estado: "ocioso", mensagem: "" });
  const [busca, setBusca] = useState("");
  const [filtro, setFiltro] = useState<Filtro>("todos");
  const [visao, setVisao] = useState<Visao>("detalhada");
  const [revisados, setRevisados] = useState<string[]>([]);
  const [toast, setToast] = useState<string | null>(null);
  const [guiaAberto, setGuiaAberto] = useState(false);
  const [pedido, setPedido] = useState<Decisao | null>(null);
  const [copiado, setCopiado] = useState("");
  const [minuta, setMinuta] = useState("");
  const [modalLimpar, setModalLimpar] = useState(false);
  const buscaRef = useRef<HTMLInputElement>(null);
  const tituloConferenciaRef = useRef<HTMLHeadingElement>(null);

  const fecharGuia = useCallback(() => setGuiaAberto(false), []);
  const fecharPedido = useCallback(() => setPedido(null), []);
  const fecharModal = useCallback(() => setModalLimpar(false), []);

  useEffect(() => {
    document.documentElement.dataset.theme = tema;
    document.documentElement.style.colorScheme = tema;
    gravar(CHAVE_TEMA, tema);
  }, [tema]);

  useEffect(() => {
    if (!toast) return;
    const id = window.setTimeout(() => setToast(null), 8_000);
    return () => window.clearTimeout(id);
  }, [toast]);

  useEffect(() => {
    const atalho = (evento: KeyboardEvent) => {
      const alvo = evento.target as HTMLElement;
      const digitando = ["INPUT", "TEXTAREA", "SELECT"].includes(alvo.tagName);
      if (evento.key === "/" && !digitando && destino === "conferencia" && buscaRef.current) {
        evento.preventDefault();
        buscaRef.current.focus();
      }
    };
    window.addEventListener("keydown", atalho);
    return () => window.removeEventListener("keydown", atalho);
  }, [destino]);

  async function conferir() {
    const versao = ++versaoRef.current;
    const enviados = dados;
    setEstado("conferindo");
    setAviso(null);
    try {
      const resposta = await analisarFatura(enviados);
      if (versao !== versaoRef.current) return;
      setDecisoes(montarDecisoes(resposta.achados));
      setConferidos(enviados);
      setAviso(resposta.aviso ?? null);
      setRespostaPergunta(null);
      setErroPergunta(null);
      if (pergunta.trim().length >= 3) {
        try {
          const r = await perguntar(enviados, pergunta);
          if (versao === versaoRef.current) setRespostaPergunta(r);
        } catch {
          if (versao === versaoRef.current)
            setErroPergunta("Não consegui responder à pergunta agora. Os cartões abaixo continuam válidos.");
        }
      }
      setRevisados([]);
      setEstado("pronto");
    } catch {
      if (versao !== versaoRef.current) return;
      setEstado("erro");
    }
    setDestino("conferencia");
    // Leva o foco ao título da conferência, para o leitor de tela anunciar o resultado.
    window.requestAnimationFrame(() => tituloConferenciaRef.current?.focus());
  }

  function concluirOnboarding() {
    gravar(CHAVE_ONBOARDING, "1");
    setMostrarOnboarding(false);
    window.requestAnimationFrame(() => document.getElementById("conteudo")?.focus());
  }

  async function enviarPdf(arquivo: File) {
    setEnvioPdf({ estado: "lendo", mensagem: "Lendo o PDF…" });
    try {
      const r = await extrairPdf(arquivo);
      if (r.fatura) {
        alterarDados(() => faturaParaDados(r.fatura!));
        setEnvioPdf({
          estado: "ok",
          mensagem: "Campos lidos do PDF. Confira e corrija o que for preciso antes de confirmar.",
        });
      } else {
        setEnvioPdf({ estado: "erro", mensagem: r.erro ?? "Não foi possível ler o PDF." });
      }
    } catch {
      setEnvioPdf({ estado: "erro", mensagem: "Não consegui falar com a API para ler o PDF. Tente de novo." });
    }
  }

  async function enviarFoto(arquivo: File) {
    setEnvioPdf({ estado: "lendo", mensagem: "Lendo a foto…" });
    try {
      const r = await extrairFoto(arquivo);
      if (r.fatura) {
        alterarDados(() => faturaParaDados(r.fatura!));
        setEnvioPdf({
          estado: "ok",
          mensagem:
            "Campos lidos da foto. Confira cada item com atenção: quantidade e tarifa são o que o leitor mais erra, e um valor errado aqui vira divergência na conferência. Corrija o que for preciso antes de confirmar.",
        });
      } else {
        setEnvioPdf({ estado: "erro", mensagem: r.erro ?? "Não foi possível ler a foto." });
      }
    } catch {
      setEnvioPdf({ estado: "erro", mensagem: "Não consegui falar com a API para ler a foto. Tente de novo." });
    }
  }

  /** Qualquer edição invalida o resultado anterior: ele valia para os dados de antes. */
  function alterarDados(mudar: (atual: DadosConfirmados) => DadosConfirmados) {
    versaoRef.current += 1;
    setDados(mudar);
    if (estado !== "editando") {
      setDecisoes([]);
      setAviso(null);
      setRespostaPergunta(null);
      setErroPergunta(null);
      setRevisados([]);
      setEstado("editando");
    }
  }

  function limpar() {
    versaoRef.current += 1;
    setDados(DADOS_EXEMPLO);
    setPergunta("");
    setRespostaPergunta(null);
    setErroPergunta(null);
    setEnvioPdf({ estado: "ocioso", mensagem: "" });
    setDecisoes([]);
    setAviso(null);
    setRevisados([]);
    setEstado("editando");
    setDestino("fatura");
    setModalLimpar(false);
  }

  const termo = busca.trim().toLocaleLowerCase("pt-BR");
  const visiveis = decisoes.filter(
    (d) =>
      passaFiltro(d, filtro) &&
      (!termo || textoBusca(d).includes(termo)),
  );
  const proximoTema: Tema = tema === "light" ? "dark" : "light";
  const totalTexto = `R$ ${conferidos.total}`;
  const mascote: Record<Destino, { estado: EstadoFaisca; mensagem: string }> = {
    fatura: { estado: "idle", mensagem: "Comece confirmando os dados da fatura." },
    conferencia: {
      estado:
        estado === "erro"
          ? "alert"
          : estado === "conferindo"
            ? "thinking"
            : decisoes.some(pedeAtencao)
              ? "guiding"
              : decisoes.length
                ? "happy"
                : "idle",
      mensagem:
        estado === "erro"
          ? "Não consegui conferir agora."
          : decisoes.some(pedeAtencao)
            ? "Veja os itens destacados."
            : decisoes.length
              ? "Os itens conferidos são compatíveis."
              : "Confirme a fatura para ver a conferência.",
    },
    historico: { estado: "idle", mensagem: "Nada fica guardado por aqui." },
    ajuda: { estado: "guiding", mensagem: "Abra o Guia do Faísca quando precisar." },
  };

  return (
    <div className="app-shell">
      <a className="skip-link" href="#conteudo">
        Pular para o conteúdo principal
      </a>
      <header className="site-header">
        <div className="header-content">
          <button className="brand" type="button" onClick={() => setDestino("fatura")}>
            <span className="brand-icon" aria-hidden="true">
              <svg className="brand-mark" viewBox="0 0 24 24" fill="none">
                <path d="M7 3.5h8l3 3v14H7v-17Z" stroke="currentColor" />
                <path d="M15 3.5v3h3M10 11h5M10 15h5" stroke="currentColor" />
              </svg>
            </span>
            <span className="brand-copy">
              <strong>Fatura Aberta</strong>
              <span>Entenda sua conta de energia</span>
            </span>
          </button>
          <div className="header-actions">
            <p
              className={`connection-status connection-status--${online ? "online" : "offline"}`}
              role="status"
            >
              <span className="connection-symbol" aria-hidden="true">
                {online ? "✓" : "×"}
              </span>
              {online ? "Online" : "Offline"}
            </p>
            <Botao variante="secondary" onClick={() => setTema(proximoTema)}>
              Tema: {tema === "light" ? "claro" : "escuro"}
            </Botao>
            <Botao
              variante="secondary"
              onClick={() => {
                setPedido(null);
                setGuiaAberto(true);
              }}
            >
              Guia do Faísca
            </Botao>
          </div>
        </div>
      </header>

      <nav className="primary-navigation" aria-label="Navegação principal">
        <div className="navigation-items">
          {DESTINOS.map(({ id, rotulo }) => (
            <button
              key={id}
              type="button"
              className="navigation-item"
              aria-current={destino === id ? "page" : undefined}
              onClick={() => setDestino(id)}
            >
              <IconeDestino destino={id} />
              <span>{rotulo}</span>
            </button>
          ))}
        </div>
      </nav>

      <main className="app-main" id="conteudo" tabIndex={-1}>
        {!online && (
          <div className="offline-banner" role="status">
            <strong>Você está offline.</strong> Os dados digitados continuam aqui. A conferência
            volta a funcionar quando a conexão voltar.
          </div>
        )}
        {destino === "conferencia" && estado === "pronto" && (
          <section className="bill-summary-strip" aria-label="Resumo da fatura">
            <div>
              <span className="summary-strip-label">Total informado</span>
              <strong>{totalTexto}</strong>
            </div>
            <div>
              <span className="summary-strip-label">Mês de referência</span>
              <strong>{conferidos.mesReferencia}</strong>
            </div>
            <div>
              <span className="summary-strip-label">Consumo</span>
              <strong>{conferidos.consumo} kWh</strong>
            </div>
          </section>
        )}
        <div className="content-grid">
          <div className="detail-column">
            {destino === "fatura" && (
              <>
                <div className="page-heading">
                  <p className="eyebrow">Grupo B1 · Neoenergia Brasília · DF</p>
                  <h1>Confirmar dados da fatura</h1>
                  <p>Revise os valores antes de qualquer cálculo.</p>
                </div>
                <FormularioConfirmacao
                  dados={dados}
                  online={online}
                  conferindo={estado === "conferindo"}
                  aoMudar={(campo, valor) => alterarDados((atual) => ({ ...atual, [campo]: valor }))}
                  aoMudarItem={(id, campo, valor) =>
                    alterarDados((atual) => ({
                      ...atual,
                      itens: atual.itens.map((item) =>
                        item.id === id ? { ...item, [campo]: valor } : item,
                      ),
                    }))
                  }
                  aoAdicionarItem={() =>
                    alterarDados((atual) => ({
                      ...atual,
                      itens: [
                        ...atual.itens,
                        {
                          id: Math.max(0, ...atual.itens.map((item) => item.id)) + 1,
                          descricao: "",
                          quantidade: "",
                          tarifa: "",
                          valor: "",
                        },
                      ],
                    }))
                  }
                  aoRemoverItem={(id) =>
                    alterarDados((atual) => ({
                      ...atual,
                      itens: atual.itens.filter((item) => item.id !== id),
                    }))
                  }
                  aoConfirmar={() => void conferir()}
                  pergunta={pergunta}
                  aoMudarPergunta={(valor) => {
                    setPergunta(valor);
                    alterarDados((atual) => atual);
                  }}
                  aoEnviarPdf={(arquivo) => void enviarPdf(arquivo)}
                  aoEnviarFoto={(arquivo) => void enviarFoto(arquivo)}
                  envioPdf={envioPdf}
                />
              </>
            )}

            {destino === "conferencia" && (
              <>
                <div className="page-heading">
                  <p className="eyebrow">Fatura de {conferidos.mesReferencia}</p>
                  <h1 ref={tituloConferenciaRef} tabIndex={-1}>
                    Conferência
                  </h1>
                  <p>O que conseguimos verificar, item por item.</p>
                  {estado === "pronto" && (
                    <div className="heading-actions">
                      <Botao variante="secondary" onClick={() => setDestino("fatura")}>
                        Editar dados
                      </Botao>
                      <Botao variante="danger" onClick={() => setModalLimpar(true)}>
                        Limpar dados
                      </Botao>
                    </div>
                  )}
                </div>

                {estado === "editando" && (
                  <section className="content-card standalone-state">
                    <h2>Nenhuma conferência ainda</h2>
                    <Faisca estado="idle" mensagem="Confirme os dados da fatura para começar." />
                    <Botao onClick={() => setDestino("fatura")}>Confirmar dados</Botao>
                  </section>
                )}

                {estado === "conferindo" && (
                  <section className="content-card standalone-state" aria-busy="true">
                    <h2>Conferindo</h2>
                    <Faisca estado="thinking" mensagem="Conferindo os dados." />
                  </section>
                )}

                {estado === "erro" && (
                  <section className="content-card standalone-state" role="alert">
                    <h2>Falha na conferência</h2>
                    <Faisca
                      estado="alert"
                      mensagem="Não consegui conferir agora. Revise os campos e tente de novo."
                    />
                    <div className="heading-actions">
                      <Botao onClick={() => void conferir()} disabled={!online}>
                        Tentar novamente
                      </Botao>
                      <Botao variante="secondary" onClick={() => setDestino("fatura")}>
                        Revisar campos
                      </Botao>
                    </div>
                  </section>
                )}

                {estado === "pronto" && (
                  <>
                    {aviso && (
                      <p className="api-notice" role="status">
                        {aviso}
                      </p>
                    )}
                    {(respostaPergunta || erroPergunta) && (
                      <section
                        className="content-card pergunta-resposta"
                        aria-labelledby="pergunta-titulo"
                      >
                        <h2 id="pergunta-titulo">Resposta à sua pergunta</h2>
                        {erroPergunta ? (
                          <p role="alert">{erroPergunta}</p>
                        ) : (
                          respostaPergunta && (
                            <>
                              {respostaPergunta.abstencao && (
                                <p className="api-notice" role="status">
                                  Não foi possível responder com segurança
                                  {respostaPergunta.motivo_abstencao === "dados_insuficientes"
                                    ? ": faltam dados na fatura confirmada."
                                    : "."}
                                </p>
                              )}
                              <pre className="pergunta-texto">{respostaPergunta.resposta}</pre>
                              {respostaPergunta.citacoes.length > 0 && (
                                <ul className="pergunta-fontes">
                                  {respostaPergunta.citacoes.map((c, i) => (
                                    <li key={`${c.ato}-${c.dispositivo}-${i}`}>
                                      {c.ato}, {c.dispositivo} · vigência desde{" "}
                                      {formatarData(c.vigencia_inicio)}
                                    </li>
                                  ))}
                                </ul>
                              )}
                            </>
                          )
                        )}
                      </section>
                    )}
                    <ItensConferidos dados={conferidos} />
                    <section className="content-card search-controls" aria-labelledby="busca-titulo">
                      <h2 id="busca-titulo">Encontre uma checagem</h2>
                      <div className="search-field">
                        <label htmlFor="busca">Buscar nas checagens</label>
                        <input
                          ref={buscaRef}
                          id="busca"
                          className="input"
                          type="search"
                          value={busca}
                          onChange={(e) => setBusca(e.target.value)}
                          aria-describedby="busca-ajuda contagem"
                        />
                        <span className="field-hint" id="busca-ajuda">
                          Digite para filtrar. Pressione / para focar este campo.
                        </span>
                      </div>
                      <div className="filter-row" role="group" aria-label="Filtrar checagens">
                        {FILTROS.map(({ id, rotulo }) => (
                          <button
                            key={id}
                            type="button"
                            className="filter-chip"
                            aria-pressed={filtro === id}
                            onClick={() => setFiltro(id)}
                          >
                            {rotulo}
                          </button>
                        ))}
                      </div>
                      <div className="search-actions">
                        <Botao
                          variante="secondary"
                          onClick={() => {
                            setBusca("");
                            setFiltro("todos");
                          }}
                        >
                          Limpar filtros
                        </Botao>
                        <div className="view-toggle" role="group" aria-label="Modo de visualização">
                          {(["compacta", "detalhada"] as Visao[]).map((v) => (
                            <button
                              key={v}
                              type="button"
                              aria-pressed={visao === v}
                              onClick={() => setVisao(v)}
                            >
                              Visão {v}
                            </button>
                          ))}
                        </div>
                      </div>
                      <p id="contagem" className="results-count" aria-live="polite">
                        {visiveis.length}{" "}
                        {visiveis.length === 1 ? "checagem encontrada" : "checagens encontradas"}.
                      </p>
                    </section>

                    <section className="decisions-section" aria-labelledby="decisoes-titulo">
                      <h2 id="decisoes-titulo">Cartões de decisão</h2>
                      <p className="aviso-conformidade">{AVISO_RESULTADO}</p>
                      <p className="level-legend">
                        <strong>Legenda:</strong> A é conta com os dados da fatura; B compara com a
                        tabela oficial da ANEEL; C é a análise complementar: referência normativa sobre
                        o item ou abstenção, quando os dados não permitem concluir. A referência
                        isolada não conclui sobre a legalidade e não muda o resultado do nível A.
                      </p>
                      <div className={`decision-list decision-list--${visao}`}>
                        {visiveis.map((d) => (
                          <CartaoDecisao
                            key={d.chave}
                            decisao={d}
                            revisado={revisados.includes(d.chave)}
                            aoPedir={() => {
                              setGuiaAberto(false);
                              setCopiado("");
                              setMinuta(textoPedido(d, conferidos.mesReferencia));
                              setPedido(d);
                            }}
                            aoRevisar={() => {
                              setRevisados((atual) => [...atual, d.chave]);
                              setToast(d.chave);
                            }}
                          />
                        ))}
                        {visiveis.length === 0 && (
                          <div className="empty-search-result">
                            <h3>Filtro sem resultado</h3>
                            <Faisca
                              estado="thinking"
                              mensagem="Não encontrei checagens com estes filtros."
                            />
                            <Botao
                              variante="secondary"
                              onClick={() => {
                                setBusca("");
                                setFiltro("todos");
                              }}
                            >
                              Limpar filtros
                            </Botao>
                          </div>
                        )}
                      </div>
                    </section>
                  </>
                )}
              </>
            )}

            {destino === "historico" && (
              <>
                <div className="page-heading">
                  <h1>Histórico</h1>
                  <p>Comparação entre meses.</p>
                </div>
                <section className="content-card">
                  <h2>Nada fica guardado</h2>
                  <p className="card-text">
                    O Fatura Aberta não guarda faturas: os dados ficam só nesta tela e somem ao
                    limpar ou fechar. Por isso ainda não há histórico.
                  </p>
                </section>
              </>
            )}

            {destino === "ajuda" && (
              <>
                <div className="page-heading">
                  <h1>Ajuda</h1>
                  <p>Como a ferramenta funciona e até onde ela vai.</p>
                </div>
                <section className="content-card">
                  <Guia />
                </section>
                <section className="content-card">
                  <h2>Limites da análise</h2>
                  <p className="card-text">
                    A ferramenta é acadêmica e informativa. Ela não dá parecer jurídico nem estima
                    valores a receber. Quando não consegue concluir, diz isso e sugere um pedido de
                    esclarecimento à distribuidora.
                  </p>
                </section>
              </>
            )}
          </div>

          <aside className="summary-column" aria-label="Resumo e dicas">
            <section className="mascot-card" aria-labelledby="dica-titulo">
              <h2 id="dica-titulo">Dica do Faísca</h2>
              <Faisca estado={mascote[destino].estado} mensagem={mascote[destino].mensagem} />
            </section>
            <CartaoInstalacao />
          </aside>
        </div>
      </main>

      <footer className="site-footer">
        <p>
          Ferramenta acadêmica e informativa de apoio à leitura da conta de luz. Não substitui a
          distribuidora, a ANEEL, o Procon-DF nem a Defensoria Pública. Use apenas dados fictícios.
        </p>
      </footer>

      <Gaveta aberta={guiaAberto} titulo="Guia do Faísca" aoFechar={fecharGuia}>
        <Guia />
      </Gaveta>

      <Gaveta aberta={pedido !== null} titulo="Pedido de esclarecimento" aoFechar={fecharPedido} lateral>
        {pedido && (
          <>
            <Faisca estado="guiding" mensagem="Revise o texto antes de usar." />
            <p className="aviso-conformidade">{AVISO_MINUTA}</p>
            <div className="field">
              <label htmlFor="minuta">Texto do pedido (editável)</label>
              <textarea
                id="minuta"
                className="input minuta-texto"
                rows={10}
                value={minuta}
                onChange={(e) => setMinuta(e.target.value)}
                aria-describedby="minuta-ajuda"
              />
              <span className="field-hint" id="minuta-ajuda">
                Modelo informativo gerado pelo Fatura Aberta. Inclua os dados da sua unidade
                consumidora e o que mais quiser antes de enviar, se decidir enviar.
              </span>
            </div>
            <p className="aviso-conformidade">{AVISO_GERAL}</p>
            <Botao
              onClick={() => {
                if (!navigator.clipboard) {
                  setCopiado("Selecione o texto para copiar.");
                  return;
                }
                navigator.clipboard
                  .writeText(minuta)
                  .then(() => setCopiado("Texto copiado."))
                  .catch(() => setCopiado("Selecione o texto para copiar."));
              }}
            >
              Copiar texto
            </Botao>
            <p className="copy-feedback" role="status">
              {copiado}
            </p>
          </>
        )}
      </Gaveta>

      <Modal
        aberto={modalLimpar}
        titulo="Limpar os dados desta conferência?"
        aoFechar={fecharModal}
        acoes={
          <>
            <Botao variante="secondary" data-foco-inicial onClick={fecharModal}>
              Cancelar
            </Botao>
            <Botao variante="danger" onClick={limpar}>
              Limpar
            </Botao>
          </>
        }
      >
        <p>Isso apaga os valores digitados e o resultado. Não dá para recuperar.</p>
      </Modal>

      {toast && (
        <div className="review-toast" role="status">
          <span>Item marcado como revisado.</span>
          <Botao
            variante="secondary"
            onClick={() => {
              setRevisados((atual) => atual.filter((c) => c !== toast));
              setToast(null);
            }}
          >
            Desfazer
          </Botao>
        </div>
      )}

      {mostrarOnboarding && <Onboarding aoConcluir={concluirOnboarding} />}
    </div>
  );
}
