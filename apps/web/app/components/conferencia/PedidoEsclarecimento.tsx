"use client";

import { useState } from "react";
import type { Decisao } from "../../lib/api";
import { AVISO_GERAL, AVISO_MINUTA, textoPedido } from "../../lib/textos";
import { Faisca } from "../comum/Faisca";
import { Botao } from "../comum/ui";

/** Minuta editável de pedido de esclarecimento à distribuidora. Nada é enviado pela ferramenta. */
export function PedidoEsclarecimento({ decisao, mes }: { decisao: Decisao; mes: string }) {
  const [minuta, setMinuta] = useState(() => textoPedido(decisao, mes));
  const [copiado, setCopiado] = useState("");
  return (
    <>
      <Faisca estado="guiding" mensagem="Revise o texto antes de usar." />
      <p className="aviso-conformidade">{AVISO_MINUTA}</p>
      <div className="field">
        <label htmlFor="minuta">Texto do pedido (editável)</label>
        <textarea
          id="minuta"
          className="input minuta-texto"
          rows={10}
          value={minuta}
          onChange={(e) => setMinuta(e.target.value)}
          aria-describedby="minuta-ajuda"
        />
        <span className="field-hint" id="minuta-ajuda">
          Modelo informativo gerado pelo Fatura Aberta. Inclua os dados da sua unidade
          consumidora e o que mais quiser antes de enviar, se decidir enviar.
        </span>
      </div>
      <p className="aviso-conformidade">{AVISO_GERAL}</p>
      <Botao
        onClick={() => {
          if (!navigator.clipboard) {
            setCopiado("Selecione o texto para copiar.");
            return;
          }
          navigator.clipboard
            .writeText(minuta)
            .then(() => setCopiado("Texto copiado."))
            .catch(() => setCopiado("Selecione o texto para copiar."));
        }}
      >
        Copiar texto
      </Botao>
      <p className="copy-feedback" role="status">
        {copiado}
      </p>
    </>
  );
}
