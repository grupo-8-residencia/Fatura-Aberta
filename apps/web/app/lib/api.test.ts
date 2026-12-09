/** Testes da camada de contrato da tela (#43, #169). Dados 100% sintéticos. */

import { afterEach, describe, expect, it, vi } from "vitest";
import { textoRelatorio } from "./relatorio";
import {
  DADOS_VAZIOS,
  ITEM_VAZIO,
  candidataParaDados,
  extrairFoto,
  extrairPdf,
  formatarCalculoRegistro,
  formatarValorCartao,
  faturaParaDados,
  montarDecisoes,
  montarFatura,
  mesParaApi,
  numeroParaApi,
  paraDecisao,
  somarItens,
  type Achado,
  type DadosConfirmados,
  type FaturaApi,
} from "./api";
import { compararValores } from "./api";
import { validar } from "./validacao";

const dadosBase: DadosConfirmados = {
  ...DADOS_VAZIOS,
  grupoTarifario: "B1",
  distribuidora: "Neoenergia Brasília",
  mesReferencia: "10/2026",
  leituraAnterior: "14.250",
  leituraAtual: "14.512",
  consumo: "262",
  bandeira: "Amarela",
  aliquotaIcms: "12,00",
  itens: [{ ...ITEM_VAZIO, descricao: "Energia", unidade: "kWh", quantidade: "262", tarifa: "0,78000", valor: "204,36" }],
  total: "228,00",
};

const faturaApiBase: FaturaApi = {
  grupo_tarifario: "B1",
  distribuidora: "Neoenergia Brasília",
  mes_referencia: "2026-10-01",
  leitura_anterior: "14250",
  leitura_atual: "14512",
  consumo_kwh: "262",
  itens: [{ descricao: "Energia", quantidade: "262", tarifa: "0.78000", valor: "204.36" }],
  total: "228.00",
  bandeira: "Amarela",
  aliquota_icms: "0.12",
};

function resposta(status: number, corpo: unknown = {}): Response {
  return new Response(JSON.stringify(corpo), {
    status,
    headers: { "content-type": "application/json" },
  });
}

function foto(tipo: string, tamanho = 4): File {
  return new File([new Uint8Array(tamanho)], "foto.jpg", { type: tipo });
}

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("numeroParaApi", () => {
  it("converte o número brasileiro para o formato da API", () => {
    expect(numeroParaApi("14.512")).toBe("14512");
    expect(numeroParaApi("1.234,56")).toBe("1234.56");
  });
});

describe("mesParaApi e validação", () => {
  it("converte o mês e aceita os campos confirmados com e sem tarifa", () => {
    expect(mesParaApi("10/2026")).toBe("2026-10-01");
    expect(validar(dadosBase)).toEqual({});
    expect(validar({ ...dadosBase, itens: [{ ...dadosBase.itens[0], tarifa: "" }] })).toEqual({});
  });

  it("recusa valores inválidos antes do envio à API", () => {
    const erros = validar({
      ...dadosBase,
      mesReferencia: "13/2026",
      leituraAtual: "14,5,12",
      total: "vinte e oito",
      itens: [{ ...dadosBase.itens[0], tarifa: "abc", valor: "x" }],
    });
    expect(erros).toHaveProperty("mesReferencia");
    expect(erros).toHaveProperty("leituraAtual");
    expect(erros).toHaveProperty("total");
    expect(erros).toHaveProperty("item-1-tarifa");
    expect(erros).toHaveProperty("item-1-valor");
  });
});

