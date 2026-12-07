import type { Conferencia } from "../../estado/useConferencia";
import { pedeAtencao } from "../../lib/filtros";
import { Faisca, type EstadoFaisca } from "../comum/Faisca";
import Instalacao from "../comum/Instalacao";
import { DadosDaFatura } from "../conferencia/ResumoDaFatura";
import type { Destino } from "./destinos";

function dicaDoFaisca(destino: Destino, c: Conferencia): { estado: EstadoFaisca; mensagem: string } {
  if (destino === "historico") return { estado: "idle", mensagem: "Nada fica guardado por aqui." };
  if (destino === "ajuda") return { estado: "guiding", mensagem: "Abra o Guia do Faísca quando precisar." };
  if (destino === "fatura") return { estado: "idle", mensagem: "Comece confirmando os dados da fatura." };
  const haPendencias = c.decisoes.some(pedeAtencao);
  const estado: EstadoFaisca = c.etapa === "erro" ? "alert" : c.etapa === "conferindo" ? "thinking"
    : haPendencias ? "guiding" : c.decisoes.length ? "happy" : "idle";
  const mensagem = c.etapa === "erro" ? "Não consegui conferir agora."
    : haPendencias ? "Veja os itens destacados."
      : c.decisoes.length ? "Os itens conferidos são compatíveis." : "Confirme a fatura para ver a conferência.";
  return { estado, mensagem };
}

/** Coluna lateral: em que etapa a pessoa está, os dados da fatura e a dica do Faísca. */
export function ColunaResumo({ destino, c }: { destino: Destino; c: Conferencia }) {
  const dica = dicaDoFaisca(destino, c);
  const mostrarDados = destino === "fatura" && (c.dados.distribuidora || c.dados.mesReferencia) ||
    destino === "conferencia" && c.etapa === "pronto";
  return (
    <aside className="summary-column" aria-label="Resumo e dicas">
      <section className="content-card summary-card" aria-labelledby="resumo-etapa-titulo">
        <h2 id="resumo-etapa-titulo">Resumo</h2>
        {destino === "fatura" ? (
          <>
            <p className="section-kicker">Etapa 1 de 2 · confirmar dados</p>
            <p>{c.dados.distribuidora || c.dados.mesReferencia
              ? "Revise os campos lidos ou digitados antes da conferência."
              : "Nenhuma fatura enviada ainda. Comece com PDF, foto ou digitação."}</p>
          </>
        ) : destino === "conferencia" ? (
          <>
            <p className="section-kicker">Etapa 2 de 2 · conferência</p>
            <p>{c.etapa === "pronto" ? "Resultado disponível para esta fatura." :
              c.etapa === "conferindo" ? "Conferência em andamento." :
                "Confirme os dados para ver a conferência."}</p>
            {c.etapa === "pronto" && <p className="summary-card-total">Total informado: <strong>{`R$ ${c.conferidos.total}`}</strong></p>}
          </>
        ) : destino === "historico" ? (
          <p>Nenhuma fatura fica guardada depois desta sessão.</p>
        ) : (
          <p>Consulte o guia para entender cada etapa da conferência.</p>
        )}
      </section>
      {mostrarDados && <DadosDaFatura dados={destino === "conferencia" ? c.conferidos : c.dados} />}
      <section className="mascot-card" aria-labelledby="dica-titulo">
        <h2 id="dica-titulo">Dica do Faísca</h2>
        <Faisca estado={dica.estado} mensagem={dica.mensagem} />
      </section>
      <Instalacao />
    </aside>
  );
}
