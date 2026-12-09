import {
  formatarCalculoRegistro,
  formatarData,
  type Citacao,
  type DadosConfirmados,
  type Decisao,
  type RespostaPergunta,
} from "./api";
import { ordenarHistorico } from "./historico";
import { formatarTextoResposta } from "./resposta";

function fonte(c: Citacao) {
  return `${c.ato}, ${c.dispositivo}. Vigência desde ${formatarData(c.vigencia_inicio)}${c.vigencia_fim ? " até " + formatarData(c.vigencia_fim) : ""}. ${c.url}`;
}

function detalhe(d: Decisao): string[] {
  return [
    `[${d.nivel}] ${d.titulo} — ${d.resultado}`, d.explicacao, d.valores ?? "",
    d.registro ? `Regra aplicada: ${d.registro.regra_aplicada}` : "",
    d.registro?.calculo ? `Cálculo: ${formatarCalculoRegistro(d.registro.calculo, d.titulo)}` : "",
    d.registro?.data_consulta ? `Consulta: ${formatarData(d.registro.data_consulta)}` : "",
    ...(d.registro?.limitacoes ?? []).map(x => `Limitação: ${x}`),
    ...d.fontes.map(c => `Fonte: ${fonte(c)}`), ...d.explicacoes.flatMap(detalhe),
  ].filter(Boolean);
}

export function textoRelatorio(d: DadosConfirmados, decisoes: Decisao[], aviso: string | null,
  pergunta: string, resposta: RespostaPergunta | null, estadoPergunta: string | null, limites: string) {
  const dado = (rotulo: string, valor: string) => valor ? `${rotulo}: ${valor}` : "";
  return [
    "Fatura Aberta · Relatório da conferência", `${d.distribuidora} · ${d.grupoTarifario} · ${d.mesReferencia}`,
    "", "Dados confirmados", `Consumo: ${d.consumo} kWh`,
    ...(d.historicoConsumo?.length ? ["Histórico de consumo impresso nesta fatura:",
      ...ordenarHistorico(d.historicoConsumo).map((item) => `${item.mesReferencia}: ${item.consumo} kWh`)] : []),
    ...(d.historicoConsumoParcial ? ["Histórico parcial: meses ilegíveis ou ausentes não foram estimados."] : []),
    ...(d.medidores.length ? [] : [dado("Leitura anterior", d.leituraAnterior), dado("Leitura atual", d.leituraAtual)]),
    ...d.medidores.map((m, i) =>
      `Medidor ${i + 1}: ${i === 0 ? d.leituraAnterior : m.leituraAnterior} a ${i === 0 ? d.leituraAtual : m.leituraAtual} · constante ${m.constante}`),
    dado("Bandeira", d.bandeira), dado("Alíquota de ICMS (%)", d.aliquotaIcms),
    dado("Base de ICMS (R$)", d.baseIcms), dado("Valor de ICMS (R$)", d.valorIcms),
    ...d.itens.map(i => [i.descricao, dado("Quantidade", [i.quantidade, i.unidade].filter(Boolean).join(" ")),
      dado("Tarifa cobrada (R$)", i.tarifa), dado("Tarifa sem tributos (R$)", i.tarifaSemTributos),
      `Valor: R$ ${i.valor}`].filter(Boolean).join(" · ")),
    `Total: R$ ${d.total}`, "", "Resultados", ...decisoes.flatMap(x => ["", ...detalhe(x)]),
    aviso ?? "", ...(pergunta.trim() ? ["", `Pergunta: ${pergunta.trim()}`,
      resposta ? formatarTextoResposta(resposta.resposta) : (estadoPergunta ?? ""),
      ...(resposta?.citacoes ?? []).map(fonte),
      resposta?.abstencao ? `Abstenção: ${resposta.motivo_abstencao}` : "", resposta?.aviso ?? ""] : []),
    "", limites,
  ].join("\n").replace(/\n{3,}/g, "\n\n");
}

export function baixarRelatorio(texto: string, mes: string) {
  const url = URL.createObjectURL(new Blob(["\uFEFF", texto], { type: "text/plain;charset=utf-8" }));
  const link = document.createElement("a");
  link.href = url;
  link.download = `fatura-aberta-${mes.replace("/", "-")}.txt`;
  link.click();
  window.setTimeout(() => URL.revokeObjectURL(url), 1500);
}

export function imprimirRelatorio(texto: string) {
  const relatorio = document.createElement("article");
  relatorio.className = "relatorio-impressao";
  relatorio.textContent = texto;
  document.body.append(relatorio);
  const remover = () => relatorio.remove();
  window.addEventListener("afterprint", remover, { once: true });
  window.print();
}
