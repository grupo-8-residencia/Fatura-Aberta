import { RESULTADOS_SEM_CONCLUSAO, type Decisao } from "./api";

export type Filtro =
  | "todos"
  | "confere"
  | "divergencia"
  | "verificacao"
  | "dados_insuficientes"
  | "fora_do_escopo"
  | "A"
  | "B"
  | "C";

export const FILTROS: { id: Filtro; rotulo: string }[] = [
  { id: "todos", rotulo: "Todos" },
  { id: "confere", rotulo: "Compatível" },
  { id: "divergencia", rotulo: "Divergência" },
  { id: "verificacao", rotulo: "Verificação necessária" },
  { id: "dados_insuficientes", rotulo: "Dados insuficientes" },
  { id: "fora_do_escopo", rotulo: "Fora do escopo" },
  { id: "A", rotulo: "Nível A" },
  { id: "B", rotulo: "Nível B" },
  { id: "C", rotulo: "Nível C" },
];

export function passaFiltro(d: Decisao, filtro: Filtro): boolean {
  if (filtro === "todos") return true;
  if (filtro === "confere") return d.resultado === "Compatível";
  if (filtro === "divergencia") return d.resultado === "Divergência identificada";
  if (filtro === "verificacao") return d.resultado === "Verificação necessária";
  // Achado antigo, sem categoria, que se absteve: entra em "Dados insuficientes".
  if (filtro === "dados_insuficientes")
    return d.resultado === "Dados insuficientes" || d.resultado === "Não foi possível concluir";
  if (filtro === "fora_do_escopo") return d.resultado === "Fora do escopo";
  return d.nivel === filtro || d.explicacoes.some((e) => e.nivel === filtro);
}

function textoBusca(d: Decisao): string {
  return [d, ...d.explicacoes]
    .map((x) => `${x.titulo} ${x.resultado} ${x.explicacao}`)
    .join(" ")
    .toLocaleLowerCase("pt-BR");
}

/**
 * Cartões que passam no filtro e contêm o termo buscado (sem diferenciar maiúsculas). Os que pedem
 * atenção vêm primeiro; dentro de cada grupo, vale a ordem da API.
 */
export function filtrarDecisoes(decisoes: Decisao[], filtro: Filtro, busca: string): Decisao[] {
  const termo = busca.trim().toLocaleLowerCase("pt-BR");
  const filtradas = !termo && filtro === "todos"
    ? decisoes
    : decisoes.filter((d) => passaFiltro(d, filtro) && (!termo || textoBusca(d).includes(termo)));
  return [...filtradas.filter(pedeAtencao), ...filtradas.filter((d) => !pedeAtencao(d))];
}

/** Quantos cartões cada filtro mostra, para a pessoa saber antes de clicar. */
export function contarPorFiltro(decisoes: Decisao[]): Record<Filtro, number> {
  return Object.fromEntries(
    FILTROS.map(({ id }) => [id, decisoes.filter((d) => passaFiltro(d, id)).length]),
  ) as Record<Filtro, number>;
}

export function pedeAtencao(d: Decisao): boolean {
  return d.resultado === "Divergência identificada" || RESULTADOS_SEM_CONCLUSAO.includes(d.resultado);
}
