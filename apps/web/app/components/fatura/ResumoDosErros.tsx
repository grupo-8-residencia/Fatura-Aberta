import type { Erros } from "../../lib/validacao";

/** Abre a seção recolhida que contém o campo e põe o foco nele. */
export function focarCampo(id: string) {
  const campo = document.getElementById(id);
  const secao = campo?.closest("details");
  if (secao) secao.open = true;
  campo?.focus();
}

/** Lista dos erros no topo do formulário, cada um levando ao campo (WCAG 3.3.1). */
export function ResumoDosErros({ erros }: { erros: Erros }) {
  const ids = Object.keys(erros);
  if (ids.length === 0) return null;
  return (
    <div className="error-summary" aria-labelledby="resumo-erros-titulo">
      <h3 id="resumo-erros-titulo">
        Revise {ids.length === 1 ? "1 campo" : `${ids.length} campos`} antes de continuar
      </h3>
      <ul>
        {ids.map((id) => (
          <li key={id}>
            <a href={`#${id}`} onClick={(evento) => {
              evento.preventDefault();
              focarCampo(id);
            }}>
              {erros[id]}
            </a>
          </li>
        ))}
      </ul>
    </div>
  );
}
