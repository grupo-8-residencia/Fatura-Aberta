"use client";

import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { Botao } from "./ui";

type EventoInstalacao = Event & {
  prompt: () => Promise<unknown>;
  userChoice: Promise<{ outcome: "accepted" | "dismissed" }>;
};

type EstadoInstalacao = {
  modo: "navegador" | "ios" | "instalado";
  convite: EventoInstalacao | null;
};

const InstalacaoContext = createContext<EstadoInstalacao>({ modo: "navegador", convite: null });

export function InstalacaoProvider({ children }: { children: ReactNode }) {
  const [estado, setEstado] = useState<EstadoInstalacao>({ modo: "navegador", convite: null });

  useEffect(() => {
    const standalone = window.matchMedia("(display-mode: standalone)");
    const navegador = navigator as Navigator & { standalone?: boolean };
    const ios = /iPhone|iPad|iPod/.test(navegador.userAgent) ||
      (navegador.platform === "MacIntel" && navegador.maxTouchPoints > 1);
    const modo = () => standalone.matches || navegador.standalone ?
      "instalado" : ios ? "ios" : "navegador";
    const atualizarModo = () => setEstado((anterior) => ({ ...anterior, modo: modo() }));
    const guardarConvite = (evento: Event) => {
      evento.preventDefault();
      setEstado((anterior) => ({ ...anterior, convite: evento as EventoInstalacao }));
    };
    const instalado = () => setEstado({ modo: "instalado", convite: null });

    atualizarModo();
    standalone.addEventListener("change", atualizarModo);
    window.addEventListener("beforeinstallprompt", guardarConvite);
    window.addEventListener("appinstalled", instalado);
    return () => {
      standalone.removeEventListener("change", atualizarModo);
      window.removeEventListener("beforeinstallprompt", guardarConvite);
      window.removeEventListener("appinstalled", instalado);
    };
  }, []);

  return <InstalacaoContext.Provider value={estado}>{children}</InstalacaoContext.Provider>;
}

export default function Instalacao() {
  const { modo, convite } = useContext(InstalacaoContext);
  const [dispensado, setDispensado] = useState(false);
  const [conviteUsado, setConviteUsado] = useState<EventoInstalacao | null>(null);
  const [andamento, setAndamento] = useState(false);
  const [retorno, setRetorno] = useState("");
  const podeInstalar = convite && convite !== conviteUsado;

  if (modo === "instalado" || dispensado || (!podeInstalar && !retorno && modo !== "ios")) {
    return null;
  }

  async function instalar(evento: EventoInstalacao) {
    setAndamento(true);
    try {
      await evento.prompt();
      const escolha = await evento.userChoice;
      setRetorno(escolha.outcome === "accepted" ? "Instalação iniciada." : "Instalação adiada.");
    } catch {
      setRetorno("Abra o menu do navegador para instalar.");
    } finally {
      setConviteUsado(evento);
      setAndamento(false);
    }
  }

  return (
    <section className="pwa-card" aria-labelledby="instalar-titulo">
      <div className="pwa-card-cabecalho">
        <svg className="pwa-card-icone" viewBox="0 0 24 24" aria-hidden="true" focusable="false">
          <rect x="6" y="2.5" width="12" height="19" rx="2.5" />
          <path d="M12 7v7m-3-3 3 3 3-3M10 18.5h4" />
        </svg>
        <h2 id="instalar-titulo">Instalar Fatura Aberta</h2>
      </div>
      <p>Abra a ferramenta pela tela inicial. Os dados continuam só neste aparelho.</p>
      {modo === "ios" && !podeInstalar && (
        <p>No Safari, toque em Compartilhar e depois em Adicionar à Tela de Início.</p>
      )}
      <div className="pwa-actions">
        {podeInstalar && <Botao disabled={andamento} onClick={() => void instalar(convite)}>Instalar</Botao>}
        <Botao variante="secondary" onClick={() => setDispensado(true)}>Agora não</Botao>
      </div>
      <p className="pwa-feedback" role="status">{retorno}</p>
    </section>
  );
}
