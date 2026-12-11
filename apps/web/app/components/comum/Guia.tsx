
import { Faisca } from "./Faisca";

/** Glossário curto dos termos que aparecem na fatura e na conferência. */
export function Guia() {
  return (
    <div className="guide-terms">
      <div className="guide-intro">
        <Faisca estado="guiding" mensagem="Ficou alguma sigla sem sentido? Eu explico." />
      </div>
      <section>
        <h3>O que significa cada sigla</h3>
        <dl className="guide-glossary">
          <div>
            <dt><abbr title="Agência Nacional de Energia Elétrica">ANEEL</abbr></dt>
            <dd>Agência Nacional de Energia Elétrica. Regula o setor elétrico e define as regras da conta de luz.</dd>
          </div>
          <div>
            <dt><abbr title="Subgrupo tarifário residencial de baixa tensão">B1</abbr></dt>
            <dd>Subgrupo tarifário residencial de baixa tensão, o da maioria das casas.</dd>
          </div>
          <div>
            <dt><abbr title="Contribuição de Iluminação Pública">CIP/COSIP</abbr></dt>
            <dd>Contribuição de Iluminação Pública. Cobrada na conta para custear a iluminação das ruas.</dd>
          </div>
          <div>
            <dt><abbr title="Contribuição para o Financiamento da Seguridade Social">COFINS</abbr></dt>
            <dd>Contribuição para o Financiamento da Seguridade Social. Tributo federal.</dd>
          </div>
          <div>
            <dt><abbr title="Distrito Federal">DF</abbr></dt>
            <dd>Distrito Federal.</dd>
          </div>
          <div>
            <dt><abbr title="Imposto sobre Circulação de Mercadorias e Serviços">ICMS</abbr></dt>
            <dd>Imposto sobre Circulação de Mercadorias e Serviços. Imposto estadual — no DF, distrital — cobrado sobre a energia.</dd>
          </div>
          <div>
            <dt><abbr title="quilowatt-hora">kWh</abbr></dt>
            <dd>Quilowatt-hora. Unidade que mede a energia consumida.</dd>
          </div>
          <div>
            <dt><abbr title="Formato de Documento Portátil">PDF</abbr></dt>
            <dd>Formato de arquivo da fatura digital.</dd>
          </div>
          <div>
            <dt><abbr title="Programa de Integração Social / Programa de Formação do Patrimônio do Servidor Público">PIS/PASEP</abbr></dt>
            <dd>Programa de Integração Social / Programa de Formação do Patrimônio do Servidor Público. Tributo federal.</dd>
          </div>
          <div>
            <dt><abbr title="Instituto de Defesa do Consumidor do Distrito Federal">Procon-DF</abbr></dt>
            <dd>Órgão de defesa do consumidor do Distrito Federal.</dd>
          </div>
          <div>
            <dt><abbr title="Procedimentos de Distribuição de Energia Elétrica">PRODIST</abbr></dt>
            <dd>Procedimentos de Distribuição de Energia Elétrica. Conjunto de regras da ANEEL para as distribuidoras; o Módulo 11 trata da fatura.</dd>
          </div>
          <div>
            <dt><abbr title="Resolução Homologatória da ANEEL">REH</abbr></dt>
            <dd>Resolução Homologatória da ANEEL. Aprova as tarifas de cada distribuidora.</dd>
          </div>
          <div>
            <dt><abbr title="Resolução Normativa da ANEEL">REN</abbr></dt>
            <dd>Resolução Normativa da ANEEL. Por exemplo, a REN nº 1.000/2021 traz as regras de atendimento e da fatura.</dd>
          </div>
          <div>
            <dt><abbr title="Tarifa de Energia">TE</abbr></dt>
            <dd>Tarifa de Energia. Parte da tarifa que paga a energia consumida.</dd>
          </div>
          <div>
            <dt><abbr title="Tarifa de Uso do Sistema de Distribuição">TUSD</abbr></dt>
            <dd>Tarifa de Uso do Sistema de Distribuição. Parte da tarifa que paga o uso da rede da distribuidora.</dd>
          </div>
        </dl>
      </section>
      <div>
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
    </div>
  );
}
