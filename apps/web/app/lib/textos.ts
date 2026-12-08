import type { Decisao } from "./api";

// Textos do relatório jurídico-regulatório do Grupo 8 (nov/2026): G1, P05, C2, C3, C4, P02, P08,
// P12 e P13. Mudar estes textos exige revisão de conformidade (F1).
export const AVISO_GERAL =
  "Esta ferramenta realiza conferências informativas com base nos dados identificados na fatura e nas fontes regulatórias indicadas. Os resultados estão limitados às verificações efetivamente realizadas e não representam garantia de correção integral da cobrança, conclusão sobre sua legalidade ou reconhecimento de direitos individuais. A análise não substitui avaliação técnica ou jurídica especializada.";
export const AVISO_RESULTADO =
  "Esta conferência considera apenas os dados e as fontes indicados. A ausência de divergência identificada não significa que todos os componentes da fatura foram validados.";
export const AVISO_MINUTA =
  "Revise as informações e altere o texto conforme necessário. A minuta é um modelo informativo, e o envio à distribuidora depende exclusivamente da decisão do consumidor.";
export const ORIGEM_DIVERGENCIA = "Não foi possível determinar a origem da diferença.";
export const ABSTENCAO_NAO_VALIDA = "Isso não significa que o valor tenha sido validado.";
export const CANAIS_DISTRIBUIDORA =
  "Caso deseje compreender melhor a composição deste valor, os canais de atendimento da distribuidora podem fornecer esclarecimentos e informações complementares.";
export const ORGAOS_PUBLICOS =
  "Para obter informações sobre direitos do consumidor e conhecer os serviços de atendimento disponíveis, consulte o Procon-DF ou a Defensoria Pública do Distrito Federal.";
export const REFERENCIA_NAO_CONCLUI =
  "A referência indica a fonte considerada e não representa, isoladamente, conclusão sobre a legalidade da cobrança.";

/** Modelo de minuta da pergunta 08 do relatório, preenchido com o item e o período. */
export function textoPedido(d: Decisao, mes: string): string {
  const diferenca = d.valores ? `${d.titulo} (${d.valores})` : d.titulo;
  return [
    `Solicito, por gentileza, esclarecimentos sobre os valores apresentados na fatura referente ao período de ${mes}, especialmente quanto a: ${diferenca}.`,
    "Se possível, solicito o envio da memória de cálculo utilizada, do histórico de leituras considerado e de informações sobre eventuais ajustes, compensações ou critérios de faturamento aplicados.",
    "O objetivo desta solicitação é compreender a composição dos valores apresentados.",
  ].join("\n\n");
}

/** Mensagem curta para falhas de rede ou da API, sem detalhe técnico. */
export function mensagemFalha(erro: unknown, alternativa: string): string {
  if (erro instanceof DOMException && erro.name === "TimeoutError") {
    return "O serviço demorou para responder. Tente novamente em instantes.";
  }
  return erro instanceof Error && !(erro instanceof TypeError || erro instanceof SyntaxError)
    ? erro.message
    : alternativa;
}

/** Nome, para a pessoa, dos campos que a leitura do documento não encontrou. */
export const ROTULO_CAMPO_LIDO: Readonly<Record<string, string>> = {
  distribuidora: "distribuidora",
  grupo_tarifario: "grupo tarifário",
  mes_referencia: "mês de referência",
  consumo_kwh: "consumo",
  total: "total da fatura",
};
