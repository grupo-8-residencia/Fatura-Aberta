import { DADOS_VAZIOS, type DadosConfirmados, type Decisao, type RespostaPergunta } from "../lib/api";
import { DADOS_EXEMPLO } from "../lib/campos";
import type { Filtro } from "../lib/filtros";

export type Etapa = "editando" | "conferindo" | "pronto" | "erro";
export type EntradaArquivo = { arquivo: File; tipo: "pdf" | "foto" };
export type LeituraArquivo = {
  estado: "ocioso" | "lendo" | "ok" | "erro";
  mensagem: string;
  fotoSemItens?: boolean;
};

export const LEITURA_OCIOSA: LeituraArquivo = { estado: "ocioso", mensagem: "" };

/**
 * Tudo o que a jornada guarda na sessão: os dados da fatura, a leitura do arquivo, a conferência,
 * a pergunta e o que a pessoa já revisou. Nada disso sai do navegador sem uma ação dela.
 */
export type EstadoConferencia = {
  dados: DadosConfirmados;
  exemplo: boolean;
  consentimento: boolean;
  /** A pessoa escolheu digitar os dados sem enviar arquivo. */
  digitando: boolean;
  arquivo: EntradaArquivo | null;
  leitura: LeituraArquivo;
  etapa: Etapa;
  erroConferencia: string;
  decisoes: Decisao[];
  /** Os dados exatamente como foram enviados na última conferência. */
  conferidos: DadosConfirmados;
  aviso: string | null;
  pergunta: string;
  perguntaConferida: string;
  perguntando: boolean;
  resposta: RespostaPergunta | null;
  erroPergunta: string | null;
  revisados: string[];
  /** Cartões para os quais a pessoa já abriu a minuta de pedido de esclarecimento. */
  preparados: string[];
  busca: string;
  filtro: Filtro;
  pedido: Decisao | null;
  /** Muda a cada conferência invalidada; serve de `key` para zerar o estado local das telas. */
  rodada: number;
};

export const ESTADO_INICIAL: EstadoConferencia = {
  dados: DADOS_VAZIOS,
  exemplo: false,
  consentimento: false,
  digitando: false,
  arquivo: null,
  leitura: LEITURA_OCIOSA,
  etapa: "editando",
  erroConferencia: "",
  decisoes: [],
  conferidos: DADOS_VAZIOS,
  aviso: null,
  pergunta: "",
  perguntaConferida: "",
  perguntando: false,
  resposta: null,
  erroPergunta: null,
  revisados: [],
  preparados: [],
  busca: "",
  filtro: "todos",
  pedido: null,
  rodada: 0,
};

export type Acao =
  | { tipo: "mudarDados"; mudar: (atual: DadosConfirmados) => DadosConfirmados }
  | { tipo: "mudarPergunta"; texto: string }
  | { tipo: "consentir"; valor: boolean }
  | { tipo: "digitar" }
  | { tipo: "carregarExemplo" }
  | { tipo: "limpar" }
  | { tipo: "selecionarArquivo"; entrada: EntradaArquivo }
  | { tipo: "cancelarEnvio" }
  | { tipo: "leituraIniciada"; mensagem: string }
  | { tipo: "leituraConcluida"; dados: DadosConfirmados; mensagem: string }
  | { tipo: "leituraFalhou"; mensagem: string }
  | { tipo: "conferenciaIniciada" }
  | { tipo: "conferenciaConcluida"; decisoes: Decisao[]; conferidos: DadosConfirmados; aviso: string | null; pergunta: string }
  | { tipo: "conferenciaFalhou"; mensagem: string }
  | { tipo: "perguntaIniciada" }
  | { tipo: "perguntaRespondida"; resposta: RespostaPergunta }
  | { tipo: "perguntaFalhou"; mensagem: string }
  | { tipo: "perguntaEncerrada" }
  | { tipo: "invalidar" }
  | { tipo: "revisar"; chave: string; revisado: boolean }
  | { tipo: "buscar"; texto: string }
  | { tipo: "filtrar"; filtro: Filtro }
  | { tipo: "limparFiltros" }
  | { tipo: "abrirPedido"; decisao: Decisao }
  | { tipo: "fecharPedido" };

