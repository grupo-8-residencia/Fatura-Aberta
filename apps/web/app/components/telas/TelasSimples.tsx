import { Guia } from "../comum/Guia";
import { Botao } from "../comum/ui";
import { numeroParaApi, type DadosConfirmados } from "../../lib/api";

export function TelaHistorico({ dados, aoBaixar }: { dados: DadosConfirmados | null; aoBaixar: () => void }) {
  const historico = [...(dados?.historicoConsumo ?? [])]
    .sort((a, b) => `${a.mesReferencia.slice(3)}${a.mesReferencia.slice(0, 2)}`.localeCompare(
      `${b.mesReferencia.slice(3)}${b.mesReferencia.slice(0, 2)}`));
  const maior = Math.max(1, ...historico.map((item) => Number(numeroParaApi(item.consumo)) || 0));
  return (
    <>
      <div className="page-heading">
        <h1>Histórico</h1>
        <p>Consumos em kWh impressos na fatura desta sessão, após sua confirmação.</p>
      </div>
      <section className="content-card" aria-labelledby="historico-impresso-titulo">
        <h2 id="historico-impresso-titulo">Histórico impresso nesta fatura</h2>
        {historico.length === 0 ? (
          <p className="card-text">
            {dados?.historicoConsumoParcial
              ? "A tabela de histórico foi encontrada, mas nenhum par mês/consumo pôde ser confirmado. Volte à fatura para corrigir os campos."
              : "Esta fatura não trouxe um histórico de consumo legível ou nenhum mês foi informado na confirmação. Não estimamos valores ausentes."}
          </p>
        ) : (
          <>
            {dados?.historicoConsumoParcial && <p role="status">Histórico parcial: alguns meses impressos não puderam ser lidos. O gráfico mostra apenas os valores confirmados.</p>}
            <div className="grafico-historico" role="img" aria-label={`Gráfico de consumo em kWh com ${historico.length} meses confirmados nesta fatura. Os valores estão na tabela abaixo.`}>
              {historico.map((item) => (
                <div className="grafico-historico-linha" key={item.id} aria-hidden="true">
                  <span>{item.mesReferencia}</span>
                  <span className="grafico-historico-trilha"><span className="grafico-historico-barra" style={{ width: `${100 * (Number(numeroParaApi(item.consumo)) || 0) / maior}%` }} /></span>
                  <strong>{item.consumo} kWh</strong>
                </div>
              ))}
            </div>
            <table className="tabela-historico">
              <caption>Consumo mensal confirmado, em ordem cronológica</caption>
              <thead><tr><th scope="col">Mês</th><th scope="col">Consumo (kWh)</th></tr></thead>
              <tbody>{historico.map((item) => <tr key={item.id}><th scope="row">{item.mesReferencia}</th><td>{item.consumo}</td></tr>)}</tbody>
            </table>
          </>
        )}
      </section>
      <section className="content-card">
        <h2>Nada fica guardado</h2>
        <p className="card-text">
          Os dados desta sessão somem ao limpar ou fechar. O gráfico usa somente o histórico
          impresso na fatura enviada agora. Para conservar uma conferência, baixe o relatório.
        </p>
        {dados && <Botao variante="secondary" onClick={aoBaixar}>Baixar relatório desta sessão</Botao>}
      </section>
    </>
  );
}

export function TelaAjuda() {
  return (
    <>
      <div className="page-heading">
        <h1>Ajuda</h1>
        <p>Como a ferramenta funciona e até onde ela vai.</p>
      </div>
      <section className="content-card" aria-labelledby="termos-titulo">
        <h2 id="termos-titulo">Termos da fatura</h2>
        <Guia />
      </section>
      <section className="content-card">
        <h2>Limites da análise</h2>
        <p className="card-text">
          A ferramenta é acadêmica e informativa. Ela não dá parecer jurídico nem estima
          valores a receber. Quando não consegue concluir, diz isso e sugere um pedido de
          esclarecimento à distribuidora.
        </p>
      </section>
    </>
  );
}
