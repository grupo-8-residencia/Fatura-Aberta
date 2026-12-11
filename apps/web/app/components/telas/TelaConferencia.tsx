"use client";

import { useMemo, useState, type RefObject } from "react";
import type { Conferencia } from "../../estado/useConferencia";
import type { Decisao } from "../../lib/api";
import { contarPorFiltro, filtrarDecisoes } from "../../lib/filtros";
import { AVISO_RESULTADO } from "../../lib/textos";
import { Faisca } from "../comum/Faisca";
import { Botao } from "../comum/ui";
import { AcoesConferencia } from "../conferencia/AcoesConferencia";
import { BuscaEFiltros, type Visao } from "../conferencia/BuscaEFiltros";
import { CartaoDecisao } from "../conferencia/CartaoDecisao";
import { RespostaPergunta } from "../conferencia/RespostaPergunta";
import { ItensConferidos } from "../conferencia/ResumoDaFatura";

/** Etapa 2: os cartões de decisão, a resposta à pergunta e o relatório. */
export function TelaConferencia({
  c,
  online,
  visao,
  aoMudarVisao,
  tituloRef,
  aoEditar,
  aoConferir,
  aoPedirLimpar,
  aoBaixar,
  aoImprimir,
  aoCompartilhar,
  aoAbrirPedido,
}: {
  c: Conferencia;
  online: boolean;
  visao: Visao;
  aoMudarVisao: (visao: Visao) => void;
  tituloRef: RefObject<HTMLHeadingElement | null>;
  aoEditar: () => void;
  aoConferir: () => void;
  aoPedirLimpar: () => void;
  aoBaixar: () => void;
  aoImprimir: () => void;
  aoCompartilhar?: () => Promise<void>;
  aoAbrirPedido: (decisao: Decisao) => void;
}) {
  const visiveis = useMemo(() => filtrarDecisoes(c.decisoes, c.filtro, c.busca), [c.decisoes, c.filtro, c.busca]);
  const contagem = useMemo(() => contarPorFiltro(c.decisoes), [c.decisoes]);
  const revisados = c.decisoes.filter((d) => c.revisados.includes(d.chave)).length;
  const limparFiltros = () => c.despachar({ tipo: "limparFiltros" });
  const [mostrarLegenda, setMostrarLegenda] = useState(false);

  return (
    <>
      <div className={c.etapa === "pronto" ? "page-heading page-heading--resultado" : "page-heading"}>
        {c.etapa === "pronto" && <p className="eyebrow">Fatura de {c.conferidos.mesReferencia}</p>}
        <h1 ref={tituloRef} tabIndex={-1}>
          Conferência
        </h1>
        {c.etapa === "pronto" && (
          <a className="atalho-checagens" href="#decisoes-titulo" onClick={(evento) => {
            evento.preventDefault();
            const titulo = document.getElementById("decisoes-titulo");
            titulo?.focus({ preventScroll: true });
            titulo?.scrollIntoView({ block: "start" });
          }}>Ver checagens ({visiveis.length})</a>
        )}
        <p>O que foi possível verificar, item por item.</p>
        {c.etapa === "pronto" && (
          <AcoesConferencia
            aoBaixar={aoBaixar}
            aoEditar={aoEditar}
            aoImprimir={aoImprimir}
            aoCompartilhar={aoCompartilhar}
            aoLimpar={aoPedirLimpar}
          />
        )}
      </div>

      {c.etapa === "editando" && (
        <section className="content-card standalone-state">
          <h2>Nenhuma conferência ainda</h2>
          <Faisca estado="idle" mensagem="Confirme os dados da fatura para começar." />
          <Botao onClick={aoEditar}>Confirmar dados</Botao>
        </section>
      )}

      {c.etapa === "conferindo" && (
        <section className="content-card standalone-state">
          <h2>Conferindo</h2>
          <Faisca estado="thinking" mensagem="Estou comparando cada valor com as regras da ANEEL." />
          <p role="status">Calculando os valores da fatura. Isso leva alguns segundos.</p>
          <Botao variante="secondary" onClick={() => {
            c.invalidar();
            aoEditar();
          }}>
            Cancelar conferência
          </Botao>
        </section>
      )}

      {c.etapa === "erro" && (
        <section className="content-card standalone-state" role="alert">
          <h2>Falha na conferência</h2>
          <Faisca estado="alert" mensagem={c.erroConferencia} />
          <div className="heading-actions">
            <Botao onClick={aoConferir} disabled={!online}>
              Tentar novamente
            </Botao>
            <Botao variante="secondary" onClick={aoEditar}>
              Revisar campos
            </Botao>
          </div>
        </section>
      )}

      {c.etapa === "pronto" && (
        <>
          {c.aviso && (
            <p className="api-notice" role="status">
              {c.aviso}
            </p>
          )}
          <RespostaPergunta
            perguntando={c.perguntando}
            resposta={c.resposta}
            erro={c.erroPergunta}
            temDivergencia={c.decisoes.some((decisao) => decisao.resultado === "Divergência identificada")}
            online={online}
            aoTentarNovamente={() => void c.tentarPerguntaNovamente()}
          />
          <BuscaEFiltros
            busca={c.busca}
            filtro={c.filtro}
            visao={visao}
            encontrados={visiveis.length}
            contagem={contagem}
            aoBuscar={(texto) => c.despachar({ tipo: "buscar", texto })}
            aoFiltrar={(filtro) => c.despachar({ tipo: "filtrar", filtro })}
            aoLimpar={limparFiltros}
            aoMudarVisao={aoMudarVisao}
          />

          <section className="decisions-section" aria-labelledby="decisoes-titulo">
            <h2 id="decisoes-titulo" tabIndex={-1}>Cartões de decisão</h2>
            <p className="aviso-conformidade">{AVISO_RESULTADO}</p>
            <button className="legend-toggle-mobile" type="button" aria-expanded={mostrarLegenda}
              aria-controls="legenda-conferencia" onClick={() => setMostrarLegenda(!mostrarLegenda)}>
              Entender os níveis A, B e C
            </button>
            <p id="legenda-conferencia" className="level-legend" data-aberto={mostrarLegenda}>
              <strong>Legenda:</strong> A é conta com os dados da fatura; B compara com a
              tabela oficial da <abbr title="Agência Nacional de Energia Elétrica">ANEEL</abbr>; C é a análise complementar: referência normativa sobre
              o item ou abstenção, quando os dados não permitem concluir. A referência
              isolada não conclui sobre a legalidade e não muda o resultado do nível A.
            </p>
            <p className="review-progress" aria-live="polite">
              {revisados} de {c.decisoes.length} {c.decisoes.length === 1 ? "checagem revisada" : "checagens revisadas"}.
            </p>
            <div className={`decision-list decision-list--${visao}`}>
              {visiveis.map((d) => (
                <CartaoDecisao
                  key={d.chave}
                  decisao={d}
                  revisado={c.revisados.includes(d.chave)}
                  pedidoPreparado={c.preparados.includes(d.chave)}
                  aoPedir={() => aoAbrirPedido(d)}
                  aoRevisar={(revisado) => c.despachar({ tipo: "revisar", chave: d.chave, revisado })}
                />
              ))}
              {visiveis.length === 0 && (
                <div className="empty-search-result">
                  <h3>Filtro sem resultado</h3>
                  <Faisca estado="thinking" mensagem="Não encontrei checagens com estes filtros." />
                  <Botao variante="secondary" onClick={limparFiltros}>
                    Limpar filtros
                  </Botao>
                </div>
              )}
            </div>
          </section>
          <ItensConferidos dados={c.conferidos} />
        </>
      )}
    </>
  );
}
