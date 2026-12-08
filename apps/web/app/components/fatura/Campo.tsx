import type { ModoTeclado } from "../../lib/campos";

/**
 * Campo de texto com rótulo visível, ajuda e erro ligados por `aria-describedby`
 * (WCAG 1.3.1, 3.3.1 e 3.3.2). Campos sem "(opcional)" no rótulo são obrigatórios.
 */
export function Campo({
  id,
  rotulo,
  ajuda,
  modo,
  valor,
  erro,
  obrigatorio = false,
  aoMudar,
  aoSair,
}: {
  id: string;
  rotulo: string;
  ajuda?: string;
  modo: ModoTeclado;
  valor: string;
  erro?: string;
  obrigatorio?: boolean;
  aoMudar: (valor: string) => void;
  /** Chamado ao sair do campo, com o valor atual, para validar o formato já digitado. */
  aoSair?: (id: string, valor: string) => void;
}) {
  const descritores = [ajuda ? `${id}-ajuda` : "", erro ? `${id}-erro` : ""].filter(Boolean).join(" ");
  return (
    <div className="field">
      <label htmlFor={id}>{rotulo}</label>
      <input
        className="input"
        id={id}
        value={valor}
        inputMode={modo}
        autoComplete="off"
        spellCheck={modo === "text"}
        onChange={(e) => aoMudar(e.target.value)}
        onBlur={aoSair && ((e) => aoSair(id, e.target.value))}
        aria-describedby={descritores || undefined}
        aria-invalid={Boolean(erro)}
        aria-required={obrigatorio || undefined}
      />
      {ajuda && (
        <span className="field-hint" id={`${id}-ajuda`}>
          {ajuda}
        </span>
      )}
      {erro && (
        <span className="field-error" id={`${id}-erro`}>
          <span aria-hidden="true">! </span>
          {erro}
        </span>
      )}
    </div>
  );
}