describe("montarFatura", () => {
  it("serializa meses impressos em ordem e mantém fatura antiga compatível", () => {
    expect(montarFatura(dadosBase)).not.toHaveProperty("historico_consumo");
    const dados = { ...dadosBase, historicoConsumo: [
      { id: 2, mesReferencia: "09/2026", consumo: "120,5" },
      { id: 1, mesReferencia: "08/2026", consumo: "110" },
    ], historicoConsumoParcial: true };
    const enviada = montarFatura(dados);
    expect(enviada.historico_consumo).toEqual([
      { mes_referencia: "2026-08-01", consumo_kwh: "110" },
      { mes_referencia: "2026-09-01", consumo_kwh: "120.5" },
    ]);
    expect(enviada.historico_consumo_parcial).toBe(true);
    expect(faturaParaDados(enviada).historicoConsumo).toMatchObject([
      { mesReferencia: "08/2026", consumo: "110" },
      { mesReferencia: "09/2026", consumo: "120,5" },
    ]);
  });

  it("envia a bandeira e a alíquota como fração", () => {
    const fatura = montarFatura(dadosBase);
    expect(fatura.mes_referencia).toBe("2026-10-01");
    expect(fatura.leitura_anterior).toBe("14250");
    expect(fatura.bandeira).toBe("Amarela");
    expect(fatura.aliquota_icms).toBe("0.12");
    expect(fatura.itens[0]).toMatchObject({ quantidade: "262", unidade: "kWh", tarifa: "0.78000" });
  });

  it("transmite cada medidor sem confundir primeira leitura e consumo agregado", () => {
    const m1 = { leitura_anterior: "100", leitura_atual: "150", constante: "2" };
    const m2 = { leitura_anterior: "0", leitura_atual: "20", constante: "1" };
    const dados = faturaParaDados({ ...faturaApiBase, medidores: [m1, m2], leitura_anterior: null, leitura_atual: null });
    expect(montarFatura(dados)).toMatchObject({ medidores: [m1, m2] });
    expect(montarFatura(dados)).not.toHaveProperty("leitura_anterior");
    expect(montarFatura(dados)).not.toHaveProperty("leitura_atual");
  });

  it("não envia bandeira nem alíquota quando a fatura não as informa", () => {
    const fatura = montarFatura({ ...dadosBase, bandeira: "", aliquotaIcms: "" });
    expect(fatura).not.toHaveProperty("bandeira");
    expect(fatura).not.toHaveProperty("aliquota_icms");
  });
});

describe("faturaParaDados", () => {
  it("marca histórico parcial e exige correção de mês ou consumo inválido", () => {
    const dados = candidataParaDados({ historico_consumo: [
      { mes_referencia: "09/2026", consumo_kwh: "10,1234" },
      { mes_referencia: "10/2026", consumo_kwh: "20" },
    ], historico_consumo_parcial: true });
    const erros = validar({ ...dadosBase, historicoConsumo: dados.historicoConsumo,
      historicoConsumoParcial: dados.historicoConsumoParcial });
    expect(erros).toHaveProperty("historico-1-consumo");
    expect(erros).toHaveProperty("historico-2-mes");
    expect(dados.historicoConsumoParcial).toBe(true);
  });

  it("converte a fatura lida de volta para os campos da tela", () => {
    const dados = faturaParaDados(faturaApiBase);
    expect(dados.mesReferencia).toBe("10/2026");
    expect(dados.leituraAnterior).toBe("14.250");
    expect(dados.consumo).toBe("262");
    expect(dados.bandeira).toBe("Amarela");
    expect(dados.aliquotaIcms).toBe("12,00");
  });

  it("preserva zeros, frações, unidades, tributos e a constante do medidor na ida e volta", () => {
    const recebida: FaturaApi = {
      ...faturaApiBase,
      grupo_tarifario: "B1",
      consumo_kwh: "10.50",
      leitura_anterior: "0",
      leitura_atual: "10.50",
      medidores: [{ leitura_anterior: "0", leitura_atual: "10.50", constante: "1" }],
      base_icms: "20.40",
      valor_icms: "0.00",
      aliquota_icms: "0.005",
      itens: [
        { descricao: "Energia", quantidade: "120", unidade: "kWh", tarifa: "10", tarifa_sem_tributos: "0", valor: "20.40" },
        { descricao: "Dias", quantidade: "0", unidade: "dias", valor: "0.00" },
      ],
      total: "20.40",
    };
    const dados = faturaParaDados(recebida);
    expect(validar(dados)).toEqual({});
    expect(montarFatura(dados)).toEqual(recebida);
  });

  it("mantém dados parciais em vez de inventar leituras, unidade ou grupo", () => {
    const dados = candidataParaDados({ total: "R$ 120,00", itens: [{ descricao: "Energia", quantidade: "0" }] });
    expect(dados).toMatchObject({ grupoTarifario: "", leituraAnterior: "", total: "120,00" });
    expect(dados.itens[0]).toMatchObject({ quantidade: "0", unidade: "" });
    expect(validar({ ...dadosBase, leituraAnterior: "", leituraAtual: "", itens: [] })).toEqual({});
    expect(validar({ ...dadosBase, distribuidora: "Neoenergia Pernambuco" })).toHaveProperty("distribuidora");
  });

  it("soma valores em escalas diferentes sem usar ponto flutuante", () => {
    const valores = ["900.719.925.474.099,12", "0,05", "-0,001", "abc"];
    expect(somarItens(valores.map((valor) => ({ ...ITEM_VAZIO, valor })))).toBe("900.719.925.474.099,169");
  });

  it("deixa a alíquota vazia quando a API não a devolve", () => {
    const dados = faturaParaDados({ ...faturaApiBase, aliquota_icms: null, bandeira: null });
    expect(dados.aliquotaIcms).toBe("");
    expect(dados.bandeira).toBe("");
  });
});

