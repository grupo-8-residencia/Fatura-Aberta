"use client";

import type { Tema } from "../../estado/preferencias";
import { DESTINOS, type Destino } from "../telas/destinos";
import { Botao } from "./ui";

function IconeDestino({ destino }: { destino: Destino }) {
  const caminhos: Record<Destino, string> = {
    fatura: "M6 3h10l2 2v16l-3-1.5L12 21l-3-1.5L6 21V3ZM9 8h6M9 12h6M9 16h3",
    conferencia: "M17 11a6 6 0 1 1-12 0 6 6 0 0 1 12 0ZM8 11l2 2 4-4M15.5 15.5 20 20",
    historico: "M4 7h16v13H4zM7 4h10v3M8 11h8M8 15h5",
    ajuda: "M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0ZM9.5 9a2.5 2.5 0 1 1 3.2 2.4c-.7.25-.7.9-.7 1.6M12 17v.1",
  };
  return (
    <svg className="navigation-icon" aria-hidden="true" viewBox="0 0 24 24" fill="none">
      <path d={caminhos[destino]} stroke="currentColor" />
    </svg>
  );
}

function IconeTema({ tema }: { tema: Tema }) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      {tema === "dark" ? (
        <path d="M20.5 14.5A8.5 8.5 0 0 1 9.5 3.5a8.5 8.5 0 1 0 11 11Z" />
      ) : (
        <>
          <circle cx="12" cy="12" r="4" />
          <path d="M12 2v2m0 16v2M4.93 4.93l1.42 1.42m11.3 11.3 1.42 1.42M2 12h2m16 0h2M4.93 19.07l1.42-1.42m11.3-11.3 1.42-1.42" />
        </>
      )}
    </svg>
  );
}

/** Link para pular, marca, estado da conexão, tema, guia e a navegação entre as telas. */
export function Cabecalho({
  destino,
  aoNavegar,
  online,
  tema,
  aoMudarTema,
  aoAbrirGuia,
}: {
  destino: Destino;
  aoNavegar: (destino: Destino) => void;
  online: boolean;
  tema: Tema;
  aoMudarTema: (tema: Tema) => void;
  aoAbrirGuia: () => void;
}) {
  return (
    <>
      <a className="skip-link" href="#conteudo">
        Pular para o conteúdo principal
      </a>
      <header className="site-header" data-destino={destino}>
        <div className="header-content">
          <button className="brand" type="button" onClick={() => aoNavegar("fatura")}>
            <span className="brand-icon" aria-hidden="true">
              <svg className="brand-mark" viewBox="0 0 24 24" fill="none">
                <path d="M7 3.5h8l3 3v14H7v-17Z" stroke="currentColor" />
                <path d="M15 3.5v3h3M10 11h5M10 15h5" stroke="currentColor" />
              </svg>
            </span>
            <span className="brand-copy">
              <strong>Fatura Aberta</strong>
              <span>Transparência para sua energia</span>
            </span>
          </button>
          <span className="header-tag">Confira sua conta de luz</span>
          <div className="header-actions">
            {/* A região de status existe sempre, para anunciar a perda de conexão quando ela ocorrer. */}
            <p className="connection-status connection-status--offline" role="status">
              {!online && (
                <>
                  <span className="connection-symbol" aria-hidden="true">×</span>
                  Sem conexão
                </>
              )}
            </p>
            <Botao
              variante="ghost"
              className="theme-toggle"
              aria-pressed={tema === "dark"}
              onClick={() => aoMudarTema(tema === "light" ? "dark" : "light")}
            >
              <IconeTema tema={tema} />
              Modo escuro
            </Botao>
            <Botao
              variante="ghost"
              onClick={(evento) => {
                evento.currentTarget.focus({ preventScroll: true });
                aoAbrirGuia();
              }}
            >
              Termos da fatura
            </Botao>
          </div>
        </div>
      </header>

      <nav className="primary-navigation" aria-label="Navegação principal">
        <div className="navigation-items">
          {DESTINOS.map(({ id, rotulo }) => (
            <button
              key={id}
              type="button"
              className="navigation-item"
              aria-current={destino === id ? "page" : undefined}
              onClick={() => aoNavegar(id)}
            >
              <IconeDestino destino={id} />
              <span>{rotulo}</span>
            </button>
          ))}
        </div>
      </nav>
    </>
  );
}
