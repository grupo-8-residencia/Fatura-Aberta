"use client";

import { useCallback, useRef, useState, useSyncExternalStore } from "react";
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
import { RelatorioImpressao } from "./conferencia/RelatorioImpressao";
import { FaixaResumo } from "./conferencia/ResumoDaFatura";
import { FormularioConfirmacao } from "./fatura/FormularioConfirmacao";
import { ColunaResumo } from "./telas/ColunaResumo";
import { destinoAtual, navegar, observarDestino } from "./telas/destinos";
import { TelaConferencia } from "./telas/TelaConferencia";
import { TelaAjuda, TelaHistorico } from "./telas/TelasSimples";

/** Monta o layout, escolhe a tela e guarda o que é só da interface (tela, diálogos, tema). */
export default function FaturaAberta() {
  const [tema, setTema] = useTema();
  const [onboardingPendente, concluirOnboarding] = useOnboarding();
  const online = useOnline();
  const c = useConferencia(online);
  const [visao, setVisao] = useState<Visao>("detalhada");
  const [guiaAberto, setGuiaAberto] = useState(false);
  const [modalLimpar, setModalLimpar] = useState(false);
  const tituloConferenciaRef = useRef<HTMLHeadingElement>(null);
  const { despachar } = c;

  const fecharGuia = useCallback(() => setGuiaAberto(false), []);
  const fecharPedido = useCallback(() => despachar({ tipo: "fecharPedido" }), [despachar]);
  const fecharModal = useCallback(() => setModalLimpar(false), []);

  // Fechar os diálogos e anunciar o conteúdo também ao usar Voltar/Avançar do navegador.
  const observarNavegacao = useCallback((atualizar: () => void) => observarDestino(() => {
    atualizar();
    fecharGuia();
    fecharPedido();
    fecharModal();
    window.requestAnimationFrame(() => {
      if (document.querySelector('[aria-modal="true"]')) return;
      (tituloConferenciaRef.current ?? document.getElementById("conteudo"))?.focus();
    });
  }), [fecharGuia, fecharPedido, fecharModal]);
  const destino = useSyncExternalStore(observarNavegacao, destinoAtual, () => "fatura" as const);

  function focarConteudo() {
    window.requestAnimationFrame(() => document.getElementById("conteudo")?.focus());
  }

  function focarEnvio() {
    document.getElementById("arquivo-fatura")?.focus();
    document.getElementById("entrada-titulo")?.scrollIntoView({ block: "start" });
  }

  function conferir() {
    void c.conferir(() => navegar("conferencia"));
  }

  function limpar() {
    c.despachar({ tipo: "limpar" });
    navegar("fatura");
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
        aoNavegar={navegar}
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
                <p className="hero-kicker">Fatura Aberta</p>
                <h1 id="landing-title">Sua fatura, explicada item por item.</h1>
                <p className="hero-description">
                  Envie o arquivo e confira, com calma, o que foi cobrado. Você revisa os dados
                  antes de qualquer análise.
                </p>
                <div className="hero-actions">
                  <Botao className="hero-cta" onClick={focarEnvio}>
                    Enviar minha fatura
                  </Botao>
                  <span className="hero-privacy">Aceita PDF ou imagem. O arquivo fica só nesta sessão.</span>
                </div>
              </div>
              <div className="hero-mascot">
                <Faisca
                  estado="guiding"
                  mensagem="Oi, eu sou o Faísca. Vamos olhar essa fatura juntos?"
                />
              </div>
            </section>

            <section className="journey-section" aria-labelledby="journey-title">
              <div className="journey-heading">
                <p className="eyebrow">Como funciona</p>
                <h2 id="journey-title">Você acompanha tudo, do começo ao fim</h2>
              </div>
              <ol className="journey-grid">
                <li className="journey-card">
                  <span className="journey-number">01</span>
                  <div>
                    <h3>Revise a leitura</h3>
                    <p>Confira se os dados batem com a fatura.</p>
                  </div>
                </li>
                <li className="journey-card">
                  <span className="journey-number">02</span>
                  <div>
                    <h3>Entenda os valores</h3>
                    <p>Veja consumo, tarifa e total em uma ordem simples.</p>
                  </div>
                </li>
                <li className="journey-card">
                  <span className="journey-number">03</span>
                  <div>
                    <h3>Consulte as fontes</h3>
                    <p>Abra as evidências usadas em cada achado.</p>
                  </div>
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
                aoEditar={() => navegar("fatura")}
                aoConferir={conferir}
                aoPedirLimpar={() => setModalLimpar(true)}
                aoBaixar={() => baixarRelatorio(relatorio(), c.conferidos.mesReferencia)}
                aoImprimir={imprimirRelatorio}
                aoCompartilhar={typeof navigator !== "undefined" && typeof navigator.share === "function"
                  ? () => navigator.share({ title: "Fatura Aberta · Relatório da conferência", text: relatorio() })
                  : undefined}
                aoAbrirPedido={(decisao) => {
                  setGuiaAberto(false);
                  c.despachar({ tipo: "abrirPedido", decisao });
                }}
              />
            )}
            {destino === "historico" && <TelaHistorico
              dados={c.etapa === "pronto" ? c.conferidos : null}
              aoBaixar={() => baixarRelatorio(relatorio(), c.conferidos.mesReferencia)}
            />}
            {destino === "ajuda" && <TelaAjuda />}
          </div>
          <ColunaResumo destino={destino} c={c} />
        </div>
      </main>

      {destino === "conferencia" && c.etapa === "pronto" && (
        <RelatorioImpressao
          dados={c.conferidos}
          decisoes={c.decisoes}
          aviso={c.aviso}
          pergunta={c.perguntaConferida}
          resposta={c.resposta}
          avisoLegal={AVISO_RESULTADO}
        />
      )}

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
