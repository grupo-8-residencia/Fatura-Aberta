import { describe, expect, it } from "vitest";
import { DADOS_VAZIOS, type Decisao } from "../lib/api";
import { DADOS_EXEMPLO } from "../lib/campos";
import { ESTADO_INICIAL, reduzir, temDadosParaConfirmar, type EstadoConferencia } from "./conferencia";

const decisao: Decisao = {
  chave: "consumo",
  titulo: "Consumo",
  nivel: "A",
  resultado: "Compatível",
  explicacao: "O consumo confere com as leituras.",
  fontes: [],
  explicacoes: [],
};

function pronto(): EstadoConferencia {
  const exemplo = reduzir(ESTADO_INICIAL, { tipo: "carregarExemplo" });
  const conferindo = reduzir(exemplo, { tipo: "conferenciaIniciada" });
  return reduzir(conferindo, {
    tipo: "conferenciaConcluida",
    decisoes: [decisao],
    conferidos: DADOS_EXEMPLO,
    aviso: null,
    pergunta: "",
  });
}

describe("reduzir", () => {
  it("percorre as etapas editando → conferindo → pronto", () => {
    const exemplo = reduzir(ESTADO_INICIAL, { tipo: "carregarExemplo" });
    expect(exemplo.etapa).toBe("editando");
    expect(exemplo.exemplo).toBe(true);
    expect(reduzir(exemplo, { tipo: "conferenciaIniciada" }).etapa).toBe("conferindo");
    const fim = pronto();
    expect(fim.etapa).toBe("pronto");
    expect(fim.decisoes).toEqual([decisao]);
  });

  it("registra a falha da conferência com a mensagem", () => {
    const erro = reduzir(pronto(), { tipo: "conferenciaFalhou", mensagem: "A API não respondeu." });
    expect(erro.etapa).toBe("erro");
    expect(erro.erroConferencia).toBe("A API não respondeu.");
  });

  it("invalida os cartões quando um dado muda e troca a rodada", () => {
    const antes = pronto();
    const depois = reduzir(antes, { tipo: "mudarDados", mudar: (d) => ({ ...d, bandeira: "Verde" }) });
    expect(depois.etapa).toBe("editando");
    expect(depois.decisoes).toEqual([]);
    expect(depois.conferidos).toBe(DADOS_VAZIOS);
    expect(depois.exemplo).toBe(false);
    expect(depois.rodada).toBe(antes.rodada + 1);
  });

  it("retirar o consentimento descarta o arquivo e os resultados", () => {
    const arquivo = new File(["%PDF"], "fatura.pdf", { type: "application/pdf" });
    let e = reduzir(pronto(), { tipo: "consentir", valor: true });
    e = reduzir(e, { tipo: "selecionarArquivo", entrada: { arquivo, tipo: "pdf" } });
    e = reduzir(e, { tipo: "consentir", valor: false });
    expect(e.consentimento).toBe(false);
    expect(e.arquivo).toBeNull();
    expect(e.decisoes).toEqual([]);
  });

  it("marca e desmarca um achado como revisado sem duplicar", () => {
    let e = reduzir(pronto(), { tipo: "revisar", chave: "consumo", revisado: true });
    e = reduzir(e, { tipo: "revisar", chave: "consumo", revisado: true });
    expect(e.revisados).toEqual(["consumo"]);
    expect(reduzir(e, { tipo: "revisar", chave: "consumo", revisado: false }).revisados).toEqual([]);
  });

  it("guarda os pedidos preparados e fecha a gaveta sem esquecê-los", () => {
    let e = reduzir(pronto(), { tipo: "abrirPedido", decisao });
    e = reduzir(e, { tipo: "abrirPedido", decisao });
    expect(e.preparados).toEqual(["consumo"]);
    e = reduzir(e, { tipo: "fecharPedido" });
    expect(e.pedido).toBeNull();
    expect(e.preparados).toEqual(["consumo"]);
  });

  it("limpa filtros e busca juntos", () => {
    let e = reduzir(pronto(), { tipo: "filtrar", filtro: "A" });
    e = reduzir(e, { tipo: "buscar", texto: "consumo" });
    e = reduzir(e, { tipo: "limparFiltros" });
    expect(e.filtro).toBe("todos");
    expect(e.busca).toBe("");
  });

  it("limpar volta ao estado inicial com nova rodada", () => {
    const antes = pronto();
    const limpo = reduzir(antes, { tipo: "limpar" });
    expect({ ...limpo, rodada: 0 }).toEqual(ESTADO_INICIAL);
    expect(limpo.rodada).toBe(antes.rodada + 1);
  });
});

describe("temDadosParaConfirmar", () => {
  it("só mostra o formulário quando há dados ou a pessoa escolheu digitar", () => {
    expect(temDadosParaConfirmar(ESTADO_INICIAL)).toBe(false);
    expect(temDadosParaConfirmar(reduzir(ESTADO_INICIAL, { tipo: "digitar" }))).toBe(true);
    expect(temDadosParaConfirmar(reduzir(ESTADO_INICIAL, { tipo: "carregarExemplo" }))).toBe(true);
  });
});
