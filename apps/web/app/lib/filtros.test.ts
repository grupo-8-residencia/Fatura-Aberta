import { describe, expect, it } from "vitest";
import type { Decisao, Resultado } from "./api";
import { contarPorFiltro, filtrarDecisoes, passaFiltro, pedeAtencao } from "./filtros";

function decisao(chave: string, resultado: Resultado, nivel: Decisao["nivel"], extra = ""): Decisao {
  return { chave, titulo: chave, nivel, resultado, explicacao: `Explicação ${extra}`, fontes: [], explicacoes: [] };
}

const decisoes = [
  decisao("consumo", "Compatível", "A"),
  decisao("tarifa", "Divergência identificada", "B", "tarifa TUSD"),
  decisao("bandeira", "Compatível", "B"),
  decisao("icms", "Dados insuficientes", "A"),
  decisao("antigo", "Não foi possível concluir", "C"),
];

describe("filtrarDecisoes", () => {
  it("põe primeiro os achados que pedem atenção, mantendo a ordem da API em cada grupo", () => {
    expect(filtrarDecisoes(decisoes, "todos", "").map((d) => d.chave))
      .toEqual(["tarifa", "icms", "antigo", "consumo", "bandeira"]);
  });

  it("combina filtro e busca sem diferenciar maiúsculas", () => {
    expect(filtrarDecisoes(decisoes, "B", "TUSD").map((d) => d.chave)).toEqual(["tarifa"]);
    expect(filtrarDecisoes(decisoes, "A", "tusd")).toEqual([]);
  });
});

describe("contarPorFiltro", () => {
  it("conta quantos achados cada filtro mostra", () => {
    const contagem = contarPorFiltro(decisoes);
    expect(contagem.todos).toBe(5);
    expect(contagem.confere).toBe(2);
    expect(contagem.divergencia).toBe(1);
    expect(contagem.dados_insuficientes).toBe(2);
    expect(contagem.fora_do_escopo).toBe(0);
    expect(contagem.B).toBe(2);
  });
});

describe("passaFiltro e pedeAtencao", () => {
  it("conta o achado antigo sem conclusão como dados insuficientes", () => {
    expect(passaFiltro(decisoes[4], "dados_insuficientes")).toBe(true);
    expect(pedeAtencao(decisoes[4])).toBe(true);
    expect(pedeAtencao(decisoes[0])).toBe(false);
  });

  it("aceita o nível de uma explicação dentro do achado", () => {
    const comExplicacao = { ...decisoes[0], explicacoes: [decisao("c", "Compatível", "C")] };
    expect(passaFiltro(comExplicacao, "C")).toBe(true);
  });
});
