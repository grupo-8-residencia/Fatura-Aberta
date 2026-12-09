import {
  formatarCalculoRegistro,
  formatarData,
  RESULTADOS_SEM_CONCLUSAO,
  type Decisao,
  type RegistroAuditavel,
  type Resultado,
} from "../../lib/api";
import {
  ABSTENCAO_NAO_VALIDA,
  CANAIS_DISTRIBUIDORA,
  ORGAOS_PUBLICOS,
  ORIGEM_DIVERGENCIA,
  REFERENCIA_NAO_CONCLUI,
} from "../../lib/textos";
import { TextoComSiglas } from "../comum/Siglas";
import { Botao, SeloNivel } from "../comum/ui";

/** Um desenho por resultado, para a categoria não depender só do texto nem da cor. */
const MARCA_DO_RESULTADO: Record<Resultado, string> = {
  Compatível: "m6.5 10 2.25 2.25 4.75-4.75", // ✓
  "Divergência identificada": "M10 6.5v4M10 13.5v.25", // !
  "Verificação necessária": "M8 8.2a2 2 0 1 1 2.6 1.9c-.4.15-.6.5-.6.9v.7M10 13.6v.2", // ?
  "Dados insuficientes": "M6.5 10h.01M10 10h.01M13.5 10h.01", // …
  "Fora do escopo": "m6 14 8-8", // ⊘
  "Não foi possível concluir": "M6.5 10h7", // –
  "Referência normativa": "M10 9v4.5M10 6.5v.25", // i
};

function IconeResultado({ resultado }: { resultado: Resultado }) {
  return (
    <svg aria-hidden="true" viewBox="0 0 20 20" fill="none">
      <circle cx="10" cy="10" r="7.5" stroke="currentColor" />
      <path d={MARCA_DO_RESULTADO[resultado]} stroke="currentColor" />
    </svg>
  );
}

/** Uma cor por categoria (cada uma com contraste AA nos dois temas). */
function classeResultado(resultado: Resultado): string {
  switch (resultado) {
    case "Divergência identificada":
      return "decision-result--divergence";
    case "Verificação necessária":
    case "Referência normativa":
      return "decision-result--norma";
    case "Dados insuficientes":
    case "Não foi possível concluir":
      return "decision-result--inconclusive";
    case "Fora do escopo":
      return "decision-result--fora-escopo";
    default:
      return "";
  }
}

function ResultadoDoAchado({ resultado }: { resultado: Resultado }) {
  return (
    <p className={`decision-result ${classeResultado(resultado)}`}>
      <IconeResultado resultado={resultado} />
      <strong>{resultado}</strong>
    </p>
  );
}

