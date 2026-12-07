import type { Conferencia } from "../../estado/useConferencia";
import { pedeAtencao } from "../../lib/filtros";
import Instalacao from "../comum/Instalacao";
import { DadosDaFatura } from "../conferencia/ResumoDaFatura";
import type { Destino } from "./destinos";

/** Coluna lateral: em que etapa a pessoa está, quantos itens pedem atenção e os dados da fatura. */
export function ColunaResumo({ destino, c }: { destino: Destino; c: Conferencia }) {
  const pendencias = c.decisoes.filter(pedeAtencao).length;
  const mostrarDados = destino === "fatura" && (c.dados.distribuidora || c.dados.mesReferencia) ||
    destino === "conferencia" && c.etapa === "pronto";
  return (
    <aside className="summary-column" aria-label="Resumo">
      <section className="content-card summary-card" aria-labelledby="resumo-etapa-titulo">
        <h2 id="resumo-etapa-titulo">Resumo</h2>
        {destino === "fatura" ? (
          <>
            <p className="section-kicker">Etapa 1 de 2: confirmar dados</p>
            <p>{c.dados.distribuidora || c.dados.mesReferencia
              ? "Revise os campos lidos ou digitados antes da conferência."
              : "Nenhuma fatura enviada ainda. Comece com PDF, foto ou digitação."}</p>
          </>
        ) : destino === "conferencia" ? (
          <>
            <p className="section-kicker">Etapa 2 de 2: conferência</p>
            <p>{c.etapa === "pronto" ? "Resultado disponível para esta fatura." :
              c.etapa === "conferindo" ? "Conferência em andamento." :
                "Confirme os dados para ver a conferência."}</p>
            {c.etapa === "pronto" && (
              <p>{pendencias === 0 ? "Nenhum item pede atenção."
                : pendencias === 1 ? "1 item pede atenção. Ele aparece primeiro na lista."
                  : `${pendencias} itens pedem atenção. Eles aparecem primeiro na lista.`}</p>
            )}
            {c.etapa === "pronto" && <p className="summary-card-total">Total informado: <strong>{`R$ ${c.conferidos.total}`}</strong></p>}
          </>
        ) : destino === "historico" ? (
          <p>Nenhuma fatura fica guardada depois desta sessão.</p>
        ) : (
          <p>Os termos usados na fatura ficam no botão “Termos da fatura”, no topo da tela.</p>
        )}
      </section>
      {mostrarDados && <DadosDaFatura dados={destino === "conferencia" ? c.conferidos : c.dados} />}
      <Instalacao />
    </aside>
  );
}
