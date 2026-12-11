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
export const SecaoItens = forwardRef<HTMLDetailsElement, PropsSecao & { fotoSemItens?: boolean }>(
  function SecaoItens({ dados, erros, mudar, aoSair, fotoSemItens }, ref) {
    const orientarPreenchimento = fotoSemItens && dados.itens.length === 0;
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
          <p className="field-hint" id="orientacao-itens">
            {orientarPreenchimento
              ? "A leitura da foto não identificou as cobranças. Para conferir a soma, use “Adicionar item” e copie a descrição e o valor de cada linha da fatura."
              : "Copie cada linha da fatura. Com quantidade e tarifa, a conferência também refaz a conta de cada linha."}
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
            <Botao variante="secondary" aria-describedby={orientarPreenchimento ? "orientacao-itens" : undefined}
              onClick={() => mudar((atual) => ({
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

/** Pares mês/kWh impressos na fatura atual, corrigíveis antes de qualquer gráfico. */
export const SecaoHistorico = forwardRef<HTMLDetailsElement, PropsSecao>(
  function SecaoHistorico({ dados, erros, mudar, aoSair }, ref) {
    const historico = dados.historicoConsumo ?? [];
    const alterar = (id: number, campo: "mesReferencia" | "consumo", valor: string) =>
      mudar((atual) => ({
        ...atual,
        historicoConsumo: (atual.historicoConsumo ?? []).map((item) =>
          item.id === id ? { ...item, [campo]: valor } : item),
      }));
    return (
      <details className="form-section" ref={ref} open>
        <summary>Histórico de consumo impresso ({historico.length})</summary>
        <fieldset className="items-fieldset">
          <legend>Meses e consumos impressos nesta fatura</legend>
          <p className="field-hint">Confira cada par mês/kWh. Deixe vazio se sua fatura não trouxer histórico. Não preencha meses por estimativa.</p>
          {dados.historicoConsumoParcial && <p role="status">A leitura do histórico ficou parcial. Corrija os pares legíveis; meses ausentes não serão estimados.</p>}
          <label className="fluxo-consentimento">
            <input type="checkbox" checked={dados.historicoConsumoParcial ?? false}
              onChange={(evento) => mudar((atual) => ({ ...atual, historicoConsumoParcial: evento.target.checked }))} />
            Ainda há pares mês/consumo ilegíveis ou incompletos na tabela impressa
          </label>
          {erros.historicoConsumo && <p className="field-error" role="alert">{erros.historicoConsumo}</p>}
          {historico.map((item, indice) => (
            <div className="item-row" key={item.id}>
              <div className="item-row-heading">
                <strong>Mês {indice + 1}</strong>
                <Botao variante="secondary" onClick={() => mudar((atual) => ({
                  ...atual,
                  historicoConsumo: (atual.historicoConsumo ?? []).filter((x) => x.id !== item.id),
                }))}>Remover mês {indice + 1}</Botao>
              </div>
              <div className="item-row-fields">
                <Campo id={`historico-${item.id}-mes`} rotulo="Mês de referência" ajuda="MM/AAAA, como impresso na fatura."
                  modo="text" valor={item.mesReferencia} erro={erros[`historico-${item.id}-mes`]} obrigatorio
                  aoMudar={(valor) => alterar(item.id, "mesReferencia", valor)} aoSair={aoSair} />
                <Campo id={`historico-${item.id}-consumo`} rotulo="Consumo em kWh" ajuda="Valor impresso, sem estimar."
                  modo="decimal" valor={item.consumo} erro={erros[`historico-${item.id}-consumo`]} obrigatorio
                  aoMudar={(valor) => alterar(item.id, "consumo", valor)} aoSair={aoSair} />
              </div>
            </div>
          ))}
          <div className="fluxo-acoes">
            <Botao variante="secondary" disabled={historico.length >= 13} onClick={() => mudar((atual) => ({
              ...atual,
              historicoConsumo: [...(atual.historicoConsumo ?? []), {
                id: Math.max(0, ...(atual.historicoConsumo ?? []).map((x) => x.id)) + 1,
                mesReferencia: "", consumo: "",
              }],
            }))}>Adicionar mês impresso</Botao>
          </div>
        </fieldset>
      </details>
    );
  },
);