describe("cartões de decisão", () => {
  const base: Achado = { item: "Consumo medido", nivel: "A", descricao: "Texto sintético." };

  it("arredonda valores exibidos sem mudar o valor do achado", () => {
    const achado = { ...base, valor_esperado: "120.0000000", valor_cobrado: "120.005" };
    expect(paraDecisao(achado, 0).valores).toBe("Valor calculado: 120,00 · Valor na fatura: 120,01");
    expect(achado.valor_esperado).toBe("120.0000000");
    expect(formatarValorCartao("-1.9999999")).toBe("-2,00");
    expect(formatarValorCartao("9007199254740991.125", 2)).toBe("9.007.199.254.740.991,13");
    expect(paraDecisao({ ...achado, item: "Tarifa TUSD+TE", nivel: "B", valor_esperado: "0.12345678" }, 1).valores)
      .toContain("0,12346");
  });

  it("mantém distinta a tarifa TUSD+TE quando cinco casas igualariam os valores", () => {
    const cartao = paraDecisao({
      ...base, item: "Tarifa TUSD+TE", nivel: "B", valor_esperado: "0.82672", valor_cobrado: "0.826721",
    }, 0);
    expect(cartao.resultado).toBe("Divergência identificada");
    expect(cartao.valores).toBe("Valor calculado: 0,826720 · Valor na fatura: 0,826721");
  });

  it("trata o valor da linha como subtotal em reais, seja qual for sua descrição", () => {
    const cartao = paraDecisao({
      ...base, item: "Linha: Tarifa de energia", valor_esperado: "80.00", valor_cobrado: "92.00",
    }, 0);
    expect(cartao.valores).toBe("Valor calculado: 80,00 · Valor na fatura: 92,00");
  });

  it("mantém a escala padrão para valores numericamente iguais", () => {
    const cartao = paraDecisao({ ...base, valor_esperado: "120.00000", valor_cobrado: "1.2e2" }, 0);
    expect(cartao.resultado).toBe("Compatível");
    expect(cartao.valores).toBe("Valor calculado: 120,00 · Valor na fatura: 120,00");
  });

  it("usa a categoria do contrato para o rótulo do cartão", () => {
    expect(paraDecisao({ ...base, categoria: "compativel" }, 0).resultado).toBe("Compatível");
    expect(paraDecisao({ ...base, categoria: "verificacao_necessaria" }, 0).resultado).toBe(
      "Verificação necessária",
    );
    expect(paraDecisao({ ...base, categoria: "dados_insuficientes" }, 0).resultado).toBe(
      "Dados insuficientes",
    );
    expect(paraDecisao({ ...base, categoria: "fora_do_escopo" }, 0).resultado).toBe(
      "Fora do escopo",
    );
  });

  it("distingue divergência, compatibilidade, abstenção e referência normativa", () => {
    const citacao = { ato: "Resolução de teste", dispositivo: "art. 1", vigencia_inicio: "2026-01-01", url: "https://example.com/norma" };
    const achados: Achado[] = [
      { ...base, valor_esperado: "10.00", valor_cobrado: "11.00" },
      { ...base, item: "Total", valor_esperado: "10.00", valor_cobrado: "10.00" },
      { ...base, item: "Tarifa", abstencao: true },
      { ...base, item: "Norma", nivel: "C", citacoes: [citacao] },
    ];
    const cartoes = montarDecisoes(achados);
    expect(cartoes.map((c) => c.resultado)).toEqual([
      "Divergência identificada", "Compatível", "Não foi possível concluir", "Referência normativa",
    ]);
    expect(cartoes[3].fontes).toEqual([citacao]);
  });

  it("leva o registro auditável para o cartão", () => {
    const registro = { regra_aplicada: "A2: leituras", limitacoes: ["sem medição externa"] };
    expect(paraDecisao({ ...base, registro }, 0).registro).toEqual(registro);
    expect(paraDecisao(base, 0).registro).toBeNull();
  });

  it("mantém o nível B como cartão próprio e mescla o nível C ao cartão do item A", () => {
    const achados: Achado[] = [
      { item: "Total da fatura", nivel: "A", descricao: "Soma confere.", valor_esperado: "10", valor_cobrado: "10" },
      { item: "Total da fatura", nivel: "B", descricao: "Tabela.", abstencao: true },
      { item: "Total da fatura", nivel: "C", descricao: "Norma sobre o total." },
    ];
    const cartoes = montarDecisoes(achados);
    expect(cartoes.map((c) => c.titulo)).toEqual(["Total da fatura", "Total da fatura"]);
    expect(cartoes[0].explicacoes).toHaveLength(1);
    expect(cartoes[1].nivel).toBe("B");
  });
});

