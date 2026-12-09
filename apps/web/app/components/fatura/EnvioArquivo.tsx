"use client";

import { useState } from "react";
import { ACEITAR_FOTO } from "../../lib/api";
import type { Conferencia } from "../../estado/useConferencia";
import { Botao } from "../comum/ui";

const FORMATOS_ARQUIVO = `application/pdf,.pdf,${ACEITAR_FOTO}`;

function tipoDoArquivo(arquivo: File): "pdf" | "foto" {
  return arquivo.type === "application/pdf" || /\.pdf$/i.test(arquivo.name) ? "pdf" : "foto";
}

/** Aviso de tratamento e concordância: vale para o arquivo e para os dados digitados. */
export function Consentimento({ c }: { c: Conferencia }) {
  return (
    <div className="fluxo-arquivos fluxo-consentimento-bloco">
      <p id="aviso-tratamento">
        A equipe acadêmica do Fatura Aberta (UnB/FGA) usa a API do projeto para extrair os
        valores e conferir a conta. A foto ou página digitalizada é processada pelo leitor de
        imagens do serviço. O documento original é processado durante a solicitação e o app
        mantém os dados da conferência na sessão até você limpar ou fechar.
        Para dúvidas e pedidos de privacidade, escreva para{" "}
        <a href="mailto:faturaaberta@gmail.com">faturaaberta@gmail.com</a>.
      </p>
      <label className="fluxo-consentimento">
        <input
          id="consentimento"
          type="checkbox"
          checked={c.consentimento}
          aria-describedby="aviso-tratamento"
          onChange={(e) => c.despachar({ tipo: "consentir", valor: e.target.checked })}
        />
        Concordo com o processamento dos dados para conferir esta fatura
      </label>
    </div>
  );
}

/**
 * Escolha do arquivo. Um só campo aceita PDF ou foto; a câmera aparece só em
 * aparelhos de toque (no computador ela abriria o mesmo seletor de arquivos).
 */
export function EnvioArquivo({
  c,
  online,
  ocupado,
  aoSelecionar,
}: {
  c: Conferencia;
  online: boolean;
  ocupado: boolean;
  aoSelecionar: () => void;
}) {
  const enviando = c.leitura.estado === "lendo";
  // O botão fica sempre clicável: um botão desabilitado não explica o que falta. Sem a
  // concordância, o clique avisa e leva o foco até a caixa de concordância.
  const [faltaConcordar, setFaltaConcordar] = useState(false);
  const enviar = () => {
    if (!c.consentimento) {
      setFaltaConcordar(true);
      const caixa = document.getElementById("consentimento");
      caixa?.scrollIntoView({ block: "center" });
      caixa?.focus();
      return;
    }
    void c.enviarArquivo();
  };
  const selecionar = (arquivo: File | undefined) => {
    if (!arquivo) return;
    aoSelecionar();
    c.despachar({ tipo: "selecionarArquivo", entrada: { arquivo, tipo: tipoDoArquivo(arquivo) } });
  };
  return (
    <section className="fluxo-arquivos" aria-labelledby="envio-titulo">
      <h3 id="envio-titulo">Enviar um arquivo</h3>
      <div className="field">
        <label htmlFor="arquivo-fatura">Escolher arquivo da fatura (PDF ou foto)</label>
        <input
          id="arquivo-fatura"
          className="input"
          type="file"
          accept={FORMATOS_ARQUIVO}
          aria-describedby="envio-formatos"
          disabled={ocupado}
          onChange={(e) => {
            selecionar(e.target.files?.[0]);
            e.target.value = "";
          }}
        />
        <span id="envio-formatos" className="field-hint">
          PDF de até 5 MB e 5 páginas, ou foto JPG, PNG, WEBP ou HEIC de até 10 MB.
        </span>
      </div>
      <div className="field so-toque">
        <label htmlFor="camera-fatura">Tirar foto da fatura</label>
        <input
          id="camera-fatura"
          className="input"
          type="file"
          accept={ACEITAR_FOTO}
          capture="environment"
          aria-describedby="camera-dica"
          disabled={ocupado}
          onChange={(e) => {
            selecionar(e.target.files?.[0]);
            e.target.value = "";
          }}
        />
        <span id="camera-dica" className="field-hint">
          Fotografe a fatura inteira, de frente e com boa luz.
        </span>
      </div>
      {(c.arquivo || enviando) && (
        <div className="fluxo-acoes">
          {c.arquivo && <strong>{c.arquivo.arquivo.name}</strong>}
          <Botao disabled={!online || ocupado || !c.arquivo} aria-describedby="envio-concordancia" onClick={enviar}>
            Enviar arquivo para leitura
          </Botao>
          <Botao variante="secondary" onClick={c.cancelarEnvio}>
            {enviando ? "Cancelar leitura" : "Remover arquivo selecionado"}
          </Botao>
          {!c.consentimento && (
            <p
              id="envio-concordancia"
              className={faltaConcordar ? "field-error" : "field-hint"}
              role={faltaConcordar ? "alert" : undefined}
            >
              Para enviar, marque antes a caixa “Concordo com o processamento dos dados”, acima.
            </p>
          )}
        </div>
      )}
    </section>
  );
}
