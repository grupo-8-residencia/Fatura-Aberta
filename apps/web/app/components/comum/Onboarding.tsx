"use client";

import { useRef } from "react";
import { Faisca } from "./Faisca";
import { useFocoPreso } from "./focoPreso";
import { Botao } from "./ui";

const PASSOS = [
  { titulo: "Enviar", texto: "Informe só os dados necessários para a conferência." },
  { titulo: "Confirmar", texto: "Revise os valores antes de qualquer cálculo." },
  { titulo: "Entender", texto: "Veja o que confere e onde cabe pedir esclarecimento." },
];

/** Apresentação na primeira visita: três passos e um botão para começar. */
export function Onboarding({ aoConcluir }: { aoConcluir: () => void }) {
  const ref = useRef<HTMLDivElement>(null);
  useFocoPreso(true, ref);
  return (
    <div
      ref={ref}
      className="onboarding"
      role="dialog"
      aria-modal="true"
      aria-labelledby="onboarding-titulo"
    >
      <div className="onboarding-card">
        <Faisca estado="guiding" mensagem="Vamos entender sua fatura." />
        <div className="onboarding-heading">
          <p className="section-kicker">Boas-vindas</p>
          <h2 id="onboarding-titulo">Entenda sua fatura</h2>
          <p>Envie um arquivo ou digite os dados para conferir sua conta.</p>
        </div>
        <ol className="onboarding-steps">
          {PASSOS.map((p, i) => (
            <li key={p.titulo}>
              <span aria-hidden="true">{i + 1}</span>
              <div>
                <strong>{p.titulo}</strong>
                <p>{p.texto}</p>
              </div>
            </li>
          ))}
        </ol>
        <div className="onboarding-actions">
          <Botao data-foco-inicial onClick={aoConcluir}>
            Começar
          </Botao>
          <Botao variante="secondary" onClick={aoConcluir}>
            Pular
          </Botao>
        </div>
      </div>
    </div>
  );
}