describe("extrairFoto", () => {
  it("recusa formato que não é JPG, PNG ou WEBP sem chamar a API", async () => {
    const fetchFalso = vi.fn();
    vi.stubGlobal("fetch", fetchFalso);
    const r = await extrairFoto(foto("image/heic"));
    expect(r.motivo).toBe("formato");
    expect(fetchFalso).not.toHaveBeenCalled();
  });

  it("recusa foto acima de 10 MB sem chamar a API", async () => {
    const fetchFalso = vi.fn();
    vi.stubGlobal("fetch", fetchFalso);
    const r = await extrairFoto(foto("image/jpeg", 10 * 1024 * 1024 + 1));
    expect(r.motivo).toBe("tamanho");
    expect(fetchFalso).not.toHaveBeenCalled();
  });

  it("devolve os campos quando a API responde 200", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => resposta(200, { fatura: faturaApiBase, motivo: null })));
    const r = await extrairFoto(foto("image/jpeg"));
    expect(r.fatura?.distribuidora).toBe("Neoenergia Brasília");
  });

  it.each([
    [422, "arquivo_invalido"],
    [503, "leitor_indisponivel"],
    [504, "tempo_esgotado"],
  ])("trata a resposta %i com motivo distinto", async (status, motivo) => {
    vi.stubGlobal("fetch", vi.fn(async () => resposta(status, { detail: "x" })));
    const r = await extrairFoto(foto("image/png"));
    expect(r.motivo).toBe(motivo);
    expect(r.erro).toBeTruthy();
  });

  it("trata um objeto com campos incompatíveis em vez de preencher dados inválidos", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => resposta(200, { fatura: { ...faturaApiBase, itens: null } })));
    await expect(extrairFoto(foto("image/webp"))).rejects.toThrow("formato inesperado");
  });

  it("lança erro para resposta 500, sem mensagem inventada", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => resposta(500, {})));
    await expect(extrairFoto(foto("image/webp"))).rejects.toThrow("500");
  });
});

