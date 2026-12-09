import { Guia } from "../comum/Guia";

export function TelaHistorico() {
  return (
    <>
      <div className="page-heading">
        <h1>Histórico</h1>
        <p>Use os relatórios que você salvou para comparar meses.</p>
      </div>
      <section className="content-card">
        <h2>Nada fica guardado</h2>
        <p className="card-text">
          Os dados desta sessão somem ao limpar ou fechar. Para conservar uma conferência,
          baixe o relatório na tela de resultados.
        </p>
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
