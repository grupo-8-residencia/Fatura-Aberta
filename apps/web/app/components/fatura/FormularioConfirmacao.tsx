"use client";

import { useEffect, useRef, useState } from "react";
import { temDadosParaConfirmar } from "../../estado/conferencia";
import type { Conferencia } from "../../estado/useConferencia";
import type { DadosConfirmados } from "../../lib/api";
import { CAMPOS, CAMPOS_PRINCIPAIS, CAMPOS_TRIBUTOS, type CampoSimples } from "../../lib/campos";
import { AVISO_GERAL } from "../../lib/textos";
import { erroDaPergunta, validar } from "../../lib/validacao";
import { Botao } from "../comum/ui";
import { Campo } from "./Campo";
import { EtapaEntrada } from "./EtapaEntrada";
import { focarCampo, ResumoDosErros } from "./ResumoDosErros";
import { SecaoHistorico, SecaoItens, SecaoMedidores } from "./SecoesDoFormulario";

/**
 * Etapa 1: a pessoa escolhe como informar a fatura (arquivo, digitação ou exemplo).
 * Etapa 2: confirma cada valor antes da conta. Seções já preenchidas ficam recolhidas; ao enviar
 * com erro, as seções com erro se abrem, a lista de erros aparece e o foco vai para o primeiro.
 */
