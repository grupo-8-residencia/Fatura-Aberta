export function ordenarHistorico<T extends { mesReferencia: string }>(itens: readonly T[]): T[] {
  return [...itens].sort((a, b) =>
    `${a.mesReferencia.slice(3)}${a.mesReferencia.slice(0, 2)}`.localeCompare(
      `${b.mesReferencia.slice(3)}${b.mesReferencia.slice(0, 2)}`));
}
