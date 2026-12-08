import { somarItens, type DadosConfirmados } from "../../lib/api";

/** Faixa com total, mês e consumo, no topo da conferência. */
export function FaixaResumo({ dados }: { dados: DadosConfirmados }) {
  return (
    <section className="bill-summary-strip" aria-label="Resumo da fatura">
      <div>
        <span className="summary-strip-label">Total informado</span>
        <strong>{`R$ ${dados.total}`}</strong>
      </div>
      <div>
        <span className="summary-strip-label">Mês de referência</span>
        <strong>{dados.mesReferencia}</strong>
      </div>
      <div>
        <span className="summary-strip-label">Consumo</span>
        <strong>{dados.consumo} kWh</strong>
      </div>
    </section>
  );
}

/** Os itens cobrados como foram conferidos, com a soma e o total impresso. */
export function ItensConferidos({ dados }: { dados: DadosConfirmados }) {
  return (
    <section className="content-card" aria-labelledby="itens-titulo">
      <h2 id="itens-titulo">Itens cobrados</h2>
      <ul className="bill-items-list">
        {dados.itens.map((item) => (
          <li className="bill-item" key={item.id}>
            <div>
              <h3>{item.descricao}</h3>
              {item.quantidade && item.tarifa && (
                <p>
                  {[item.quantidade, item.unidade].filter(Boolean).join(" ")} × R$ {item.tarifa}
                </p>
              )}
            </div>
            <strong>R$ {item.valor}</strong>
          </li>
        ))}
        <li className="bill-total-row">
          <span>Soma dos itens</span>
          <strong>R$ {somarItens(dados.itens)}</strong>
        </li>
        <li className="bill-total-row">
          <span>Total impresso</span>
          <strong>R$ {dados.total}</strong>
        </li>
      </ul>
    </section>
  );
}

/** Lista dos dados principais, com a bandeira em cor e texto. */
export function DadosDaFatura({ dados }: { dados: DadosConfirmados }) {
  const bandeira = dados.bandeira.trim();
  const corBandeira = /verde/i.test(bandeira) ? "verde" : /amarela/i.test(bandeira)
    ? "amarela" : /vermelha/i.test(bandeira) ? "vermelha" : "outra";
  return (
    <section className="content-card bill-facts" aria-labelledby="dados-fatura-titulo">
      <h2 id="dados-fatura-titulo">Dados da fatura</h2>
      <dl>
        <div><dt>Distribuidora</dt><dd>{dados.distribuidora || "Não informada"}</dd></div>
        <div><dt>Grupo tarifário</dt><dd>{dados.grupoTarifario || "Não informado"}</dd></div>
        <div><dt>Mês de referência</dt><dd>{dados.mesReferencia || "Não informado"}</dd></div>
        <div><dt>Consumo</dt><dd>{dados.consumo ? `${dados.consumo} kWh` : "Não informado"}</dd></div>
        <div>
          <dt>Bandeira informada</dt>
          <dd><span className={`tariff-flag tariff-flag--${corBandeira}`}>{bandeira || "Não informada"}</span></dd>
        </div>
      </dl>
    </section>
  );
}