function ListaFontes({ decisao }: { decisao: Decisao }) {
  return (
    <div className="decision-source">
      <strong>Fonte:</strong>{" "}
      {decisao.fontes.length === 0 ? (
        "dados informados nesta fatura."
      ) : (
        <ul>
          {decisao.fontes.map((c) => (
            <li key={`${c.ato}-${c.dispositivo}`}>
              <a href={c.url} target="_blank" rel="noreferrer">
                <TextoComSiglas>{c.ato}</TextoComSiglas>, <TextoComSiglas>{c.dispositivo}</TextoComSiglas>
              </a>
              , vigente desde {formatarData(c.vigencia_inicio)}
              {c.vigencia_fim ? ` até ${formatarData(c.vigencia_fim)}` : ""}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

function RegistroDoAchado({ registro, titulo }: { registro: RegistroAuditavel; titulo: string }) {
  return (
    <details className="decision-registro">
      <summary>Registro da conferência</summary>
      <p>
        <strong>Regra aplicada:</strong> <TextoComSiglas>{registro.regra_aplicada}</TextoComSiglas>
      </p>
      {registro.calculo && (
        <p>
          <strong>Cálculo:</strong> <TextoComSiglas>{formatarCalculoRegistro(registro.calculo, titulo)}</TextoComSiglas>
        </p>
      )}
      {registro.data_consulta && (
        <p>
          <strong>Tabela consultada em:</strong> {formatarData(registro.data_consulta)}
        </p>
      )}
      {registro.limitacoes && registro.limitacoes.length > 0 && (
        <>
          <p>
            <strong>Limitações:</strong>
          </p>
          <ul>
            {registro.limitacoes.map((limitacao) => (
              <li key={limitacao}><TextoComSiglas>{limitacao}</TextoComSiglas></li>
            ))}
          </ul>
        </>
      )}
    </details>
  );
}

/** Um achado da conferência: resultado com ícone e texto, nível, valores, registro e fontes. */
export function CartaoDecisao({
  decisao,
  revisado,
  pedidoPreparado,
  aoPedir,
  aoRevisar,
}: {
  decisao: Decisao;
  revisado: boolean;
  pedidoPreparado: boolean;
  aoPedir: () => void;
  aoRevisar: (revisado: boolean) => void;
}) {
  const semConclusao = RESULTADOS_SEM_CONCLUSAO.includes(decisao.resultado);
  const diverge = decisao.resultado === "Divergência identificada";
  return (
    <article className={`decision-card ${revisado ? "decision-card--reviewed" : ""}`}>
      <div className="decision-card-heading">
        <h3><TextoComSiglas>{decisao.titulo}</TextoComSiglas></h3>
        <SeloNivel nivel={decisao.nivel} />
      </div>
      <ResultadoDoAchado resultado={decisao.resultado} />
      <p className="decision-explanation"><TextoComSiglas>{decisao.explicacao}</TextoComSiglas></p>
      {decisao.valores && <p className="decision-values"><TextoComSiglas>{decisao.valores}</TextoComSiglas></p>}
      {decisao.registro && <RegistroDoAchado registro={decisao.registro} titulo={decisao.titulo} />}
      {(diverge || semConclusao) && (
        <div className="decision-guidance">
          {(diverge || decisao.nivel !== "B") && (
            <p>{diverge ? ORIGEM_DIVERGENCIA : ABSTENCAO_NAO_VALIDA}</p>
          )}
          <p>{CANAIS_DISTRIBUIDORA}</p>
          <p>{ORGAOS_PUBLICOS}</p>
        </div>
      )}
      <ListaFontes decisao={decisao} />
      {decisao.explicacoes.length > 0 && (
        <section className="agent-explanations" aria-label={`Explicação dos agentes sobre ${decisao.titulo}`}>
          <h4>Explicação dos agentes</h4>
          {decisao.explicacoes.map((e) => (
            <div className="agent-explanation" key={e.chave}>
              <div className="agent-explanation-heading">
                <SeloNivel nivel={e.nivel} />
                <ResultadoDoAchado resultado={e.resultado} />
              </div>
              <p className="decision-explanation"><TextoComSiglas>{e.explicacao}</TextoComSiglas></p>
              <ListaFontes decisao={e} />
              {e.resultado === "Referência normativa" && (
                <p className="decision-values">{REFERENCIA_NAO_CONCLUI}</p>
              )}
            </div>
          ))}
        </section>
      )}
      <div className="decision-actions">
        {(diverge || semConclusao) && (
          <Botao variante="secondary" onClick={(evento) => {
            evento.currentTarget.focus({ preventScroll: true });
            aoPedir();
          }}>
            Pedir esclarecimento
          </Botao>
        )}
        <Botao
          variante="secondary"
          className="review-toggle"
          aria-pressed={revisado}
          onClick={() => aoRevisar(!revisado)}
        >
          <span aria-hidden="true" className="review-toggle-mark">{revisado ? "✓" : ""}</span>
          Marcar como revisado
        </Botao>
      </div>
      {pedidoPreparado && (
        <p className="request-feedback">Minuta de pedido de esclarecimento preparada para revisão.</p>
      )}
    </article>
  );
}
