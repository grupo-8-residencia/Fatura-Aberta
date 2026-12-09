export type Destino = "fatura" | "conferencia" | "historico" | "ajuda";

export const DESTINOS: { id: Destino; rotulo: string }[] = [
  { id: "fatura", rotulo: "Fatura" },
  { id: "conferencia", rotulo: "Conferência" },
  { id: "historico", rotulo: "Histórico" },
  { id: "ajuda", rotulo: "Ajuda" },
];
