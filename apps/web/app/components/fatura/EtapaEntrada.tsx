"use client";

import type { Conferencia } from "../../estado/useConferencia";
import { AVISO_GERAL } from "../../lib/textos";
import { Botao } from "../comum/ui";
import { Consentimento, EnvioArquivo } from "./EnvioArquivo";

/**
 * Etapa 1: a pessoa escolhe como informar a fatura (arquivo, digitação ou exemplo). O consentimento
 * fica sempre visível; quando a etapa 2 aparece, as formas de envio se recolhem.
 */
export function EtapaEntrada({
  c,
  online,
  ocupado,
  mostrarFormulario,
  aoDigitar,
  aoRecomecar,
}: {
  c: Conferencia;
  online: boolean;
  ocupado: boolean;
  mostrarFormulario: boolean;
  aoDigitar: () => void;
  aoRecomecar: () => void;
}) {
  const { exemplo, leitura } = c;
  const entrada = (
    <>
      <EnvioArquivo c={c} online={online} ocupado={ocupado} aoSelecionar={aoRecomecar} />
      <div className="fluxo-acoes">
        <Botao variante="secondary" disabled={ocupado || (c.digitando && !exemplo)} onClick={aoDigitar}>
          Digitar os dados
        </Botao>
        <Botao variante="secondary" disabled={ocupado} onClick={() => {
          aoRecomecar();
          c.despachar({ tipo: "carregarExemplo" });
        }}>
          Usar exemplo fictício
        </Botao>
      </div>
    </>
  );

  return (
    <section className="content-card confirmation-card" aria-labelledby="entrada-titulo">
      <div className="confirmation-intro">
        <div>
          <h2 id="entrada-titulo">
            <span className="step-number"><span className="sr-only">Etapa </span>1</span>
            Informe a fatura
          </h2>
          {!mostrarFormulario && (
            <>
              <p>Envie um PDF ou uma foto para preencher os campos. Você também pode digitar os valores e conferir a fatura sem enviar o documento.</p>
              <p>Atendemos faturas residenciais B1 da Neoenergia Brasília. Na bandeira, comparamos o preço por kWh sem tributos quando a linha identifica a cor e o patamar. Para conferir o total da bandeira ou dividir uma cobrança entre tarifas de dois períodos, é preciso saber o consumo de cada período.</p>
              <p className="aviso-conformidade">{AVISO_GERAL}</p>
            </>
          )}
        </div>
      </div>
      {leitura.mensagem && (
        <p
          className={leitura.estado === "erro" ? "field-error" : "field-hint"}
          role={leitura.estado === "erro" ? "alert" : "status"}
        >
          {leitura.mensagem}
        </p>
      )}
      {mostrarFormulario && !leitura.mensagem && (
        <p className="field-hint" role="status">
          {exemplo ? "Exemplo fictício preenchido." : "Você está digitando os dados da fatura."}
        </p>
      )}
      <Consentimento c={c} />
      {mostrarFormulario ? (
        <details className="form-section etapa-concluida">
          <summary>Trocar o arquivo ou a forma de envio</summary>
          {entrada}
        </details>
      ) : entrada}
    </section>
  );
}
