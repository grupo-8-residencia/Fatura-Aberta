"use client";

import { useCallback, useRef, useState } from "react";
import { useOnboarding, useOnline, useTema } from "../estado/preferencias";
import { useConferencia } from "../estado/useConferencia";
import { baixarRelatorio, imprimirRelatorio, textoRelatorio } from "../lib/relatorio";
import { AVISO_RESULTADO } from "../lib/textos";
import { Cabecalho } from "./comum/Cabecalho";
import { Gaveta, Modal } from "./comum/Dialogos";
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
        {destino === "conferencia" && c.etapa === "pronto" && <FaixaResumo dados={c.conferidos} />}
        <div className="content-grid">
          <div className="detail-column">
            {destino === "fatura" && (
              <>
                <div className="page-heading">
                  <p className="eyebrow">Grupo B1 · Neoenergia Brasília · DF</p>
                  <h1>Confirmar dados da fatura</h1>
                  <p>Revise os valores antes de qualquer cálculo.</p>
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
            {destino === "historico" && <TelaHistorico
              dados={c.etapa === "pronto" ? c.conferidos : null}
              aoBaixar={() => baixarRelatorio(relatorio(), c.conferidos.mesReferencia)}
            />}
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
