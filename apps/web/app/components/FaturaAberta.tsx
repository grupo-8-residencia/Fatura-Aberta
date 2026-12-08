"use client";

import { useCallback, useEffect, useMemo, useRef, useState, useSyncExternalStore } from "react";
import type { ReactNode } from "react";
import { Faisca, type EstadoFaisca } from "./Faisca";
import { Botao, SeloNivel } from "./ui";
import Instalacao from "./Instalacao";
import { baixarRelatorio, imprimirRelatorio, textoRelatorio } from "../lib/relatorio";
import { organizarResposta, type ItemResposta } from "../lib/resposta";
import "./fluxo.css";
import {
  analisarFatura,
  ACEITAR_FOTO,
  candidataParaDados,
  DADOS_VAZIOS,
  ITEM_VAZIO,
  numeroParaApi,
  extrairFoto,
  extrairPdf,
  faturaParaDados,
  RESULTADOS_SEM_CONCLUSAO,
  formatarData,
  formatarVigencia,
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

function temaDoNavegador(): Tema {
  const salvo = ler(CHAVE_TEMA);
  if (salvo === "light" || salvo === "dark") return salvo;
  return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}

function assinarPreferencias(aviso: () => void) {
  const cor = window.matchMedia("(prefers-color-scheme: dark)");
  cor.addEventListener("change", aviso);
  window.addEventListener("storage", aviso);
  return () => {
    cor.removeEventListener("change", aviso);
    window.removeEventListener("storage", aviso);
  };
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

type CampoSimples = Exclude<keyof DadosConfirmados, "itens" | "medidores">;
type MedidorDigitado = DadosConfirmados["medidores"][number];
type EntradaArquivo = { arquivo: File; tipo: "pdf" | "foto" };
type LeituraArquivo = {
  estado: "ocioso" | "lendo" | "ok" | "erro";
  mensagem: string;
};
const LEITURA_OCIOSA: LeituraArquivo = { estado: "ocioso", mensagem: "" };
type CampoItem = Exclude<keyof ItemDigitado, "id">;
type Erros = Record<string, string>;

const ITENS_EXEMPLO: ItemDigitado[] = [
  { ...ITEM_VAZIO, descricao: "Energia elétrica", quantidade: "262", unidade: "kWh", tarifa: "0,78000", valor: "204,36" },
  {
    ...ITEM_VAZIO, id: 2, unidade: "kWh",
    descricao: "Adicional de bandeira amarela",
    quantidade: "262",
    tarifa: "0,01885",
    valor: "4,94",
  },
  { ...ITEM_VAZIO, id: 3, descricao: "Contribuição de iluminação pública", valor: "18,70" },
];

const DADOS_EXEMPLO: DadosConfirmados = {
  ...DADOS_VAZIOS,
  grupoTarifario: "B1",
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
    grupoTarifario: {
      rotulo: "Grupo tarifário",
      ajuda: "Informe o grupo impresso na fatura. Esta conferência atende ao grupo B1.",
      modo: "text",
    },
    mesReferencia: {
      rotulo: "Mês de referência",
      ajuda: "Use o formato MM/AAAA, como 10/2026.",
      modo: "text",
    },
    leituraAnterior: {
      rotulo: "Leitura anterior (opcional)",
      ajuda: "Use vírgula em leituras com casas decimais.",
      modo: "decimal",
    },
    leituraAtual: {
      rotulo: "Leitura atual (opcional)",
      ajuda: "Use vírgula em leituras com casas decimais.",
      modo: "decimal",
    },
    consumo: { rotulo: "Consumo (kWh)", ajuda: "O consumo total impresso na fatura.", modo: "decimal" },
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
    baseIcms: { rotulo: "Base de cálculo do ICMS (opcional)", ajuda: "Informe a base em reais se ela estiver na fatura.", modo: "decimal" },
    valorIcms: { rotulo: "Valor do ICMS (opcional)", ajuda: "Informe o valor em reais sem adicioná-lo novamente aos itens cobrados.", modo: "decimal" },
    total: {
      rotulo: "Total da fatura (R$)",
      ajuda: "Use vírgula para os centavos, como 228,00.",
      modo: "decimal",
    },
  };

const CAMPOS_ITEM: Record<CampoItem, { rotulo: string; modo: "text" | "numeric" | "decimal" }> = {
  descricao: { rotulo: "Descrição", modo: "text" },
  quantidade: { rotulo: "Quantidade (opcional)", modo: "decimal" },
  unidade: { rotulo: "Unidade (opcional)", modo: "text" },
  tarifa: { rotulo: "Preço unitário com tributos (opcional)", modo: "decimal" },
  tarifaSemTributos: { rotulo: "Tarifa sem tributos (opcional)", modo: "decimal" },
  valor: { rotulo: "Valor (R$)", modo: "decimal" },
};

const DECIMAL = /^(?:\d+|\d{1,3}(?:\.\d{3})+)(?:,\d+)?$/;
const MOEDA = /^-?(?:\d+|\d{1,3}(?:\.\d{3})+)(?:,\d+)?$/;
const DISTRIBUIDORA = /^neoenergia(?:\s+distribuicao)?\s+(?:brasilia|df)(?:\s+s\.?\/?a\.?)?(?:\s*-?\s*df)?$/i;

export function validar(d: DadosConfirmados): Erros {
  const erros: Erros = {};
  const distribuidora = d.distribuidora.trim().normalize("NFKD").replace(/\p{M}/gu, "");
  if (!DISTRIBUIDORA.test(distribuidora))
    erros.distribuidora = "Confira a distribuidora. A ferramenta atende à Neoenergia Brasília.";
  if (d.grupoTarifario.trim().toUpperCase() !== "B1")
    erros.grupoTarifario = "Confira a classificação na fatura. A ferramenta atende ao grupo B1.";
  if (!/^(0[1-9]|1[0-2])\/\d{4}$/.test(d.mesReferencia) || d.mesReferencia.endsWith("/0000"))
    erros.mesReferencia = "Informe o mês e o ano, como 10/2026.";
  for (const nome of ["leituraAnterior", "leituraAtual"] as const) {
    if (d[nome] && !DECIMAL.test(d[nome])) erros[nome] = "Use números e vírgula para os decimais.";
  }
  for (const nome of ["baseIcms", "valorIcms"] as const) {
    if (d[nome] && !MOEDA.test(d[nome])) erros[nome] = "Use números e vírgula para os decimais.";
  }
  if (!DECIMAL.test(d.consumo)) erros.consumo = "Informe o consumo em kWh, como 262 ou 262,5.";
  if (d.aliquotaIcms && (!DECIMAL.test(d.aliquotaIcms) || Number(numeroParaApi(d.aliquotaIcms)) > 100))
    erros.aliquotaIcms = "Informe a alíquota entre 0% e 100% ou deixe em branco.";
  if (!MOEDA.test(d.total)) erros.total = "Informe o total, como 228,00.";
  d.medidores.forEach((m, indice) => {
    const campos = {
      ...m,
      ...(indice === 0 && { leituraAnterior: d.leituraAnterior, leituraAtual: d.leituraAtual }),
    };
    for (const campo of ["leituraAnterior", "leituraAtual", "constante"] as const) {
      if (!DECIMAL.test(campos[campo]) || (campo === "constante" && !/[1-9]/.test(campos[campo]))) {
        const id = indice === 0 && campo !== "constante" ? campo : `medidor-${indice}-${campo}`;
        erros[id] = "Informe o número como está na fatura ou remova o medidor incompleto.";
      }
    }
  });
  d.itens.forEach((item, i) => {
    const n = i + 1;
    if (!item.descricao.trim()) erros[`item-${item.id}-descricao`] = `Informe a descrição do item ${n}.`;
    for (const campo of ["quantidade", "tarifa", "tarifaSemTributos"] as const) {
      if (item[campo] && !MOEDA.test(item[campo]))
        erros[`item-${item.id}-${campo}`] = `Use números e vírgula para os decimais do item ${n}.`;
    }
    if (!MOEDA.test(item.valor)) erros[`item-${item.id}-valor`] = `Informe o valor do item ${n}, como 204,36.`;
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
    const janela = ref.current;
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
          'button:not([disabled]), a[href], input:not([disabled]), textarea:not([disabled]), select:not([disabled]), summary, [tabindex]:not([tabindex="-1"])',
        ) ?? [],
      );
      if (focaveis.length === 0) return;
      const primeiro = focaveis[0];
      const ultimo = focaveis[focaveis.length - 1];
      const foraDaJanela = !ref.current?.contains(document.activeElement);
      if (evento.shiftKey && (foraDaJanela || document.activeElement === primeiro)) {
        evento.preventDefault();
        ultimo.focus();
      } else if (!evento.shiftKey && (foraDaJanela || document.activeElement === ultimo)) {
        evento.preventDefault();
        primeiro.focus();
      }
    };
    document.addEventListener("keydown", teclado);
    return () => {
      document.removeEventListener("keydown", teclado);
      if (document.activeElement === document.body || janela?.contains(document.activeElement)) {
        anterior?.focus();
      }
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
          <p>Envie um arquivo ou digite os dados para conferir sua conta.</p>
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
          {(diverge || decisao.nivel !== "B") && (
            <p>{diverge ? ORIGEM_DIVERGENCIA : ABSTENCAO_NAO_VALIDA}</p>
          )}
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
          <Botao variante="secondary" onClick={(evento) => {
            evento.currentTarget.focus({ preventScroll: true });
            aoPedir();
          }}>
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
  consentimento,
  aoConsentir,
  exemplo,
  aoCarregarExemplo,
  aoLimpar,
  aoMudar,
  aoMudarItem,
  aoAdicionarItem,
  aoRemoverItem,
  aoMudarMedidor,
  aoAdicionarMedidor,
  aoRemoverMedidor,
  aoConfirmar,
  pergunta,
  aoMudarPergunta,
  arquivo,
  aoSelecionar,
  aoEnviar,
  aoCancelarEnvio,
  leitura,
}: {
  pergunta: string;
  aoMudarPergunta: (valor: string) => void;
  arquivo: EntradaArquivo | null;
  aoSelecionar: (entrada: EntradaArquivo) => void;
  aoEnviar: () => void;
  aoCancelarEnvio: () => void;
  leitura: LeituraArquivo;
  dados: DadosConfirmados;
  online: boolean;
  conferindo: boolean;
  consentimento: boolean;
  aoConsentir: (valor: boolean) => void;
  exemplo: boolean;
  aoCarregarExemplo: () => void;
  aoLimpar: () => void;
  aoMudar: (campo: CampoSimples, valor: string) => void;
  aoMudarItem: (id: number, campo: CampoItem, valor: string) => void;
  aoAdicionarItem: () => void;
  aoRemoverItem: (id: number) => void;
  aoMudarMedidor: (indice: number, campo: keyof MedidorDigitado, valor: string) => void;
  aoAdicionarMedidor: () => void;
  aoRemoverMedidor: (indice: number) => void;
  aoConfirmar: () => void;
}) {
  const [validarAgora, setValidarAgora] = useState(false);
  const tributosRef = useRef<HTMLDetailsElement>(null);
  const medidoresRef = useRef<HTMLDetailsElement>(null);
  const itensRef = useRef<HTMLDetailsElement>(null);
  const secoesRecolhidasRef = useRef(false);
  useEffect(() => {
    if (leitura.estado !== "ok" && !exemplo) {
      secoesRecolhidasRef.current = false;
      return;
    }
    if (secoesRecolhidasRef.current) return;
    const pendentes = validar(dados);
    if (tributosRef.current) tributosRef.current.open =
      ["aliquotaIcms", "baseIcms", "valorIcms"].some((campo) => campo in pendentes);
    if (medidoresRef.current) medidoresRef.current.open =
      Object.keys(pendentes).some((campo) => campo.startsWith("medidor-"));
    if (itensRef.current) itensRef.current.open =
      Object.keys(pendentes).some((campo) => campo.startsWith("item-"));
    secoesRecolhidasRef.current = true;
  }, [leitura.estado, exemplo, dados]);
  const erros = validar(dados);
  const tamanhoPergunta = Array.from(pergunta.trim()).length;
  if (tamanhoPergunta !== 0 && (tamanhoPergunta < 3 || tamanhoPergunta > 500))
    erros.pergunta = "Escreva a pergunta com 3 a 500 caracteres ou deixe o campo em branco.";
  const enviando = leitura.estado === "lendo";
  const ocupado = enviando || conferindo;
  const autorizado = consentimento || exemplo;
  const errosVisiveis = validarAgora ? erros : {};
  const seletores = [
    { id: "pdf-fatura", rotulo: "Selecionar PDF da fatura", tipo: "pdf", formatos: "application/pdf,.pdf" },
    { id: "foto-fatura", rotulo: "Escolher foto da galeria", tipo: "foto", formatos: ACEITAR_FOTO },
    { id: "camera-fatura", rotulo: "Tirar foto da fatura", tipo: "foto", formatos: ACEITAR_FOTO, camera: true },
  ] as const;
  const campo = (nome: CampoSimples) => (
    <Campo
      key={nome}
      id={nome}
      rotulo={dados.medidores.length > 0 && (nome === "leituraAnterior" || nome === "leituraAtual")
        ? `${CAMPOS[nome].rotulo.replace(" (opcional)", "")} do medidor 1`
        : CAMPOS[nome].rotulo}
      ajuda={CAMPOS[nome].ajuda}
      modo={CAMPOS[nome].modo}
      valor={dados[nome]}
      erro={errosVisiveis[nome]}
      aoMudar={(valor) => aoMudar(nome, valor)}
    />
  );
  return (
    <section className="content-card confirmation-card" aria-labelledby="confirmacao-titulo">
      <div className="confirmation-intro">
        <div>
          <h2 id="confirmacao-titulo">Confirme os dados da fatura</h2>
          <p>Envie um PDF ou uma foto para preencher os campos. Você também pode digitar os valores e conferir a fatura sem enviar o documento.</p>
          <p className="aviso-conformidade">{AVISO_GERAL}</p>
        </div>
      </div>

      <section className="fluxo-arquivos" aria-labelledby="envio-titulo">
        <h3 id="envio-titulo">Enviar um arquivo</h3>
        <p id="aviso-tratamento">
          A equipe acadêmica do Fatura Aberta (UnB/FGA) usa a API do projeto para extrair os
          valores e conferir a conta. A foto ou página digitalizada é processada pelo leitor de
          imagens do serviço. O documento original é processado durante a solicitação e o app
          mantém os dados da conferência na sessão até você limpar ou fechar.
          Para dúvidas e pedidos de privacidade, escreva para{" "}
          <a href="mailto:faturaaberta@gmail.com">faturaaberta@gmail.com</a>.
        </p>
        <label className="fluxo-consentimento">
          <input
            type="checkbox"
            checked={consentimento}
            aria-describedby="aviso-tratamento"
            onChange={(e) => aoConsentir(e.target.checked)}
          />
          Concordo com o processamento dos dados para conferir esta fatura
        </label>
        <p id="envio-formatos" className="field-hint">
          PDF de até 5 MB e 5 páginas ou imagem JPG, PNG ou WEBP de até 10 MB.
          A leitura de páginas digitalizadas depende do leitor de imagens.
          Fotos HEIC são convertidas para JPG quando o navegador consegue abri-las.
        </p>
        {seletores.map((seletor) => (
          <div className="field" key={seletor.id}>
            <label htmlFor={seletor.id}>{seletor.rotulo}</label>
            <input
              id={seletor.id}
              className="input"
              type="file"
              accept={seletor.formatos}
              capture={"camera" in seletor ? "environment" : undefined}
              aria-describedby="envio-formatos"
              disabled={ocupado}
              onChange={(e) => {
                const selecionado = e.target.files?.[0];
                if (selecionado) {
                  setValidarAgora(false);
                  aoSelecionar({ arquivo: selecionado, tipo: seletor.tipo });
                }
                e.target.value = "";
              }}
            />
          </div>
        ))}
        {(arquivo || enviando) && (
          <div className="fluxo-acoes">
            {arquivo && <strong>{arquivo.arquivo.name}</strong>}
            <Botao disabled={!consentimento || !online || ocupado || !arquivo} onClick={aoEnviar}>
              Enviar arquivo para leitura
            </Botao>
            <Botao variante="secondary" onClick={aoCancelarEnvio}>
              {enviando ? "Cancelar leitura" : "Remover arquivo selecionado"}
            </Botao>
          </div>
        )}
        {leitura.mensagem && (
          <p
            className={leitura.estado === "erro" ? "field-error" : "field-hint"}
            role={leitura.estado === "erro" ? "alert" : "status"}
          >
            {leitura.mensagem}
          </p>
        )}
      </section>

      <div className="fluxo-acoes">
        <Botao variante="secondary" disabled={ocupado} onClick={() => {
          setValidarAgora(false);
          aoCarregarExemplo();
        }}>
          Usar exemplo fictício
        </Botao>
        <Botao variante="secondary" onClick={(evento) => {
          evento.currentTarget.focus({ preventScroll: true });
          aoLimpar();
        }}>
          Limpar dados
        </Botao>
        {exemplo && <p className="field-hint" role="status">Exemplo fictício preenchido.</p>}
      </div>

      <form
        className="confirmation-form"
        noValidate
        aria-busy={ocupado}
        inert={enviando}
        onSubmit={(evento) => {
          evento.preventDefault();
          if (!online || ocupado || !autorizado) return;
          const camposComErro = Object.keys(erros);
          const primeiro = camposComErro[0];
          if (primeiro) {
            setValidarAgora(true);
            window.requestAnimationFrame(() => {
              for (const id of camposComErro) {
                const secao = document.getElementById(id)?.closest("details");
                if (secao) secao.open = true;
              }
              const destino = document.getElementById(primeiro);
              destino?.focus();
            });
            return;
          }
          aoConfirmar();
        }}
      >
        {(
          [
            "distribuidora",
            "grupoTarifario",
            "mesReferencia",
            "leituraAnterior",
            "leituraAtual",
            "consumo",
            "bandeira",
          ] as const
        ).map(campo)}

        <details className="form-section" ref={tributosRef} open>
          <summary>Tributos informados na fatura</summary>
          <div className="form-section-fields">
            {(["aliquotaIcms", "baseIcms", "valorIcms"] as const).map(campo)}
          </div>
        </details>

        <details className="form-section" ref={medidoresRef} open>
          <summary>Medidores e constantes</summary>
        <fieldset className="fluxo-medidores">
          <legend>Medidores e constantes</legend>
          <p className="field-hint">Adicione os medidores se a fatura trouxer mais de um ou indicar uma constante de medição. Sem dados suficientes, o consumo pode ficar sem conclusão.</p>
          {dados.medidores.map((medidor, indice) => (
            <div key={indice}>
              <strong>Medidor {indice + 1}</strong>
              {(indice === 0 ? ["constante"] as const : ["leituraAnterior", "leituraAtual", "constante"] as const)
                .map((nome) => {
                  const id = `medidor-${indice}-${nome}`;
                  const rotulo = nome === "constante" ? "Constante de medição" : CAMPOS[nome].rotulo.replace(" (opcional)", "");
                  return (
                    <Campo key={id} id={id} rotulo={rotulo} modo="decimal"
                      valor={medidor[nome]} erro={errosVisiveis[id]} aoMudar={(valor) => aoMudarMedidor(indice, nome, valor)}
                    />
                  );
                })}
              <div className="fluxo-acoes">
                <Botao variante="secondary" onClick={() => aoRemoverMedidor(indice)}>Remover medidor {indice + 1}</Botao>
              </div>
            </div>
          ))}
          <div className="fluxo-acoes">
            <Botao variante="secondary" onClick={aoAdicionarMedidor}>Adicionar medidor</Botao>
          </div>
        </fieldset>
        </details>

        <details className="form-section" ref={itensRef} open>
          <summary>Itens cobrados ({dados.itens.length})</summary>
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
                    erro={errosVisiveis[`item-${item.id}-${nome}`]}
                    aoMudar={(valor) => aoMudarItem(item.id, nome, valor)}
                  />
                ))}
              </div>
            </div>
          ))}
          <div className="items-footer">
            <Botao variante="secondary" onClick={aoAdicionarItem}>
              Adicionar item
            </Botao>
            <p aria-live="polite">
              Soma dos itens: <strong>R$ {somarItens(dados.itens)}</strong>
            </p>
          </div>
        </fieldset>
        </details>

        {campo("total")}

        <Campo
          id="pergunta"
          rotulo="Sua pergunta sobre esta fatura (opcional)"
          ajuda="Ex.: O consumo informado confere com as leituras do medidor?"
          modo="text"
          valor={pergunta}
          erro={errosVisiveis.pergunta}
          aoMudar={aoMudarPergunta}
        />

        <p className="privacy-note">
          <span aria-hidden="true">i</span>
          Digite somente informações de cobrança. Evite incluir nome, CPF, endereço ou número da instalação em campos livres.
        </p>
        <div className="confirmation-actions">
          <Botao type="submit" disabled={!autorizado || !online || ocupado}>
            {conferindo ? "Conferindo os dados…" : "Confirmar e conferir"}
          </Botao>
          <p aria-live="polite">
            {!online
              ? "A conferência volta a funcionar quando houver conexão."
              : !autorizado
                ? "Leia o aviso de privacidade e confirme o processamento para enviar seus dados."
                : validarAgora && Object.keys(erros).length > 0
                  ? "Revise os campos indicados antes de continuar."
                  : ""}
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
                  {[item.quantidade, item.unidade].filter(Boolean).join(" ")} × R$ {item.tarifa}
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

