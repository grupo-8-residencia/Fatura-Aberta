"use client";

import { useState } from "react";
import { FILTROS, type Filtro } from "../../lib/filtros";
import { Botao } from "../comum/ui";

export type Visao = "compacta" | "detalhada";

const GRUPOS: { titulo: string; ids: Filtro[] }[] = [
  { titulo: "Por resultado", ids: ["todos", "confere", "divergencia", "verificacao", "dados_insuficientes", "fora_do_escopo"] },
  { titulo: "Por nível de evidência", ids: ["A", "B", "C"] },
];

const ROTULO = Object.fromEntries(FILTROS.map(({ id, rotulo }) => [id, rotulo])) as Record<Filtro, string>;

/**
 * Busca por texto, filtros por resultado e por nível e o modo de visualização. Cada filtro mostra
 * quantos cartões vai exibir; filtros sem cartão ficam fora da lista.
 */
export function BuscaEFiltros({
  busca,
  filtro,
  visao,
  encontrados,
  contagem,
  aoBuscar,
  aoFiltrar,
  aoLimpar,
  aoMudarVisao,
}: {
  busca: string;
  filtro: Filtro;
  visao: Visao;
  encontrados: number;
  contagem: Record<Filtro, number>;
  aoBuscar: (texto: string) => void;
  aoFiltrar: (filtro: Filtro) => void;
  aoLimpar: () => void;
  aoMudarVisao: (visao: Visao) => void;
}) {
  const filtrando = filtro !== "todos" || busca.trim() !== "";
  const [aberto, setAberto] = useState(false);
  return (
    <section className="content-card search-controls" aria-labelledby="busca-titulo">
      <h2 id="busca-titulo">
        <span className="search-title-desktop">Encontre uma checagem</span>
        <button type="button" className="search-toggle-mobile" aria-expanded={aberto}
          aria-controls="painel-filtros" onClick={() => setAberto(!aberto)}>
          {filtrando ? "Busca e filtros ativos" : "Buscar e filtrar"}
        </button>
      </h2>
      <div id="painel-filtros" className="search-panel" data-aberto={aberto}>
        <div className="search-field">
          <label htmlFor="busca">Buscar nas checagens</label>
          <div className="search-input-wrap">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" aria-hidden="true">
              <circle cx="10.8" cy="10.8" r="6.8" />
              <path d="m16 16 5 5" />
            </svg>
            <input
              id="busca"
              className="input"
              type="search"
              value={busca}
              onChange={(e) => aoBuscar(e.target.value)}
              aria-describedby="busca-ajuda contagem"
            />
          </div>
          <span className="field-hint" id="busca-ajuda">
            Digite uma palavra, como ICMS ou bandeira.
          </span>
        </div>
        {GRUPOS.map((grupo) => {
          const visiveis = grupo.ids.filter((id) => id === "todos" || id === filtro || contagem[id] > 0);
          return (
            <div className="filter-group" role="group" aria-labelledby={`filtro-${grupo.ids[0]}`} key={grupo.titulo}>
              <p className="filter-group-title" id={`filtro-${grupo.ids[0]}`}>{grupo.titulo}</p>
              <div className="filter-row">
                {visiveis.map((id) => (
                  <button
                    key={id}
                    type="button"
                    className="filter-chip"
                    aria-pressed={filtro === id}
                    onClick={() => aoFiltrar(id)}
                  >
                    {ROTULO[id]} <span className="filter-count">({contagem[id]})</span>
                  </button>
                ))}
              </div>
            </div>
          );
        })}
        <div className="search-actions">
          {filtrando && (
            <Botao variante="secondary" onClick={aoLimpar}>
              Limpar filtros
            </Botao>
          )}
          <div className="view-toggle" role="group" aria-label="Modo de visualização">
            {(["compacta", "detalhada"] as Visao[]).map((v) => (
              <button key={v} type="button" aria-pressed={visao === v} onClick={() => aoMudarVisao(v)}>
                Visão {v}
              </button>
            ))}
          </div>
        </div>
      </div>
      <p id="contagem" className="results-count" aria-live="polite">
        {encontrados} {encontrados === 1 ? "checagem encontrada" : "checagens encontradas"}.
      </p>
    </section>
  );
}
