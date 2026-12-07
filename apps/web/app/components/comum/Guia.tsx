import { Faisca } from "./Faisca";

/** Glossário curto dos termos que aparecem na fatura e na conferência. */
export function Guia() {
  return (
    <>
      <Faisca estado="guiding" mensagem="Vou explicar estes termos." />
      <div className="guide-terms">
        <section>
          <h3>Bandeira tarifária</h3>
          <p>
            A bandeira mostra o custo de gerar energia no período. Na amarela e na vermelha, há
            um adicional por kWh consumido.
          </p>
        </section>
        <section>
          <h3>ICMS</h3>
          <p>
            ICMS é um imposto estadual que entra na conta de energia. A fatura informa a
            porcentagem usada no cálculo.
          </p>
        </section>
        <section>
          <h3>kWh</h3>
          <p>
            kWh é a unidade da energia consumida. O consumo do mês é a diferença entre a leitura
            atual e a anterior.
          </p>
        </section>
        <section>
          <h3>Níveis A, B e C</h3>
          <p>
            A é conta feita com os dados da própria fatura. B compara com a tabela oficial da
            ANEEL, com ato, vigência e fonte. C é a análise complementar: a referência normativa
            sobre o item ou, quando os dados não permitem concluir, a abstenção explícita. Uma
            divergência constatada no nível A continua constatada; a referência normativa
            isolada não conclui sobre a legalidade da cobrança.
          </p>
        </section>
      </div>
    </>
  );
}
