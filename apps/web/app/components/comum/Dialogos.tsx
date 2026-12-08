"use client";

import { useRef, type ReactNode } from "react";
import { useFocoPreso } from "./focoPreso";
import { Botao } from "./ui";

/** Painel que entra por baixo (celular) ou pela lateral (desktop), com foco preso. */
export function Gaveta({
  aberta,
  titulo,
  aoFechar,
  lateral = false,
  children,
}: {
  aberta: boolean;
  titulo: string;
  aoFechar: () => void;
  lateral?: boolean;
  children: ReactNode;
}) {
  const ref = useRef<HTMLDivElement>(null);
  useFocoPreso(aberta, ref, aoFechar);
  if (!aberta) return null;
  return (
    <div
      ref={ref}
      className={`side-sheet ${lateral ? "side-sheet--side" : ""}`}
      role="dialog"
      aria-modal="true"
      aria-labelledby="gaveta-titulo"
    >
      <div className="side-sheet-header">
        <h2 id="gaveta-titulo">{titulo}</h2>
        <Botao variante="secondary" data-foco-inicial onClick={aoFechar}>
          Fechar
        </Botao>
      </div>
      <div className="side-sheet-content">{children}</div>
    </div>
  );
}

/** Confirmação de uma ação que não pode ser desfeita. O foco começa na opção segura. */
export function Modal({
  aberto,
  titulo,
  aoFechar,
  acoes,
  children,
}: {
  aberto: boolean;
  titulo: string;
  aoFechar: () => void;
  acoes: ReactNode;
  children: ReactNode;
}) {
  const ref = useRef<HTMLDivElement>(null);
  useFocoPreso(aberto, ref, aoFechar);
  if (!aberto) return null;
  return (
    <div className="modal-layer">
      <div
        ref={ref}
        className="modal"
        role="alertdialog"
        aria-modal="true"
        aria-labelledby="modal-titulo"
        aria-describedby="modal-descricao"
      >
        <h2 id="modal-titulo">{titulo}</h2>
        <div id="modal-descricao" className="modal-content">
          {children}
        </div>
        <div className="modal-actions">{acoes}</div>
      </div>
    </div>
  );
}