function DadosDaFatura({ dados }: { dados: DadosConfirmados }) {
  const bandeira = dados.bandeira.trim();
  const corBandeira = /verde/i.test(bandeira) ? "verde" : /amarela/i.test(bandeira)
    ? "amarela" : /vermelha/i.test(bandeira) ? "vermelha" : "outra";
  return (
    <section className="content-card bill-facts" aria-labelledby="dados-fatura-titulo">
      <h2 id="dados-fatura-titulo">Dados da fatura</h2>
      <dl>
        <div><dt>Distribuidora</dt><dd>{dados.distribuidora || "Não informada"}</dd></div>
        <div><dt>Grupo tarifário</dt><dd>{dados.grupoTarifario || "Não informado"}</dd></div>
        <div><dt>Mês de referência</dt><dd>{dados.mesReferencia || "Não informado"}</dd></div>
        <div><dt>Consumo</dt><dd>{dados.consumo ? `${dados.consumo} kWh` : "Não informado"}</dd></div>
        <div>
          <dt>Bandeira informada</dt>
          <dd><span className={`tariff-flag tariff-flag--${corBandeira}`}>{bandeira || "Não informada"}</span></dd>
        </div>
      </dl>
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

const ROTULO_CAMPO_LIDO: Readonly<Record<string, string>> = {
  distribuidora: "distribuidora",
  grupo_tarifario: "grupo tarifário",
  mes_referencia: "mês de referência",
  consumo_kwh: "consumo",
  total: "total da fatura",
};

function mensagemFalha(erro: unknown, alternativa: string): string {
  if (erro instanceof DOMException && erro.name === "TimeoutError") {
    return "O serviço demorou para responder. Tente novamente em instantes.";
  }
  return erro instanceof Error && !(erro instanceof TypeError || erro instanceof SyntaxError)
    ? erro.message
    : alternativa;
}

function ItemDaResposta({ item }: { item: ItemResposta }) {
  return (
    <>
      <p>
        {item.rotulo && <strong>{item.rotulo}: </strong>}
        {item.texto}
      </p>
      {item.valores && <p className="pergunta-detalhe">{item.valores}</p>}
      {item.fonte && <p className="pergunta-detalhe">Fonte: {item.fonte}</p>}
    </>
  );
}

/** Mostra a resposta de /perguntar em blocos legíveis; o texto vem da API, linha por linha. */
function RespostaFormatada({ texto }: { texto: string }) {
  const resposta = useMemo(() => organizarResposta(texto), [texto]);
  return (
    <div className="pergunta-texto">
      {resposta.pergunta && (
        <p className="pergunta-detalhe">
          Sua pergunta: <q>{resposta.pergunta}</q>
        </p>
      )}
      {resposta.resumo && (
        <div className="pergunta-resumo">
          <h3>Resultado da conferência</h3>
          <ItemDaResposta item={resposta.resumo} />
        </div>
      )}
      {resposta.blocos.map((bloco, i) => {
        if (bloco.tipo === "titulo") return <h3 key={i}>{bloco.texto}</h3>;
        if (bloco.tipo === "nota") return <p key={i} className="pergunta-detalhe">{bloco.texto}</p>;
        if (bloco.tipo === "paragrafo") return <p key={i}>{bloco.texto}</p>;
        return (
          <ul key={i} className="pergunta-lista">
            {bloco.itens.map((item, j) => (
              <li key={j}>
                <ItemDaResposta item={item} />
              </li>
            ))}
          </ul>
        );
      })}
    </div>
  );
}

export default function FaturaAberta() {
  const temaPadrao = useSyncExternalStore(assinarPreferencias, temaDoNavegador, () => "light" as Tema);
  const onboardingPendente = useSyncExternalStore(
    assinarPreferencias,
    () => ler(CHAVE_ONBOARDING) !== "1",
    () => false,
  );
  const [temaEscolhido, setTema] = useState<Tema | null>(null);
  const tema = temaEscolhido ?? temaPadrao;
  const [destino, setDestino] = useState<Destino>("fatura");
  const online = useOnline();
  const [onboardingConcluido, setOnboardingConcluido] = useState(false);
  const [dados, setDados] = useState<DadosConfirmados>(DADOS_VAZIOS);
  const [exemplo, setExemplo] = useState(false);
  const [consentimento, setConsentimento] = useState(false);
  const [arquivo, setArquivo] = useState<EntradaArquivo | null>(null);
  const [leitura, setLeitura] = useState<LeituraArquivo>(LEITURA_OCIOSA);
  const [estado, setEstado] = useState<Estado>("editando");
  const [erroConferencia, setErroConferencia] = useState("");
  const [decisoes, setDecisoes] = useState<Decisao[]>([]);
  const [conferidos, setConferidos] = useState<DadosConfirmados>(DADOS_VAZIOS);
  const extracaoRef = useRef<AbortController | null>(null);
  const analiseRef = useRef<AbortController | null>(null);
  const [aviso, setAviso] = useState<string | null>(null);
  const [pergunta, setPergunta] = useState("");
  const [perguntaConferida, setPerguntaConferida] = useState("");
  const [perguntando, setPerguntando] = useState(false);
  const [respostaPergunta, setRespostaPergunta] = useState<RespostaPergunta | null>(null);
  const [erroPergunta, setErroPergunta] = useState<string | null>(null);
  const [busca, setBusca] = useState("");
  const [filtro, setFiltro] = useState<Filtro>("todos");
  const [visao, setVisao] = useState<Visao>("detalhada");
  const [revisados, setRevisados] = useState<string[]>([]);
  const [toast, setToast] = useState<string | null>(null);
  const [guiaAberto, setGuiaAberto] = useState(false);
  const [pedido, setPedido] = useState<Decisao | null>(null);
  const [copiado, setCopiado] = useState("");
  const [minuta, setMinuta] = useState("");
  const [retornoCompartilhamento, setRetornoCompartilhamento] = useState("");
  const [modalLimpar, setModalLimpar] = useState(false);
  const tituloConferenciaRef = useRef<HTMLHeadingElement>(null);

  const fecharGuia = useCallback(() => setGuiaAberto(false), []);
  const fecharPedido = useCallback(() => {
    setPedido(null);
    setMinuta("");
    setCopiado("");
  }, []);
  const fecharModal = useCallback(() => setModalLimpar(false), []);

  useEffect(() => {
    document.documentElement.dataset.theme = tema;
    document.documentElement.style.colorScheme = tema;
    if (temaEscolhido) gravar(CHAVE_TEMA, temaEscolhido);
  }, [tema, temaEscolhido]);

  useEffect(() => {
    if (!toast) return;
    const id = window.setTimeout(() => setToast(null), 8_000);
    return () => window.clearTimeout(id);
  }, [toast]);

  useEffect(() => () => {
    extracaoRef.current?.abort();
    analiseRef.current?.abort();
  }, []);

  async function consultarPergunta(enviados: DadosConfirmados, texto: string, controle: AbortController) {
    setPerguntando(true);
    setErroPergunta(null);
    try {
      const resposta = await perguntar(enviados, texto, controle.signal);
      if (!controle.signal.aborted) setRespostaPergunta(resposta);
    } catch (erro) {
      if (!controle.signal.aborted) {
        setErroPergunta(mensagemFalha(erro, "Não consegui responder agora. Você pode tentar novamente."));
      }
    } finally {
      if (!controle.signal.aborted) setPerguntando(false);
    }
  }

  async function conferir() {
    if ((!consentimento && !exemplo) || !online || extracaoRef.current) return;
    analiseRef.current?.abort();
    const controle = new AbortController();
    analiseRef.current = controle;
    const enviados = dados;
    const texto = pergunta.trim();
    setEstado("conferindo");
    setDestino("conferencia");
    setAviso(null);
    setErroConferencia("");
    setRetornoCompartilhamento("");
    setPerguntando(false);
    setRespostaPergunta(null);
    setErroPergunta(null);
    setPerguntaConferida("");
    window.requestAnimationFrame(() => tituloConferenciaRef.current?.focus());

    try {
      const resposta = await analisarFatura(enviados, controle.signal);
      if (controle.signal.aborted) return;
      setDecisoes(montarDecisoes(resposta.achados));
      setConferidos(enviados);
      setAviso(resposta.aviso ?? null);
      setRevisados([]);
      setPerguntaConferida(texto);
      setEstado("pronto");
      if (texto) await consultarPergunta(enviados, texto, controle);
    } catch (erro) {
      if (!controle.signal.aborted) {
        setErroConferencia(mensagemFalha(erro, "Não foi possível enviar os dados. Verifique a conexão e tente novamente."));
        setEstado("erro");
      }
    } finally {
      if (analiseRef.current === controle) analiseRef.current = null;
    }
  }

  async function tentarPerguntaNovamente() {
    if (!online || analiseRef.current || !perguntaConferida) return;
    const controle = new AbortController();
    analiseRef.current = controle;
    try {
      await consultarPergunta(conferidos, perguntaConferida, controle);
    } finally {
      if (analiseRef.current === controle) analiseRef.current = null;
    }
  }

  function concluirOnboarding() {
    gravar(CHAVE_ONBOARDING, "1");
    setOnboardingConcluido(true);
    document.getElementById("conteudo")?.focus();
  }

  function cancelarEnvio() {
    extracaoRef.current?.abort();
    extracaoRef.current = null;
    setArquivo(null);
    setLeitura(LEITURA_OCIOSA);
  }

  async function enviarArquivo() {
    if (!arquivo || !consentimento || !online || extracaoRef.current || estado === "conferindo") return;
    const controle = new AbortController();
    extracaoRef.current = controle;
    setLeitura({ estado: "lendo", mensagem: arquivo.tipo === "pdf" ? "Lendo o PDF…" : "Preparando a imagem…" });
    try {
      let resposta;
      if (arquivo.tipo === "pdf") {
        resposta = await extrairPdf(arquivo.arquivo, controle.signal);
      } else {
        const { prepararFoto } = await import("../lib/foto");
        if (controle.signal.aborted) return;
        const foto = await prepararFoto(arquivo.arquivo);
        if (controle.signal.aborted) return;
        setLeitura({ estado: "lendo", mensagem: "Lendo a foto. Isso pode levar alguns minutos." });
        resposta = await extrairFoto(foto, controle.signal);
      }
      if (controle.signal.aborted) return;
      const lidos = resposta.fatura ? faturaParaDados(resposta.fatura)
        : resposta.candidata ? candidataParaDados(resposta.candidata) : null;
      if (lidos) {
        alterarDados(() => lidos);
        setArquivo(null);
        const pendentes = (resposta.pendentes ?? []).map((campo) => ROTULO_CAMPO_LIDO[campo]).filter(Boolean);
        const mensagemCompleta = arquivo.tipo === "pdf"
          ? "Campos lidos do PDF. Confira os dados antes de continuar."
          : "Campos lidos da foto. Confira quantidades, tarifas e os demais valores antes de continuar.";
        const mensagemParcial = pendentes.length
          ? `Leitura parcial. Revise os valores encontrados e complete ${new Intl.ListFormat("pt-BR").format(pendentes)}.`
          : "Leitura parcial. Revise os valores encontrados e complete os campos faltantes.";
        setLeitura({ estado: "ok", mensagem: resposta.fatura ? mensagemCompleta : mensagemParcial });
      } else {
        setLeitura({ estado: "erro", mensagem: resposta.erro ?? "A leitura ficou incompleta. Tente outro arquivo ou digite os dados." });
      }
    } catch (erro) {
      if (!controle.signal.aborted) {
        setLeitura({ estado: "erro", mensagem: mensagemFalha(erro, "Não consegui falar com o leitor. Confira a conexão e tente novamente.") });
      }
    } finally {
      if (extracaoRef.current === controle) extracaoRef.current = null;
    }
  }

  function invalidarConferencia() {
    analiseRef.current?.abort();
    analiseRef.current = null;
    setConferidos(DADOS_VAZIOS);
    setDecisoes([]);
    setAviso(null);
    setPerguntaConferida("");
    setRespostaPergunta(null);
    setErroPergunta(null);
    setErroConferencia("");
    setRetornoCompartilhamento("");
    setPerguntando(false);
    setRevisados([]);
    setToast(null);
    setBusca("");
    setFiltro("todos");
    fecharPedido();
    setEstado("editando");
  }

  /** Qualquer edição invalida os cartões gerados para os dados anteriores. */
  function alterarDados(mudar: (atual: DadosConfirmados) => DadosConfirmados) {
    invalidarConferencia();
    setExemplo(false);
    setDados(mudar);
  }

  function mudarConsentimento(valor: boolean) {
    if (!valor) {
      cancelarEnvio();
      invalidarConferencia();
    }
    setConsentimento(valor);
  }

  function carregarExemplo() {
    cancelarEnvio();
    invalidarConferencia();
    setPergunta("");
    setDados(DADOS_EXEMPLO);
    setExemplo(true);
  }

  function limpar() {
    cancelarEnvio();
    invalidarConferencia();
    setDados(DADOS_VAZIOS);
    setExemplo(false);
    setConsentimento(false);
    setPergunta("");
    setDestino("fatura");
    setModalLimpar(false);
    window.requestAnimationFrame(() => document.getElementById("conteudo")?.focus());
  }

  function removerMedidor(indice: number) {
    alterarDados((atual) => {
      const medidores = atual.medidores.filter((_, i) => i !== indice);
      const primeiro = medidores[0];
      return {
        ...atual,
        medidores,
        ...(indice === 0 && {
          leituraAnterior: primeiro?.leituraAnterior ?? "",
          leituraAtual: primeiro?.leituraAtual ?? "",
        }),
      };
    });
  }

  function relatorio() {
    return textoRelatorio(
      conferidos, decisoes, aviso, perguntaConferida, respostaPergunta,
      perguntando ? "A resposta estava em processamento no momento da exportação." : erroPergunta,
      AVISO_RESULTADO,
    );
  }

  async function compartilharRelatorio() {
    setRetornoCompartilhamento("");
    try {
      await navigator.share({ title: "Fatura Aberta · Relatório da conferência", text: relatorio() });
    } catch (erro) {
      if (!(erro instanceof DOMException && erro.name === "AbortError")) {
        setRetornoCompartilhamento("Não foi possível compartilhar agora. Você pode baixar o relatório.");
      }
    }
  }

  const visiveis = useMemo(() => {
    const termo = busca.trim().toLocaleLowerCase("pt-BR");
    if (!termo && filtro === "todos") return decisoes;
    return decisoes.filter((d) => passaFiltro(d, filtro) && (!termo || textoBusca(d).includes(termo)));
  }, [busca, decisoes, filtro]);
  const haPendencias = decisoes.some(pedeAtencao);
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
            : haPendencias
              ? "guiding"
              : decisoes.length
                ? "happy"
                : "idle",
      mensagem:
        estado === "erro"
          ? "Não consegui conferir agora."
          : haPendencias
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
            <Botao variante="secondary" className="theme-toggle" onClick={() => setTema(proximoTema)}>
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                {tema === "dark" ? (
                  <>
                    <path d="M20.5 14.5A8.5 8.5 0 0 1 9.5 3.5a8.5 8.5 0 1 0 11 11Z" />
                  </>
                ) : (
                  <>
                    <circle cx="12" cy="12" r="4" />
                    <path d="M12 2v2m0 16v2M4.93 4.93l1.42 1.42m11.3 11.3 1.42 1.42M2 12h2m16 0h2M4.93 19.07l1.42-1.42m11.3-11.3 1.42-1.42" />
                  </>
                )}
              </svg>
              Tema: {tema === "light" ? "claro" : "escuro"}
            </Botao>
            <Botao
              variante="secondary"
              onClick={(evento) => {
                evento.currentTarget.focus({ preventScroll: true });
                fecharPedido();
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
                  consentimento={consentimento}
                  aoConsentir={mudarConsentimento}
                  exemplo={exemplo}
                  aoCarregarExemplo={carregarExemplo}
                  aoLimpar={() => setModalLimpar(true)}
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
                          ...ITEM_VAZIO,
                          id: Math.max(0, ...atual.itens.map((item) => item.id)) + 1,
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
                  aoMudarMedidor={(indice, campo, valor) =>
                    alterarDados((atual) => ({
                      ...atual,
                      medidores: atual.medidores.map((medidor, i) =>
                        i === indice ? { ...medidor, [campo]: valor } : medidor,
                      ),
                    }))
                  }
                  aoAdicionarMedidor={() => alterarDados((atual) => ({
                    ...atual,
                    medidores: [...atual.medidores, { leituraAnterior: "", leituraAtual: "", constante: "" }],
                  }))}
                  aoRemoverMedidor={removerMedidor}
                  aoConfirmar={() => void conferir()}
                  pergunta={pergunta}
                  aoMudarPergunta={(valor) => {
                    setPergunta(valor);
                    alterarDados((atual) => atual);
                  }}
                  arquivo={arquivo}
                  aoSelecionar={(entrada) => {
                    setArquivo(entrada);
                    setLeitura(LEITURA_OCIOSA);
                  }}
                  aoEnviar={() => void enviarArquivo()}
                  aoCancelarEnvio={cancelarEnvio}
                  leitura={leitura}
                />
              </>
            )}

            {destino === "conferencia" && (
              <>
                <div className="page-heading">
                  {estado === "pronto" && <p className="eyebrow">Fatura de {conferidos.mesReferencia}</p>}
                  <h1 ref={tituloConferenciaRef} tabIndex={-1}>
                    Conferência
                  </h1>
                  <p>O que foi possível verificar, item por item.</p>
                  {estado === "pronto" && (
                    <div className="heading-actions">
                      <Botao onClick={() => baixarRelatorio(relatorio(), conferidos.mesReferencia)}>
                        Baixar relatório
                      </Botao>
                      <details className="actions-menu" onKeyDown={(evento) => {
                        if (evento.key !== "Escape") return;
                        evento.currentTarget.open = false;
                        evento.currentTarget.querySelector("summary")?.focus();
                      }}>
                        <summary>Mais ações</summary>
                        <div className="actions-menu-panel">
                          <Botao variante="secondary" onClick={() => setDestino("fatura")}>Editar dados</Botao>
                          <Botao variante="secondary" onClick={() => imprimirRelatorio(relatorio())}>
                            Imprimir ou salvar em PDF
                          </Botao>
                          {typeof navigator.share === "function" && (
                            <Botao variante="secondary" onClick={() => void compartilharRelatorio()}>
                              Compartilhar relatório
                            </Botao>
                          )}
                          <Botao variante="danger" onClick={(evento) => {
                            evento.currentTarget.focus({ preventScroll: true });
                            setModalLimpar(true);
                          }}>
                            Limpar dados
                          </Botao>
                        </div>
                      </details>
                      {retornoCompartilhamento && <p role="status">{retornoCompartilhamento}</p>}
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
                  <section className="content-card standalone-state">
                    <h2>Conferindo</h2>
                    <p role="status">A API está calculando os valores da fatura.</p>
                    <Botao variante="secondary" onClick={() => {
                      invalidarConferencia();
                      setDestino("fatura");
                    }}>
                      Cancelar conferência
                    </Botao>
                  </section>
                )}

                {estado === "erro" && (
                  <section className="content-card standalone-state" role="alert">
                    <h2>Falha na conferência</h2>
                    <Faisca
                      estado="alert"
                      mensagem={erroConferencia}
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
                    {(perguntando || respostaPergunta || erroPergunta) && (
                      <section
                        className="content-card pergunta-resposta"
                        aria-labelledby="pergunta-titulo"
                      >
                        <h2 id="pergunta-titulo">Resposta à sua pergunta</h2>
                        {perguntando && <p role="status">Buscando a resposta. Os cartões já estão disponíveis.</p>}
                        {erroPergunta ? (
                          <>
                            <p role="alert">{erroPergunta}</p>
                            <Botao variante="secondary" disabled={!online} onClick={() => void tentarPerguntaNovamente()}>
                              Tentar responder novamente
                            </Botao>
                          </>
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
                              <RespostaFormatada texto={respostaPergunta.resposta} />
                              {respostaPergunta.citacoes.length > 0 && (
                                <ul className="pergunta-fontes">
                                  {respostaPergunta.citacoes.map((c, i) => (
                                    <li key={`${c.ato}-${c.dispositivo}-${i}`}>
                                      <a href={c.url} rel="noreferrer" target="_blank">{c.ato}, {c.dispositivo}</a>
                                      {" · "}{formatarVigencia(c.vigencia_inicio, c.vigencia_fim)}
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
                        <div className="search-input-wrap">
                          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" aria-hidden="true">
                            <circle cx="10.8" cy="10.8" r="6.8" />
                            <path d="m16 16 5 5" />
                          </svg>
                          <input
                            id="busca"
                            className="input"
                            type="search"
                            value={busca}
                            onChange={(e) => setBusca(e.target.value)}
                            aria-describedby="busca-ajuda contagem"
                          />
                        </div>
                        <span className="field-hint" id="busca-ajuda">
                          Digite para filtrar as checagens.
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
                  <p>Use os relatórios que você salvou para comparar meses.</p>
                </div>
                <section className="content-card">
                  <h2>Nada fica guardado</h2>
                  <p className="card-text">
                    Os dados desta sessão somem ao limpar ou fechar. Para conservar uma conferência,
                    baixe o relatório na tela de resultados.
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
            <section className="content-card summary-card" aria-labelledby="resumo-etapa-titulo">
              <h2 id="resumo-etapa-titulo">Resumo</h2>
              {destino === "fatura" ? (
                <>
                  <p className="section-kicker">Etapa 1 de 2 · confirmar dados</p>
                  <p>{dados.distribuidora || dados.mesReferencia
                    ? "Revise os campos lidos ou digitados antes da conferência."
                    : "Nenhuma fatura enviada ainda. Comece com PDF, foto ou digitação."}</p>
                </>
              ) : destino === "conferencia" ? (
                <>
                  <p className="section-kicker">Etapa 2 de 2 · conferência</p>
                  <p>{estado === "pronto" ? "Resultado disponível para esta fatura." :
                    estado === "conferindo" ? "Conferência em andamento." :
                      "Confirme os dados para ver a conferência."}</p>
                  {estado === "pronto" && <p className="summary-card-total">Total informado: <strong>{totalTexto}</strong></p>}
                </>
              ) : destino === "historico" ? (
                <p>Nenhuma fatura fica guardada depois desta sessão.</p>
              ) : (
                <p>Consulte o guia para entender cada etapa da conferência.</p>
              )}
            </section>
            {(destino === "fatura" && (dados.distribuidora || dados.mesReferencia) ||
              destino === "conferencia" && estado === "pronto") && (
              <DadosDaFatura dados={destino === "conferencia" ? conferidos : dados} />
            )}
            <section className="mascot-card" aria-labelledby="dica-titulo">
              <h2 id="dica-titulo">Dica do Faísca</h2>
              <Faisca estado={mascote[destino].estado} mensagem={mascote[destino].mensagem} />
            </section>
            <Instalacao />
          </aside>
        </div>
      </main>

      <footer className="site-footer">
        <p>
          Ferramenta acadêmica e informativa de apoio à leitura da conta de luz. Não substitui a
          distribuidora, a ANEEL, o Procon-DF nem a Defensoria Pública.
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
        <p>Apaga o arquivo selecionado, os valores, a pergunta e o resultado desta sessão.</p>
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

      {onboardingPendente && !onboardingConcluido && <Onboarding aoConcluir={concluirOnboarding} />}
    </div>
  );
}
