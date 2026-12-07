"use client";

import { useState } from "react";
import { Botao } from "../comum/ui";

/** Ação principal (baixar) e as demais num menu que fecha com Esc e devolve o foco. */
export function AcoesConferencia({
  aoBaixar,
  aoEditar,
  aoImprimir,
  aoCompartilhar,
  aoLimpar,
}: {
  aoBaixar: () => void;
  aoEditar: () => void;
  aoImprimir: () => void;
  /** Ausente quando o navegador não oferece compartilhamento. */
  aoCompartilhar?: () => Promise<void>;
  aoLimpar: () => void;
}) {
  const [retorno, setRetorno] = useState("");
  return (
    <div className="heading-actions">
      <Botao onClick={aoBaixar}>Baixar relatório</Botao>
      <details className="actions-menu" onKeyDown={(evento) => {
        if (evento.key !== "Escape") return;
        evento.currentTarget.open = false;
        evento.currentTarget.querySelector("summary")?.focus();
      }}>
        <summary>Mais ações</summary>
        <div className="actions-menu-panel">
          <Botao variante="secondary" onClick={aoEditar}>Editar dados</Botao>
          <Botao variante="secondary" onClick={aoImprimir}>
            Imprimir ou salvar em PDF
          </Botao>
          {aoCompartilhar && (
            <Botao variante="secondary" onClick={() => {
              setRetorno("");
              aoCompartilhar().catch((erro: unknown) => {
                if (!(erro instanceof DOMException && erro.name === "AbortError")) {
                  setRetorno("Não foi possível compartilhar agora. Você pode baixar o relatório.");
                }
              });
            }}>
              Compartilhar relatório
            </Botao>
          )}
          <Botao variante="danger" onClick={(evento) => {
            evento.currentTarget.focus({ preventScroll: true });
            aoLimpar();
          }}>
            Limpar dados
          </Botao>
        </div>
      </details>
      {retorno && <p role="status">{retorno}</p>}
    </div>
  );
}
