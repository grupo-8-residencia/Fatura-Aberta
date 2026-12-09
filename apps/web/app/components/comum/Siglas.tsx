import { Fragment, type ReactNode } from "react";

const SIGNIFICADOS = {
  ANEEL: "Agência Nacional de Energia Elétrica",
  B1: "Subgrupo tarifário residencial de baixa tensão",
  "CIP/COSIP": "Contribuição de Iluminação Pública",
  CIP: "Contribuição de Iluminação Pública",
  COSIP: "Contribuição de Iluminação Pública",
  COFINS: "Contribuição para o Financiamento da Seguridade Social",
  DF: "Distrito Federal",
  ICMS: "Imposto sobre Circulação de Mercadorias e Serviços",
  kWh: "quilowatt-hora",
  PDF: "Formato de Documento Portátil",
  "PIS/PASEP": "Programa de Integração Social / Programa de Formação do Patrimônio do Servidor Público",
  "Procon-DF": "Instituto de Defesa do Consumidor do Distrito Federal",
  PRODIST: "Procedimentos de Distribuição de Energia Elétrica",
  REH: "Resolução Homologatória da ANEEL",
  REN: "Resolução Normativa da ANEEL",
  TE: "Tarifa de Energia",
  TUSD: "Tarifa de Uso do Sistema de Distribuição",
} as const;

type Sigla = keyof typeof SIGNIFICADOS;
const TERMOS = Object.keys(SIGNIFICADOS).sort((a, b) => b.length - a.length);
const PADRAO = new RegExp(`(?<![\\p{L}\\p{N}])(${TERMOS.map((termo) =>
  termo.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")
).join("|")})(?![\\p{L}\\p{N}])`, "gu");

/** Mantém o texto intacto e oferece o nome completo das siglas à tecnologia assistiva. */
export function TextoComSiglas({ children }: { children: string }): ReactNode {
  return children.split(PADRAO).map((trecho, indice) => {
    const significado = SIGNIFICADOS[trecho as Sigla];
    return significado ? (
      <abbr key={`${trecho}-${indice}`} title={significado}>{trecho}</abbr>
    ) : (
      <Fragment key={indice}>{trecho}</Fragment>
    );
  });
}
