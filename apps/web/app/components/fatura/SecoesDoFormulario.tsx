"use client";

import { forwardRef } from "react";
import { ITEM_VAZIO, somarItens, type DadosConfirmados } from "../../lib/api";
import { CAMPOS, CAMPOS_ITEM, type CampoItem, type MedidorDigitado } from "../../lib/campos";
import type { Erros } from "../../lib/validacao";
import { Botao } from "../comum/ui";
import { Campo } from "./Campo";

type Mudar = (mudar: (atual: DadosConfirmados) => DadosConfirmados) => void;
type PropsSecao = { dados: DadosConfirmados; erros: Erros; mudar: Mudar; aoSair: (id: string, valor: string) => void };

function removerMedidor(atual: DadosConfirmados, indice: number): DadosConfirmados {
  const medidores = atual.medidores.filter((_, i) => i !== indice);
  const primeiro = medidores[0];
  return {
    ...atual,
    medidores,
    ...(indice === 0 && {
      leituraAnterior: primeiro?.leituraAnterior ?? "",
      leituraAtual: primeiro?.leituraAtual ?? "",
    }),
  };
}

/** Medidores além do principal e constantes de medição. */
export const SecaoMedidores = forwardRef<HTMLDetailsElement, PropsSecao>(
  function SecaoMedidores({ dados, erros, mudar, aoSair }, ref) {
    const mudarMedidor = (indice: number, campo: keyof MedidorDigitado, valor: string) =>
      mudar((atual) => ({
        ...atual,
        medidores: atual.medidores.map((medidor, i) => (i === indice ? { ...medidor, [campo]: valor } : medidor)),
      }));
    return (
      <details className="form-section" ref={ref} open>
        <summary>Medidores e constantes</summary>
        <fieldset className="fluxo-medidores">
          <legend>Medidores e constantes</legend>
          <p className="field-hint">Adicione os medidores se a fatura trouxer mais de um ou indicar uma constante de medição. Sem dados suficientes, o consumo pode ficar sem conclusão.</p>
          {dados.medidores.map((medidor, indice) => (
            <div key={indice}>
              <strong>Medidor {indice + 1}</strong>
              {(indice === 0 ? ["constante"] as const : ["leituraAnterior", "leituraAtual", "constante"] as const)
                .map((nome) => {
                  const id = `medidor-${indice}-${nome}`;
                  const rotulo = nome === "constante" ? "Constante de medição" : CAMPOS[nome].rotulo.replace(" (opcional)", "");
                  return (
                    <Campo key={id} id={id} rotulo={rotulo} modo="decimal" obrigatorio
                      valor={medidor[nome]} erro={erros[id]} aoMudar={(valor) => mudarMedidor(indice, nome, valor)}
                      aoSair={aoSair}
                    />
                  );
                })}
              <div className="fluxo-acoes">
                <Botao variante="secondary" onClick={() => mudar((atual) => removerMedidor(atual, indice))}>
                  Remover medidor {indice + 1}
                </Botao>
              </div>
            </div>
          ))}
          <div className="fluxo-acoes">
            <Botao variante="secondary" onClick={() => mudar((atual) => ({
              ...atual,
              medidores: [...atual.medidores, { leituraAnterior: "", leituraAtual: "", constante: "" }],
            }))}>
              Adicionar medidor
            </Botao>
          </div>
        </fieldset>
      </details>
    );
  },
);

/** Uma linha por item cobrado na fatura, com a soma conferida ao vivo. */
export const SecaoItens = forwardRef<HTMLDetailsElement, PropsSecao>(
  function SecaoItens({ dados, erros, mudar, aoSair }, ref) {
    const mudarItem = (id: number, campo: CampoItem, valor: string) =>
      mudar((atual) => ({
        ...atual,
        itens: atual.itens.map((item) => (item.id === id ? { ...item, [campo]: valor } : item)),
      }));
    return (
      <details className="form-section" ref={ref} open>
        <summary>Itens cobrados ({dados.itens.length})</summary>
        <fieldset className="items-fieldset">
          <legend>Itens cobrados</legend>
          <p className="field-hint">
            Copie cada linha da fatura. Com quantidade e tarifa, a conferência também refaz a conta
            de cada linha.
          </p>
          {dados.itens.map((item, i) => (
            <div className="item-row" key={item.id}>
              <div className="item-row-heading">
                <strong>Item {i + 1}</strong>
                <Botao
                  variante="secondary"
                  onClick={() => mudar((atual) => ({ ...atual, itens: atual.itens.filter((x) => x.id !== item.id) }))}
                  aria-label={`Remover o item ${i + 1}${item.descricao ? `, ${item.descricao}` : ""}`}
                >
                  Remover
                </Botao>
              </div>
              <div className="item-row-fields">
                {(Object.keys(CAMPOS_ITEM) as CampoItem[]).map((nome) => (
                  <Campo
                    key={nome}
                    id={`item-${item.id}-${nome}`}
                    rotulo={CAMPOS_ITEM[nome].rotulo}
                    modo={CAMPOS_ITEM[nome].modo}
                    valor={item[nome]}
                    erro={erros[`item-${item.id}-${nome}`]}
                    obrigatorio={nome === "descricao" || nome === "valor"}
                    aoMudar={(valor) => mudarItem(item.id, nome, valor)}
                    aoSair={aoSair}
                  />
                ))}
              </div>
            </div>
          ))}
          <div className="items-footer">
            <Botao variante="secondary" onClick={() => mudar((atual) => ({
              ...atual,
              itens: [...atual.itens, { ...ITEM_VAZIO, id: Math.max(0, ...atual.itens.map((x) => x.id)) + 1 }],
            }))}>
              Adicionar item
            </Botao>
            <p aria-live="polite">
              Soma dos itens: <strong>R$ {somarItens(dados.itens)}</strong>
            </p>
          </div>
        </fieldset>
      </details>
    );
  },
);
