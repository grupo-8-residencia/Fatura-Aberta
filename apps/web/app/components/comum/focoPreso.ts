"use client";

import { useEffect, type RefObject } from "react";

const FOCAVEIS =
  'button:not([disabled]), a[href], input:not([disabled]), textarea:not([disabled]), select:not([disabled]), summary, [tabindex]:not([tabindex="-1"])';

/**
 * Enquanto o diálogo está aberto: o foco vai para o elemento com `data-foco-inicial`, Tab circula
 * só dentro dele e Esc fecha. Ao fechar, o foco volta para onde estava (WCAG 2.1.2 e 2.4.3).
 */
export function useFocoPreso(aberto: boolean, ref: RefObject<HTMLElement | null>, aoFechar?: () => void) {
  useEffect(() => {
    if (!aberto) return;
    const anterior = document.activeElement as HTMLElement | null;
    const janela = ref.current;
    ref.current?.querySelector<HTMLElement>("[data-foco-inicial]")?.focus();
    const teclado = (evento: KeyboardEvent) => {
      if (evento.key === "Escape" && aoFechar) {
        evento.preventDefault();
        aoFechar();
        return;
      }
      if (evento.key !== "Tab") return;
      const focaveis = Array.from(ref.current?.querySelectorAll<HTMLElement>(FOCAVEIS) ?? []);
      if (focaveis.length === 0) return;
      const primeiro = focaveis[0];
      const ultimo = focaveis[focaveis.length - 1];
      const foraDaJanela = !ref.current?.contains(document.activeElement);
      if (evento.shiftKey && (foraDaJanela || document.activeElement === primeiro)) {
        evento.preventDefault();
        ultimo.focus();
      } else if (!evento.shiftKey && (foraDaJanela || document.activeElement === ultimo)) {
        evento.preventDefault();
        primeiro.focus();
      }
    };
    document.addEventListener("keydown", teclado);
    return () => {
      document.removeEventListener("keydown", teclado);
      if (document.activeElement === document.body || janela?.contains(document.activeElement)) {
        anterior?.focus();
      }
    };
  }, [aberto, aoFechar, ref]);
}
