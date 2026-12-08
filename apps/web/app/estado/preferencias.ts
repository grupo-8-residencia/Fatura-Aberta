"use client";

import { useEffect, useState, useSyncExternalStore } from "react";

export type Tema = "light" | "dark";

const CHAVE_TEMA = "fatura-aberta-tema";
const CHAVE_ONBOARDING = "fatura-aberta-onboarding-visto";

function ler(chave: string): string | null {
  try {
    return window.localStorage.getItem(chave);
  } catch {
    return null;
  }
}

function gravar(chave: string, valor: string): void {
  try {
    window.localStorage.setItem(chave, valor);
  } catch {
    // Modo privado ou armazenamento bloqueado: a preferência só vale nesta sessão.
  }
}

function temaDoNavegador(): Tema {
  const salvo = ler(CHAVE_TEMA);
  if (salvo === "light" || salvo === "dark") return salvo;
  return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}

function assinarPreferencias(aviso: () => void) {
  const cor = window.matchMedia("(prefers-color-scheme: dark)");
  cor.addEventListener("change", aviso);
  window.addEventListener("storage", aviso);
  return () => {
    cor.removeEventListener("change", aviso);
    window.removeEventListener("storage", aviso);
  };
}

function assinarConexao(aviso: () => void) {
  window.addEventListener("online", aviso);
  window.addEventListener("offline", aviso);
  return () => {
    window.removeEventListener("online", aviso);
    window.removeEventListener("offline", aviso);
  };
}

export function useOnline(): boolean {
  return useSyncExternalStore(assinarConexao, () => navigator.onLine, () => true);
}

/** Tema do sistema até a pessoa escolher; a escolha fica gravada neste aparelho. */
export function useTema(): [Tema, (tema: Tema) => void] {
  const padrao = useSyncExternalStore(assinarPreferencias, temaDoNavegador, () => "light" as Tema);
  const [escolhido, setEscolhido] = useState<Tema | null>(null);
  const tema = escolhido ?? padrao;
  useEffect(() => {
    document.documentElement.dataset.theme = tema;
    document.documentElement.style.colorScheme = tema;
    if (escolhido) gravar(CHAVE_TEMA, escolhido);
  }, [tema, escolhido]);
  return [tema, setEscolhido];
}

/** A apresentação inicial aparece uma vez por aparelho. */
export function useOnboarding(): [boolean, () => void] {
  const pendente = useSyncExternalStore(assinarPreferencias, () => ler(CHAVE_ONBOARDING) !== "1", () => false);
  const [concluido, setConcluido] = useState(false);
  return [pendente && !concluido, () => {
    gravar(CHAVE_ONBOARDING, "1");
    setConcluido(true);
  }];
}
