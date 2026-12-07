import { describe, expect, it } from "vitest";
import { formatarTextoResposta, organizarResposta } from "./resposta";

// Resposta real de /perguntar com a fatura sintética da demonstração (modo fatura, Ollama local).
const RESPOSTA_FATURA = [
  "Pergunta recebida: “Como o consumo desta fatura deve ser ajustado se o intervalo entre leituras passar de 33 dias?”",
  "Dados da fatura confirmada: mês 06/2026, consumo 120.00 kWh, total R$ 130,40.",
  "Conferência do motor determinístico:",
  "- Consumo medido: As diferenças de leitura, ajustadas pelas constantes dos medidores, conferem com o consumo informado. (calculado: 120.0000000; informado: 120.00)",
  "Fundamentação normativa:",
  "Afirmações conferidas com os dispositivos vigentes na data de referência:",
  "- Casos em que o consumo passar do limite máximo de 33 dias: proporcionalizar o consumo registrado pelo número máximo de dias permitido, ajustando a leitura atual ao consumo resultante. (REN ANEEL nº 1.000/2021, art. 285 (vigência: 2022-01-03))",
  "Isto é o texto da norma; a aplicação ao seu caso depende dos dados da fatura.",
].join("\n");

describe("organizarResposta", () => {
  it("separa pergunta, conclusão do motor, fundamentação e nota", () => {
    const r = organizarResposta(RESPOSTA_FATURA);
    expect(r.pergunta).toBe(
      "Como o consumo desta fatura deve ser ajustado se o intervalo entre leituras passar de 33 dias?",
    );
    expect(r.resumo).toEqual({
      rotulo: "Consumo medido",
      texto: "As diferenças de leitura, ajustadas pelas constantes dos medidores, conferem com o consumo informado.",
      valores: "Valor calculado: 120,00 · Valor na fatura: 120,00",
    });
    expect(r.blocos).toEqual([
      { tipo: "paragrafo", texto: "Dados da fatura confirmada: mês 06/2026, consumo 120,00 kWh, total R$ 130,40." },
      { tipo: "titulo", texto: "Fundamentação normativa" },
      { tipo: "paragrafo", texto: "Afirmações conferidas com os dispositivos vigentes na data de referência:" },
      {
        tipo: "lista",
        conferencia: false,
        itens: [
          {
            texto:
              "Casos em que o consumo passar do limite máximo de 33 dias: proporcionalizar o consumo registrado pelo número máximo de dias permitido, ajustando a leitura atual ao consumo resultante.",
            fonte: "REN ANEEL nº 1.000/2021, art. 285 (vigência desde 03/01/2022)",
          },
        ],
      },
      { tipo: "nota", texto: "Isto é o texto da norma; a aplicação ao seu caso depende dos dados da fatura." },
    ]);
  });

  it("mostra o intervalo inteiro de vigência da fonte", () => {
    const texto = [
      "Fundamentação normativa:",
      "Afirmações conferidas com os dispositivos vigentes na data de referência:",
      "- Confira as tarifas do período. (REH ANEEL nº 3.614/2026, art. 3º (vigência: 2026-10-22 a 2027-10-21))",
    ].join("\n");
    expect(organizarResposta(texto).blocos).toContainEqual({
      tipo: "lista",
      conferencia: false,
      itens: [{
        texto: "Confira as tarifas do período.",
        fonte: "REH ANEEL nº 3.614/2026, art. 3º (vigência de 22/10/2026 a 21/10/2027)",
      }],
    });
  });

  it("preserva a diferença do consumo no resultado e o valor confirmado", () => {
    const texto = [
      "Dados da fatura confirmada: mês 06/2026, consumo 120.0010 kWh, total R$ 130,40.",
      "Conferência do motor determinístico:",
      "- Consumo medido: O consumo calculado difere do valor informado. (calculado: 120.0000000; informado: 120.0010)",
    ].join("\n");
    const resposta = organizarResposta(texto);
    expect(resposta.resumo?.valores).toBe("Valor calculado: 120,000 · Valor na fatura: 120,001");
    expect(resposta.blocos).toContainEqual({
      tipo: "paragrafo",
      texto: "Dados da fatura confirmada: mês 06/2026, consumo 120,001 kWh, total R$ 130,40.",
    });
  });

  it("preserva os valores e as expressões de uma transcrição literal da norma", () => {
    const trecho = "REN ANEEL, art. 1º: “O limite é o consumo 120.001 kWh (vigência: 2026-01-01).”";
    const texto = [
      "Fundamentação normativa:",
      "Dispositivos vigentes recuperados (trechos literais, sem interpretação):",
      `- ${trecho}`,
    ].join("\n");
    expect(organizarResposta(texto).blocos).toContainEqual({
      tipo: "lista", conferencia: false, itens: [{ texto: trecho }],
    });
  });

  it("mantém a lista da conferência quando o motor traz mais de um item", () => {
    const texto = [
      "Conferência do motor determinístico:",
      "- Consumo medido: Confere. (calculado: 120.0000000; informado: 120.00)",
      "- Tarifa TUSD+TE: Difere da tabela oficial consultada. (calculado: 0.82672; informado: 0.82000000)",
    ].join("\n");
    const r = organizarResposta(texto);
    expect(r.resumo).toBeUndefined();
    expect(r.blocos[0]).toEqual({ tipo: "titulo", texto: "Conferência do motor determinístico" });
    expect(r.blocos[1]).toMatchObject({ tipo: "lista", conferencia: true });
    const lista = r.blocos[1];
    expect(lista.tipo === "lista" && lista.itens[1]).toEqual({
      rotulo: "Tarifa TUSD+TE",
      texto: "Difere da tabela oficial consultada.",
      valores: "Valor calculado: 0,82672 · Valor na fatura: 0,82000",
    });
  });

  it("transforma o cabeçalho com texto na mesma linha em título e parágrafo", () => {
    const r = organizarResposta(
      "Fundamentação normativa: sem dispositivo vigente no corpus para este ponto (fora_do_corpus); cabe pedido de esclarecimento à distribuidora.",
    );
    expect(r.blocos).toEqual([
      { tipo: "titulo", texto: "Fundamentação normativa" },
      {
        tipo: "paragrafo",
        texto: "sem dispositivo vigente no corpus para este ponto (fora_do_corpus); cabe pedido de esclarecimento à distribuidora.",
      },
    ]);
  });

  it("não perde texto fora do padrão: cada linha vira parágrafo", () => {
    const texto = "Dados insuficientes para responder com segurança. Confirme os campos.\nEm resumo: procure a distribuidora.";
    expect(organizarResposta(texto).blocos).toEqual([
      { tipo: "paragrafo", texto: "Dados insuficientes para responder com segurança. Confirme os campos." },
      { tipo: "paragrafo", texto: "Em resumo: procure a distribuidora." },
    ]);
  });

  it("reconhece a pergunta curta das respostas normativas", () => {
    const r = organizarResposta("Pergunta: Qual o prazo de leitura?\nO que a norma diz, ponto a ponto:\n- Texto. [REN 1.000, art. 285]");
    expect(r.pergunta).toBe("Qual o prazo de leitura?");
    expect(r.blocos[0]).toEqual({ tipo: "titulo", texto: "O que a norma diz, ponto a ponto" });
  });
});

describe("formatarTextoResposta", () => {
  it("formata consumo, valores do motor e vigência sem tocar em números de atos", () => {
    expect(formatarTextoResposta("consumo 1234.5 kWh, REN ANEEL nº 1.000/2021 (vigência: 2022-01-03)")).toBe(
      "consumo 1.234,50 kWh, REN ANEEL nº 1.000/2021 (vigência desde 03/01/2022)",
    );
    expect(formatarTextoResposta("x (calculado: 14.334; informado: 14.33)")).toBe("x (calculado: 14,334; na fatura: 14,330)");
  });
});
