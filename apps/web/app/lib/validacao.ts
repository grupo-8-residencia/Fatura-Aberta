import { numeroParaApi, type DadosConfirmados } from "./api";

/** Mensagem de erro por id de campo (o mesmo id do `<input>`). */
export type Erros = Record<string, string>;

export const DECIMAL = /^(?:\d+|\d{1,3}(?:\.\d{3})+)(?:,\d+)?$/;
export const MOEDA = /^-?(?:\d+|\d{1,3}(?:\.\d{3})+)(?:,\d+)?$/;
const DISTRIBUIDORA = /^neoenergia(?:\s+distribuicao)?\s+(?:brasilia|df)(?:\s+s\.?\/?a\.?)?(?:\s*-?\s*df)?$/i;

/** Confere os dados digitados ou lidos antes de enviar à API. Cada mensagem diz como corrigir. */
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
  const historico = d.historicoConsumo ?? [];
  if (historico.length > 13) erros.historicoConsumo = "O histórico pode ter até 13 meses impressos.";
  const meses = new Set<string>();
  historico.forEach((item) => {
    const idMes = `historico-${item.id}-mes`;
    const idConsumo = `historico-${item.id}-consumo`;
    if (!/^(0[1-9]|1[0-2])\/\d{4}$/.test(item.mesReferencia) || item.mesReferencia.endsWith("/0000"))
      erros[idMes] = "Informe o mês impresso como MM/AAAA.";
    else if (meses.has(item.mesReferencia) ||
      (/^(0[1-9]|1[0-2])\/\d{4}$/.test(d.mesReferencia) &&
        item.mesReferencia.slice(3) + item.mesReferencia.slice(0, 2) >= d.mesReferencia.slice(3) + d.mesReferencia.slice(0, 2)))
      erros[idMes] = "Use um mês anterior ao da fatura, sem repetições.";
    meses.add(item.mesReferencia);
    if (!/^(?:\d+|\d{1,3}(?:\.\d{3})+)(?:,\d{1,3})?$/.test(item.consumo) ||
      Number(numeroParaApi(item.consumo)) > 1_000_000)
      erros[idConsumo] = "Informe o consumo impresso em kWh, de 0 a 1.000.000.";
  });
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

/** A pergunta é opcional; quando existe, precisa ter de 3 a 500 caracteres. */
export function erroDaPergunta(pergunta: string): string | undefined {
  const tamanho = Array.from(pergunta.trim()).length;
  if (tamanho !== 0 && (tamanho < 3 || tamanho > 500))
    return "Escreva a pergunta com 3 a 500 caracteres ou deixe o campo em branco.";
  return undefined;
}