/** Qualquer mudança nos dados invalida os cartões gerados para os dados anteriores. */
function invalidar(e: EstadoConferencia): EstadoConferencia {
  return {
    ...e,
    conferidos: DADOS_VAZIOS,
    decisoes: [],
    aviso: null,
    perguntaConferida: "",
    resposta: null,
    erroPergunta: null,
    erroConferencia: "",
    perguntando: false,
    revisados: [],
    preparados: [],
    busca: "",
    filtro: "todos",
    pedido: null,
    etapa: "editando",
    rodada: e.rodada + 1,
  };
}

function semArquivo(e: EstadoConferencia): EstadoConferencia {
  return { ...e, arquivo: null, leitura: LEITURA_OCIOSA };
}

export function reduzir(e: EstadoConferencia, a: Acao): EstadoConferencia {
  switch (a.tipo) {
    case "mudarDados":
      return { ...invalidar(e), exemplo: false, dados: a.mudar(e.dados) };
    case "mudarPergunta":
      return { ...invalidar(e), exemplo: false, pergunta: a.texto };
    case "consentir":
      return a.valor ? { ...e, consentimento: true } : { ...invalidar(semArquivo(e)), consentimento: false };
    case "digitar":
      return { ...e, digitando: true };
    case "carregarExemplo":
      return { ...invalidar(semArquivo(e)), pergunta: "", dados: DADOS_EXEMPLO, exemplo: true };
    case "limpar":
      return { ...ESTADO_INICIAL, rodada: e.rodada + 1 };
    case "selecionarArquivo":
      return { ...e, arquivo: a.entrada, leitura: LEITURA_OCIOSA };
    case "cancelarEnvio":
      return semArquivo(e);
    case "leituraIniciada":
      return { ...e, leitura: { estado: "lendo", mensagem: a.mensagem } };
    case "leituraConcluida":
      return {
        ...invalidar(e), exemplo: false, dados: a.dados, arquivo: null,
        leitura: { estado: "ok", mensagem: a.mensagem, fotoSemItens: e.arquivo?.tipo === "foto" && a.dados.itens.length === 0 },
      };
    case "leituraFalhou":
      return { ...e, leitura: { estado: "erro", mensagem: a.mensagem } };
    case "conferenciaIniciada":
      return {
        ...e,
        etapa: "conferindo",
        aviso: null,
        erroConferencia: "",
        perguntando: false,
        resposta: null,
        erroPergunta: null,
        perguntaConferida: "",
      };
    case "conferenciaConcluida":
      return {
        ...e,
        decisoes: a.decisoes,
        conferidos: a.conferidos,
        aviso: a.aviso,
        revisados: [],
        preparados: [],
        perguntaConferida: a.pergunta,
        etapa: "pronto",
      };
    case "conferenciaFalhou":
      return { ...e, erroConferencia: a.mensagem, etapa: "erro" };
    case "perguntaIniciada":
      return { ...e, perguntando: true, erroPergunta: null };
    case "perguntaRespondida":
      return { ...e, resposta: a.resposta };
    case "perguntaFalhou":
      return { ...e, erroPergunta: a.mensagem };
    case "perguntaEncerrada":
      return { ...e, perguntando: false };
    case "invalidar":
      return invalidar(e);
    case "revisar":
      return {
        ...e,
        revisados: a.revisado
          ? [...e.revisados.filter((c) => c !== a.chave), a.chave]
          : e.revisados.filter((c) => c !== a.chave),
      };
    case "buscar":
      return { ...e, busca: a.texto };
    case "filtrar":
      return { ...e, filtro: a.filtro };
    case "limparFiltros":
      return { ...e, busca: "", filtro: "todos" };
    case "abrirPedido":
      return {
        ...e,
        pedido: a.decisao,
        preparados: e.preparados.includes(a.decisao.chave) ? e.preparados : [...e.preparados, a.decisao.chave],
      };
    case "fecharPedido":
      return { ...e, pedido: null };
  }
}

/** Há dados na tela para confirmar: lidos de um arquivo, do exemplo ou digitados. */
export function temDadosParaConfirmar(e: EstadoConferencia): boolean {
  return e.digitando || e.exemplo || e.leitura.estado === "ok" || e.dados !== DADOS_VAZIOS;
}
