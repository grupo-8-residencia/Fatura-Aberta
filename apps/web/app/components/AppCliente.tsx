"use client";

import dynamic from "next/dynamic";
import { useEffect, useRef, useState } from "react";
import { InstalacaoProvider } from "./Instalacao";
import { Botao } from "./ui";

const FaturaAberta = dynamic(() => import("./FaturaAberta"), {
  ssr: false,
  loading: () => (
    <main className="carregando">
      <h1>Fatura Aberta</h1>
      <p>Confira os cálculos da sua conta de energia.</p>
      <p role="status">Carregando a conferência…</p>
    </main>
  ),
});

export default function AppCliente() {
  const [atualizacao, setAtualizacao] = useState<ServiceWorker | null>(null);
  const [atualizando, setAtualizando] = useState(false);
  const recarregar = useRef(false);

  useEffect(() => {
    const viewport = window.visualViewport;
    if (!viewport) return;
    const ajustarTeclado = () => {
      const teclado = viewport.scale === 1 && window.innerHeight - viewport.height > 120;
      document.documentElement.toggleAttribute("data-teclado", teclado);
    };
    viewport.addEventListener("resize", ajustarTeclado);
    return () => {
      viewport.removeEventListener("resize", ajustarTeclado);
      document.documentElement.removeAttribute("data-teclado");
    };
  }, []);

  useEffect(() => {
    if (process.env.NODE_ENV !== "production" || !("serviceWorker" in navigator)) return;

    const workers = navigator.serviceWorker;
    const aoTrocar = () => {
      if (recarregar.current) window.location.reload();
    };
    const aoRetomar = () => {
      if (document.visibilityState === "visible") void registro?.update().catch(() => undefined);
    };
    let registro: ServiceWorkerRegistration | undefined;
    let instalando: ServiceWorker | null = null;
    let desmontado = false;
    const considerarEspera = () => {
      if (registro?.waiting && workers.controller) setAtualizacao(registro.waiting);
    };
    const observarInstalacao = () => {
      instalando?.removeEventListener("statechange", considerarEspera);
      instalando = registro?.installing ?? null;
      instalando?.addEventListener("statechange", considerarEspera);
    };

    workers.addEventListener("controllerchange", aoTrocar);
    document.addEventListener("visibilitychange", aoRetomar);
    void workers.register("/sw.js", { updateViaCache: "none" }).then((resultado) => {
      if (desmontado) return;
      registro = resultado;
      considerarEspera();
      observarInstalacao();
      resultado.addEventListener("updatefound", observarInstalacao);
    }).catch((erro: unknown) => {
      console.warn("Service worker do Fatura Aberta indisponível.", erro instanceof Error ? erro.name : "");
    });

    return () => {
      desmontado = true;
      workers.removeEventListener("controllerchange", aoTrocar);
      document.removeEventListener("visibilitychange", aoRetomar);
      registro?.removeEventListener("updatefound", observarInstalacao);
      instalando?.removeEventListener("statechange", considerarEspera);
    };
  }, []);

  return (
    <InstalacaoProvider>
      {atualizacao && (
        <aside className="atualizacao-banner" aria-label="Atualização do Fatura Aberta">
          <p role="status">Há uma nova versão. Se estiver editando, conclua antes de recarregar.</p>
          <Botao variante="secondary" disabled={atualizando} onClick={() => {
            if (atualizacao.state === "activated") {
              window.location.reload();
              return;
            }
            recarregar.current = true;
            setAtualizando(true);
            atualizacao.postMessage("ATIVAR_ATUALIZACAO");
          }}>Atualizar agora</Botao>
        </aside>
      )}
      <FaturaAberta />
    </InstalacaoProvider>
  );
}
