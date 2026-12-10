export type Destino = "fatura" | "conferencia" | "historico" | "ajuda";

export const DESTINOS: { id: Destino; rotulo: string }[] = [
  { id: "fatura", rotulo: "Fatura" },
  { id: "conferencia", rotulo: "Conferência" },
  { id: "historico", rotulo: "Histórico" },
  { id: "ajuda", rotulo: "Ajuda" },
];

export function destinoAtual(): Destino {
  const valor = new URLSearchParams(window.location.search).get("tela");
  return DESTINOS.find(({ id }) => id === valor)?.id ?? "fatura";
}

export function navegar(destino: Destino) {
  if (destino === destinoAtual()) return;
  const url = new URL(window.location.href);
  if (destino === "fatura") url.searchParams.delete("tela");
  else url.searchParams.set("tela", destino);
  url.hash = "";
  window.history.pushState(null, "", url);
  window.dispatchEvent(new Event("fatura-aberta:navegacao"));
}

export function observarDestino(atualizar: () => void) {
  window.addEventListener("popstate", atualizar);
  window.addEventListener("fatura-aberta:navegacao", atualizar);
  return () => {
    window.removeEventListener("popstate", atualizar);
    window.removeEventListener("fatura-aberta:navegacao", atualizar);
  };
}