describe("extrairPdf", () => {
  it("recusa arquivos sem assinatura de PDF antes de enviar bytes", async () => {
    const fetchFalso = vi.fn();
    vi.stubGlobal("fetch", fetchFalso);
    const arquivo = new File(["texto"], "fatura.pdf", { type: "application/pdf" });
    expect((await extrairPdf(arquivo)).motivo).toBe("arquivo_invalido");
    expect(fetchFalso).not.toHaveBeenCalled();
  });

  it("preserva a orientação e o limite da API quando há páginas demais", async () => {
    const falha = { erro: "Envie no máximo 3 páginas.", motivo: "pdf_muitas_paginas" };
    vi.stubGlobal("fetch", vi.fn(async () => resposta(422, falha)));
    const pdf = new File(["%PDF-1.7"], "fatura.pdf", { type: "application/pdf" });
    expect(await extrairPdf(pdf)).toEqual(falha);
  });

  it("trata 504 como tempo esgotado", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => resposta(504, {})));
    const pdf = new File(["%PDF-1.7"], "fatura.pdf", { type: "application/pdf" });
    const r = await extrairPdf(pdf);
    expect(r.motivo).toBe("tempo_esgotado");
  });
});

describe("compararValores", () => {
  it("mostra a diferença da fatura em relação ao cálculo, com sinal e centavos", () => {
    expect(compararValores("51.60", "51.59")).toEqual({ calculado: "51,60", fatura: "51,59", diferenca: "−0,01" });
    expect(compararValores("100", "100.50").diferenca).toBe("+0,50");
  });

  it("omite a diferença quando os valores são iguais ou não numéricos", () => {
    expect(compararValores("262", "262").diferenca).toBeUndefined();
    expect(compararValores("abc", "262").diferenca).toBeUndefined();
  });
});

describe("formatação de registro e relatório sem casas decimais artificiais", () => {
  it("normaliza calculado = 130.0000000; informado = 120.00 para formato brasileiro", () => {
    expect(formatarCalculoRegistro("calculado = 130.0000000; informado = 120.00", "Consumo medido"))
      .toBe("Valor calculado: 130,00 · Valor na fatura: 120,00");
    expect(formatarCalculoRegistro("calculado = 0.82672; informado = 0.82000000", "Tarifa TUSD+TE"))
      .toBe("Valor calculado: 0,82672 · Valor na fatura: 0,82000");
    expect(formatarCalculoRegistro("texto livre")).toBe("texto livre");
  });

  it("formata cálculo do registro e resposta à pergunta na exportação do relatório", () => {
    const decisao = paraDecisao({
      item: "Consumo medido",
      nivel: "A",
      descricao: "O consumo difere.",
      valor_esperado: "130.0000000",
      valor_cobrado: "120.00",
      registro: {
        regra_aplicada: "A2: soma das leituras",
        calculo: "calculado = 130.0000000; informado = 120.00",
      },
    }, 0);
    const texto = textoRelatorio(
      { ...DADOS_VAZIOS, distribuidora: "Neoenergia Brasília", grupoTarifario: "B1", mesReferencia: "06/2026", consumo: "120,00", total: "130,40" },
      [decisao],
      null,
      "O consumo confere?",
      {
        resposta: "- Consumo medido: Difere. (calculado: 130.0000000; informado: 120.00)",
        citacoes: [],
        abstencao: false,
        origem: "pesquisador_extrativo",
        motivo_abstencao: "",
        modo: "fatura",
      },
      null,
      "Aviso de limite.",
    );
    expect(texto).not.toContain("130.0000000");
    expect(texto).not.toContain("130,0000000");
    expect(texto).toContain("Cálculo: Valor calculado: 130,00 · Valor na fatura: 120,00");
    expect(texto).toContain("(calculado: 130,00; na fatura: 120,00)");
  });
});