export function FormularioConfirmacao({
  c,
  online,
  aoConfirmar,
  aoPedirLimpar,
}: {
  c: Conferencia;
  online: boolean;
  aoConfirmar: () => void;
  aoPedirLimpar: () => void;
}) {
  const { dados, exemplo, leitura, pergunta } = c;
  const [validarAgora, setValidarAgora] = useState(false);
  const [tocados, setTocados] = useState<string[]>([]);
  const tituloRef = useRef<HTMLHeadingElement>(null);
  const tributosRef = useRef<HTMLDetailsElement>(null);
  const medidoresRef = useRef<HTMLDetailsElement>(null);
  const itensRef = useRef<HTMLDetailsElement>(null);
  const historicoRef = useRef<HTMLDetailsElement>(null);
  const secoesRecolhidasRef = useRef(false);
  const mostrarFormulario = temDadosParaConfirmar(c);
  const mostravaRef = useRef(mostrarFormulario);
  const focarPrimeiroCampoRef = useRef(false);

  // Quando a etapa 2 aparece, o foco vai para ela (ou para o primeiro campo, se a pessoa
  // escolheu digitar). Voltar da Conferência não move o foco.
  useEffect(() => {
    if (mostrarFormulario && !mostravaRef.current) {
      if (focarPrimeiroCampoRef.current) document.getElementById(CAMPOS_PRINCIPAIS[0])?.focus();
      else tituloRef.current?.focus();
    }
    focarPrimeiroCampoRef.current = false;
    mostravaRef.current = mostrarFormulario;
  }, [mostrarFormulario]);

  useEffect(() => {
    if (leitura.estado !== "ok" && !exemplo) {
      secoesRecolhidasRef.current = false;
      return;
    }
    if (secoesRecolhidasRef.current) return;
    const pendentes = validar(dados);
    if (tributosRef.current) tributosRef.current.open =
      CAMPOS_TRIBUTOS.some((campo) => campo in pendentes);
    if (medidoresRef.current) medidoresRef.current.open =
      Object.keys(pendentes).some((campo) => campo.startsWith("medidor-"));
    if (itensRef.current) itensRef.current.open =
      leitura.fotoSemItens === true || Object.keys(pendentes).some((campo) => campo.startsWith("item-"));
    if (historicoRef.current) historicoRef.current.open =
      (dados.historicoConsumo?.length ?? 0) > 0 || dados.historicoConsumoParcial === true ||
      Object.keys(pendentes).some((campo) => campo.startsWith("historico-"));
    secoesRecolhidasRef.current = true;
  }, [leitura.estado, leitura.fotoSemItens, exemplo, dados]);

  const erros = validar(dados);
  const erroPergunta = erroDaPergunta(pergunta);
  if (erroPergunta) erros.pergunta = erroPergunta;
  const conferindo = c.etapa === "conferindo";
  const enviando = leitura.estado === "lendo";
  const ocupado = enviando || conferindo;
  const autorizado = c.consentimento || exemplo;
  // Antes do envio, só aparece o erro de formato de um campo já preenchido e deixado.
  const errosVisiveis = validarAgora
    ? erros
    : Object.fromEntries(Object.entries(erros).filter(([id]) => tocados.includes(id)));
  const aoSair = (id: string, valor: string) => {
    if (valor.trim() && !tocados.includes(id)) setTocados((atual) => [...atual, id]);
  };
  const recomecar = () => {
    setValidarAgora(false);
    setTocados([]);
  };
  const mudarDados = (fn: (atual: DadosConfirmados) => DadosConfirmados) => c.despachar({ tipo: "mudarDados", mudar: fn });
  const campo = (nome: CampoSimples) => (
    <Campo
      key={nome}
      id={nome}
      rotulo={dados.medidores.length > 0 && (nome === "leituraAnterior" || nome === "leituraAtual")
        ? `${CAMPOS[nome].rotulo.replace(" (opcional)", "")} do medidor 1`
        : CAMPOS[nome].rotulo}
      ajuda={CAMPOS[nome].ajuda}
      modo={CAMPOS[nome].modo}
      valor={dados[nome]}
      erro={errosVisiveis[nome]}
      obrigatorio={!CAMPOS[nome].rotulo.includes("(opcional)")}
      aoMudar={(valor) => mudarDados((atual) => ({ ...atual, [nome]: valor }))}
      aoSair={aoSair}
    />
  );

  return (
    <>
      <EtapaEntrada
        c={c}
        online={online}
        ocupado={ocupado}
        mostrarFormulario={mostrarFormulario}
        aoDigitar={() => {
          focarPrimeiroCampoRef.current = true;
          c.despachar({ tipo: "digitar" });
        }}
        aoRecomecar={recomecar}
      />

      {mostrarFormulario && (
        <section className="content-card confirmation-card" aria-labelledby="confirmacao-titulo">
          <div className="confirmation-intro">
            <div>
              <h2 id="confirmacao-titulo" ref={tituloRef} tabIndex={-1}>
                <span className="step-number"><span className="sr-only">Etapa </span>2</span>
                Confira os dados
              </h2>
              <p>
                Compare cada valor com a fatura e corrija o que estiver diferente. Os campos com
                &quot;(opcional)&quot; podem ficar em branco.
              </p>
            </div>
          </div>

          {validarAgora && <ResumoDosErros erros={erros} />}

          <form
            className="confirmation-form"
            noValidate
            aria-busy={ocupado}
            inert={enviando}
            onSubmit={(evento) => {
              evento.preventDefault();
              if (!online || ocupado) return;
              if (!autorizado) {
                setValidarAgora(true);
                focarCampo("consentimento");
                return;
              }
              const primeiro = Object.keys(erros)[0];
              if (primeiro) {
                setValidarAgora(true);
                window.requestAnimationFrame(() => {
                  for (const id of Object.keys(erros)) {
                    const secao = document.getElementById(id)?.closest("details");
                    if (secao) secao.open = true;
                  }
                  document.getElementById(primeiro)?.focus();
                });
                return;
              }
              aoConfirmar();
            }}
          >
            {CAMPOS_PRINCIPAIS.map(campo)}

            <details className="form-section" ref={tributosRef} open>
              <summary>Tributos informados na fatura</summary>
              <div className="form-section-fields">{CAMPOS_TRIBUTOS.map(campo)}</div>
            </details>

            <SecaoMedidores ref={medidoresRef} dados={dados} erros={errosVisiveis} mudar={mudarDados} aoSair={aoSair} />
            <SecaoItens ref={itensRef} dados={dados} erros={errosVisiveis} mudar={mudarDados} aoSair={aoSair}
              fotoSemItens={leitura.fotoSemItens} />
            <SecaoHistorico ref={historicoRef} dados={dados} erros={errosVisiveis} mudar={mudarDados} aoSair={aoSair} />

            {campo("total")}

            <Campo
              id="pergunta"
              rotulo="Sua pergunta sobre esta fatura (opcional)"
              ajuda="Ex.: O consumo informado confere com as leituras do medidor?"
              modo="text"
              valor={pergunta}
              erro={errosVisiveis.pergunta}
              aoMudar={(texto) => c.despachar({ tipo: "mudarPergunta", texto })}
              aoSair={aoSair}
            />

            <p className="aviso-conformidade aviso-envio">{AVISO_GERAL}</p>
            <p className="privacy-note">
              <span aria-hidden="true">i</span>
              Digite somente informações de cobrança. Evite incluir nome, CPF, endereço ou número da instalação em campos livres.
            </p>
            <div className="confirmation-actions">
              <Botao type="submit" disabled={!online || ocupado}>
                {conferindo ? "Conferindo os dados…" : "Confirmar e conferir"}
              </Botao>
              <Botao variante="secondary" onClick={(evento) => {
                evento.currentTarget.focus({ preventScroll: true });
                aoPedirLimpar();
              }}>
                Limpar dados
              </Botao>
              <p aria-live="polite">
                {!online
                  ? "A conferência volta a funcionar quando houver conexão."
                  : !autorizado && validarAgora
                    ? "Para conferir, marque a concordância com o processamento dos dados na etapa 1."
                    : validarAgora && Object.keys(erros).length > 0
                      ? `Revise ${Object.keys(erros).length === 1 ? "o campo indicado" : `os ${Object.keys(erros).length} campos indicados`} antes de continuar.`
                      : ""}
              </p>
            </div>
          </form>
        </section>
      )}
    </>
  );
}
