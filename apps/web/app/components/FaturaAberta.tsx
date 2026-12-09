"use client";

import { useCallback, useRef, useState } from "react";
import { useOnboarding, useOnline, useTema } from "../estado/preferencias";
import { useConferencia } from "../estado/useConferencia";
import { baixarRelatorio, imprimirRelatorio, textoRelatorio } from "../lib/relatorio";
import { AVISO_RESULTADO } from "../lib/textos";
import { Cabecalho } from "./comum/Cabecalho";
import { Gaveta, Modal } from "./comum/Dialogos";
import { Faisca } from "./comum/Faisca";
import { Guia } from "./comum/Guia";
import { Onboarding } from "./comum/Onboarding";
import { Botao } from "./comum/ui";
import type { Visao } from "./conferencia/BuscaEFiltros";
import { PedidoEsclarecimento } from "./conferencia/PedidoEsclarecimento";
import { FaixaResumo } from "./conferencia/ResumoDaFatura";
import { FormularioConfirmacao } from "./fatura/FormularioConfirmacao";
import { ColunaResumo } from "./telas/ColunaResumo";
import type { Destino } from "./telas/destinos";
import { TelaConferencia } from "./telas/TelaConferencia";
import { TelaAjuda, TelaHistorico } from "./telas/TelasSimples";

