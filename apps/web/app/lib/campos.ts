import { DADOS_VAZIOS, ITEM_VAZIO, type DadosConfirmados, type ItemDigitado } from "./api";

export type CampoSimples = Exclude<keyof DadosConfirmados, "itens" | "medidores" | "historicoConsumo" | "historicoConsumoParcial">;
export type CampoItem = Exclude<keyof ItemDigitado, "id">;
export type MedidorDigitado = DadosConfirmados["medidores"][number];
export type ModoTeclado = "text" | "numeric" | "decimal";

/** Rótulo, ajuda e teclado de cada campo da confirmação. A ajuda traz um exemplo do formato. */
export const CAMPOS: Record<CampoSimples, { rotulo: string; ajuda: string; modo: ModoTeclado }> = {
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

export const CAMPOS_PRINCIPAIS = [
  "distribuidora",
  "grupoTarifario",
  "mesReferencia",
  "leituraAnterior",
  "leituraAtual",
  "consumo",
  "bandeira",
] as const satisfies readonly CampoSimples[];

export const CAMPOS_TRIBUTOS = ["aliquotaIcms", "baseIcms", "valorIcms"] as const satisfies readonly CampoSimples[];

export const CAMPOS_ITEM: Record<CampoItem, { rotulo: string; modo: ModoTeclado }> = {
  descricao: { rotulo: "Descrição", modo: "text" },
  quantidade: { rotulo: "Quantidade (opcional)", modo: "decimal" },
  unidade: { rotulo: "Unidade (opcional)", modo: "text" },
  tarifa: { rotulo: "Preço unitário com tributos (opcional)", modo: "decimal" },
  tarifaSemTributos: { rotulo: "Tarifa sem tributos (opcional)", modo: "decimal" },
  valor: { rotulo: "Valor (R$)", modo: "decimal" },
};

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

/** Fatura fictícia para conhecer a ferramenta sem enviar documento. */
export const DADOS_EXEMPLO: DadosConfirmados = {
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
