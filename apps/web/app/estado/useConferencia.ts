"use client";

import { useCallback, useEffect, useReducer, useRef } from "react";
import {
  analisarFatura,
  candidataParaDados,
  extrairFoto,
  extrairPdf,
  faturaParaDados,
  montarDecisoes,
  perguntar,
  type DadosConfirmados,
} from "../lib/api";
import { mensagemFalha, ROTULO_CAMPO_LIDO } from "../lib/textos";
import { ESTADO_INICIAL, reduzir, type Acao, type EstadoConferencia } from "./conferencia";

export type Conferencia = EstadoConferencia & {
  despachar: (acao: Acao) => void;
  enviarArquivo: () => Promise<void>;
  cancelarEnvio: () => void;
  /** Envia os dados à API. `aoComecar` roda logo que a conferência começa (para mudar de tela). */
  conferir: (aoComecar?: () => void) => Promise<void>;
  tentarPerguntaNovamente: () => Promise<void>;
  invalidar: () => void;
};

/**
 * A jornada da fatura: leitura do arquivo, conferência e pergunta. As chamadas à API podem ser
 * canceladas; uma resposta que chega depois do cancelamento é descartada.
 */
export function useConferencia(online: boolean): Conferencia {
  const [estado, despachar] = useReducer(reduzir, ESTADO_INICIAL);
  const extracaoRef = useRef<AbortController | null>(null);
  const analiseRef = useRef<AbortController | null>(null);

  useEffect(() => () => {
    extracaoRef.current?.abort();
    analiseRef.current?.abort();
  }, []);

  function cancelarEnvio() {
    extracaoRef.current?.abort();
    extracaoRef.current = null;
    despachar({ tipo: "cancelarEnvio" });
  }

  function invalidar() {
    analiseRef.current?.abort();
    analiseRef.current = null;
    despachar({ tipo: "invalidar" });
  }

  /**
   * Ações que trocam os dados também cancelam o que estava em andamento. Estável entre renders
   * (só usa refs), para servir de dependência de efeitos sem refazê-los.
   */
  const despacharComCancelamento = useCallback((acao: Acao) => {
    const cancelaEnvio = acao.tipo === "carregarExemplo" || acao.tipo === "limpar" ||
      (acao.tipo === "consentir" && !acao.valor);
    if (cancelaEnvio) {
      extracaoRef.current?.abort();
      extracaoRef.current = null;
    }
    if (acao.tipo === "mudarDados" || acao.tipo === "mudarPergunta" || acao.tipo === "invalidar" || cancelaEnvio) {
      analiseRef.current?.abort();
      analiseRef.current = null;
    }
    despachar(acao);
  }, []);

  async function consultarPergunta(enviados: DadosConfirmados, texto: string, controle: AbortController) {
    despachar({ tipo: "perguntaIniciada" });
    try {
      const resposta = await perguntar(enviados, texto, controle.signal);
      if (!controle.signal.aborted) despachar({ tipo: "perguntaRespondida", resposta });
    } catch (erro) {
      if (!controle.signal.aborted) {
        despachar({ tipo: "perguntaFalhou", mensagem: mensagemFalha(erro, "Não consegui responder agora. Você pode tentar novamente.") });
      }
    } finally {
      if (!controle.signal.aborted) despachar({ tipo: "perguntaEncerrada" });
    }
  }

  async function conferir(aoComecar?: () => void) {
    if ((!estado.consentimento && !estado.exemplo) || !online || extracaoRef.current) return;
    analiseRef.current?.abort();
    const controle = new AbortController();
    analiseRef.current = controle;
    const enviados = estado.dados;
    const texto = estado.pergunta.trim();
    despachar({ tipo: "conferenciaIniciada" });
    aoComecar?.();
    try {
      const resposta = await analisarFatura(enviados, controle.signal);
      if (controle.signal.aborted) return;
      despachar({
        tipo: "conferenciaConcluida",
        decisoes: montarDecisoes(resposta.achados),
        conferidos: enviados,
        aviso: resposta.aviso ?? null,
        pergunta: texto,
      });
      if (texto) await consultarPergunta(enviados, texto, controle);
    } catch (erro) {
      if (!controle.signal.aborted) {
        despachar({
          tipo: "conferenciaFalhou",
          mensagem: mensagemFalha(erro, "Não foi possível enviar os dados. Verifique a conexão e tente novamente."),
        });
      }
    } finally {
      if (analiseRef.current === controle) analiseRef.current = null;
    }
  }

  async function tentarPerguntaNovamente() {
    if (!online || analiseRef.current || !estado.perguntaConferida) return;
    const controle = new AbortController();
    analiseRef.current = controle;
    try {
      await consultarPergunta(estado.conferidos, estado.perguntaConferida, controle);
    } finally {
      if (analiseRef.current === controle) analiseRef.current = null;
    }
  }

  async function enviarArquivo() {
    const { arquivo } = estado;
    if (!arquivo || !estado.consentimento || !online || extracaoRef.current || estado.etapa === "conferindo") return;
    const controle = new AbortController();
    extracaoRef.current = controle;
    despachar({ tipo: "leituraIniciada", mensagem: arquivo.tipo === "pdf" ? "Lendo o PDF…" : "Preparando a imagem…" });
    try {
      let resposta;
      if (arquivo.tipo === "pdf") {
        resposta = await extrairPdf(arquivo.arquivo, controle.signal);
      } else {
        const { prepararFoto } = await import("../lib/foto");
        if (controle.signal.aborted) return;
        const foto = await prepararFoto(arquivo.arquivo);
        if (controle.signal.aborted) return;
        despachar({ tipo: "leituraIniciada", mensagem: "Lendo a foto. Isso pode levar alguns minutos." });
        resposta = await extrairFoto(foto, controle.signal);
      }
      if (controle.signal.aborted) return;
      const lidos = resposta.fatura ? faturaParaDados(resposta.fatura)
        : resposta.candidata ? candidataParaDados(resposta.candidata) : null;
      if (lidos) {
        analiseRef.current?.abort();
        analiseRef.current = null;
        const pendentes = (resposta.pendentes ?? []).map((campo) => ROTULO_CAMPO_LIDO[campo]).filter(Boolean);
        const mensagemCompleta = arquivo.tipo === "pdf"
          ? "Campos lidos do PDF. Confira os dados antes de continuar."
          : "Campos lidos da foto. Confira quantidades, tarifas e os demais valores antes de continuar.";
        const mensagemParcial = pendentes.length
          ? `Leitura parcial. Revise os valores encontrados e complete ${new Intl.ListFormat("pt-BR").format(pendentes)}.`
          : "Leitura parcial. Revise os valores encontrados e complete os campos faltantes.";
        despachar({ tipo: "leituraConcluida", dados: lidos, mensagem: resposta.fatura ? mensagemCompleta : mensagemParcial });
      } else {
        despachar({ tipo: "leituraFalhou", mensagem: resposta.erro ?? "A leitura ficou incompleta. Tente outro arquivo ou digite os dados." });
      }
    } catch (erro) {
      if (!controle.signal.aborted) {
        despachar({ tipo: "leituraFalhou", mensagem: mensagemFalha(erro, "Não consegui falar com o leitor. Confira a conexão e tente novamente.") });
      }
    } finally {
      if (extracaoRef.current === controle) extracaoRef.current = null;
    }
  }

  return {
    ...estado,
    despachar: despacharComCancelamento,
    enviarArquivo,
    cancelarEnvio,
    conferir,
    tentarPerguntaNovamente,
    invalidar,
  };
}