/** Monta o layout, escolhe a tela e guarda o que é só da interface (tela, diálogos, tema). */
export default function FaturaAberta() {
  const [tema, setTema] = useTema();
  const [onboardingPendente, concluirOnboarding] = useOnboarding();
  const online = useOnline();
  const c = useConferencia(online);
  const [destino, setDestino] = useState<Destino>("fatura");
  const [visao, setVisao] = useState<Visao>("detalhada");
  const [guiaAberto, setGuiaAberto] = useState(false);
  const [modalLimpar, setModalLimpar] = useState(false);
  const tituloConferenciaRef = useRef<HTMLHeadingElement>(null);
  const { despachar } = c;

  const fecharGuia = useCallback(() => setGuiaAberto(false), []);
  const fecharPedido = useCallback(() => despachar({ tipo: "fecharPedido" }), [despachar]);
  const fecharModal = useCallback(() => setModalLimpar(false), []);


  function focarConteudo() {
    window.requestAnimationFrame(() => document.getElementById("conteudo")?.focus());
  }

  function focarEnvio() {
    document.getElementById("arquivo-fatura")?.focus();
    document.getElementById("entrada-titulo")?.scrollIntoView({ block: "start" });
  }

  function conferir() {
    void c.conferir(() => {
      setDestino("conferencia");
      window.requestAnimationFrame(() => tituloConferenciaRef.current?.focus());
    });
  }

  function limpar() {
    c.despachar({ tipo: "limpar" });
    setDestino("fatura");
    setModalLimpar(false);
    focarConteudo();
  }

  function relatorio() {
    return textoRelatorio(
      c.conferidos, c.decisoes, c.aviso, c.perguntaConferida, c.resposta,
      c.perguntando ? "A resposta estava em processamento no momento da exportação." : c.erroPergunta,
      AVISO_RESULTADO,
    );
  }

  return (
    <div className="app-shell">
      <Cabecalho
        destino={destino}
        aoNavegar={setDestino}
        online={online}
        tema={tema}
        aoMudarTema={setTema}
        aoAbrirGuia={() => {
          fecharPedido();
          setGuiaAberto(true);
        }}
      />

      <main className="app-main" id="conteudo" tabIndex={-1}>
        {!online && (
          <div className="offline-banner" role="status">
            <span className="offline-banner-icone" aria-hidden="true">!</span>
            <p className="offline-banner-copy">
              <strong>Você está offline.</strong> Os dados digitados continuam aqui. Ações que
              precisam de rede ficam desabilitadas até a conexão voltar.
            </p>
          </div>
        )}
        {destino === "fatura" && (
          <>
            <section className="landing-hero" aria-labelledby="landing-title">
              <div className="landing-hero-copy">
                <p className="hero-kicker">Conferência clara, gratuita e baseada em evidências</p>
                <h1 id="landing-title">Confira sua conta de luz. Confira os dados e as evidências.</h1>
                <p className="hero-description">
                  Envie sua fatura, revise os dados extraídos e entenda cada resultado antes de
                  tomar qualquer decisão.
                </p>
                <div className="hero-actions">
                  <Botao className="hero-cta" onClick={focarEnvio}>
                    <span aria-hidden="true">↗</span>
                    Analisar fatura agora
                  </Botao>
                  <span className="hero-privacy">PDF ou imagem · seus dados ficam nesta sessão</span>
                </div>
              </div>
              <div className="hero-mascot">
                <Faisca
                  estado="guiding"
                  mensagem="Eu ajudo você a conferir cada etapa com calma."
                />
              </div>
            </section>

            <section className="journey-section" aria-labelledby="journey-title">
              <div className="journey-heading">
                <p className="eyebrow">Uma conferência em três etapas</p>
                <h2 id="journey-title">Da fatura à evidência, sem pular nenhuma informação</h2>
              </div>
              <ol className="journey-grid">
                <li className="journey-card">
                  <span className="journey-number">01</span>
                  <span className="journey-icon" aria-hidden="true">✓</span>
                  <h3>Confirmar os dados</h3>
                  <p>Compare os campos lidos com o documento antes de qualquer cálculo.</p>
                </li>
                <li className="journey-card">
                  <span className="journey-number">02</span>
                  <span className="journey-icon journey-icon--chart" aria-hidden="true">
                    <i /><i /><i /><i />
                  </span>
                  <h3>Conferir os valores</h3>
                  <p>Veja leituras, consumo em kWh, tarifas e totais em uma análise organizada.</p>
                </li>
                <li className="journey-card">
                  <span className="journey-number">03</span>
                  <span className="journey-icon" aria-hidden="true">◇</span>
                  <h3>Consultar evidências</h3>
                  <p>Entenda o nível de cada achado e consulte as fontes que apoiam o resultado.</p>
                </li>
              </ol>
            </section>
          </>
        )}
        {destino === "conferencia" && c.etapa === "pronto" && <FaixaResumo dados={c.conferidos} />}
        <div className="content-grid">
          <div className="detail-column">
            {destino === "fatura" && (
              <>
                <div className="page-heading">
                  <p className="eyebrow">Grupo B1 · Neoenergia Brasília · DF</p>
                  <h2>Comece a conferência</h2>
                  <p>Escolha como informar a fatura. Você sempre revisa os dados antes do cálculo.</p>
                </div>
                <FormularioConfirmacao c={c} online={online} aoConfirmar={conferir} aoPedirLimpar={() => setModalLimpar(true)} />
              </>
            )}
            {destino === "conferencia" && (
              <TelaConferencia
                c={c}
                online={online}
                visao={visao}
                aoMudarVisao={setVisao}
                tituloRef={tituloConferenciaRef}
                aoEditar={() => setDestino("fatura")}
                aoConferir={conferir}
                aoPedirLimpar={() => setModalLimpar(true)}
                aoBaixar={() => baixarRelatorio(relatorio(), c.conferidos.mesReferencia)}
                aoImprimir={() => imprimirRelatorio(relatorio())}
                aoCompartilhar={typeof navigator !== "undefined" && typeof navigator.share === "function"
                  ? () => navigator.share({ title: "Fatura Aberta · Relatório da conferência", text: relatorio() })
                  : undefined}
                aoAbrirPedido={(decisao) => {
                  setGuiaAberto(false);
                  c.despachar({ tipo: "abrirPedido", decisao });
                }}
              />
            )}
            {destino === "historico" && <TelaHistorico />}
            {destino === "ajuda" && <TelaAjuda />}
          </div>
          <ColunaResumo destino={destino} c={c} />
        </div>
      </main>

      <footer className="site-footer">
        <p>
          Ferramenta acadêmica e informativa de apoio à leitura da conta de luz. Não substitui a
          distribuidora, a ANEEL, o Procon-DF nem a Defensoria Pública.
        </p>
      </footer>

      <Gaveta aberta={guiaAberto} titulo="Termos da fatura" aoFechar={fecharGuia}>
        <Guia />
      </Gaveta>

      <Gaveta aberta={c.pedido !== null} titulo="Pedido de esclarecimento" aoFechar={fecharPedido} lateral>
        {c.pedido && <PedidoEsclarecimento key={c.pedido.chave} decisao={c.pedido} mes={c.conferidos.mesReferencia} />}
      </Gaveta>

      <Modal
        aberto={modalLimpar}
        titulo="Limpar os dados desta conferência?"
        aoFechar={fecharModal}
        acoes={
          <>
            <Botao variante="secondary" data-foco-inicial onClick={fecharModal}>
              Cancelar
            </Botao>
            <Botao variante="danger" onClick={limpar}>
              Limpar
            </Botao>
          </>
        }
      >
        <p>Apaga o arquivo selecionado, os valores, a pergunta e o resultado desta sessão.</p>
      </Modal>

      {onboardingPendente && <Onboarding aoConcluir={() => {
        concluirOnboarding();
        document.getElementById("conteudo")?.focus();
      }} />}
    </div>
  );
}
