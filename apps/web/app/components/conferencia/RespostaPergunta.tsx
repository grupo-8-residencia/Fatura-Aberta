"use client";

import { useMemo } from "react";
import { formatarVigencia, type RespostaPergunta as Resposta } from "../../lib/api";
import { organizarResposta, type ItemResposta } from "../../lib/resposta";
import { Botao } from "../comum/ui";

function ItemDaResposta({ item }: { item: ItemResposta }) {
  return (
    <>
      <p>
        {item.rotulo && <strong>{item.rotulo}: </strong>}
        {item.texto}
      </p>
      {item.valores && <p className="pergunta-detalhe">{item.valores}</p>}
      {item.fonte && <p className="pergunta-detalhe">Fonte: {item.fonte}</p>}
    </>
  );
}

/** Mostra a resposta de /perguntar em blocos legíveis; o texto vem da API, linha por linha. */
function RespostaFormatada({ texto }: { texto: string }) {
  const resposta = useMemo(() => organizarResposta(texto), [texto]);
  return (
    <div className="pergunta-texto">
      {resposta.pergunta && (
        <p className="pergunta-detalhe">
          Sua pergunta: <q>{resposta.pergunta}</q>
        </p>
      )}
      {resposta.resumo && (
        <div className="pergunta-resumo">
          <h3>Resultado da conferência</h3>
          <ItemDaResposta item={resposta.resumo} />
        </div>
      )}
      {resposta.blocos.map((bloco, i) => {
        if (bloco.tipo === "titulo") return <h3 key={i}>{bloco.texto}</h3>;
        if (bloco.tipo === "nota") return <p key={i} className="pergunta-detalhe">{bloco.texto}</p>;
        if (bloco.tipo === "paragrafo") return <p key={i}>{bloco.texto}</p>;
        return (
          <ul key={i} className="pergunta-lista">
            {bloco.itens.map((item, j) => (
              <li key={j}>
                <ItemDaResposta item={item} />
              </li>
            ))}
          </ul>
        );
      })}
    </div>
  );
}

/** Resposta à pergunta opcional: carregando, falha com nova tentativa, abstenção ou resposta. */
export function RespostaPergunta({
  perguntando,
  resposta,
  erro,
  online,
  aoTentarNovamente,
}: {
  perguntando: boolean;
  resposta: Resposta | null;
  erro: string | null;
  online: boolean;
  aoTentarNovamente: () => void;
}) {
  if (!perguntando && !resposta && !erro) return null;
  return (
    <section className="content-card pergunta-resposta" aria-labelledby="pergunta-titulo">
      <h2 id="pergunta-titulo">Resposta à sua pergunta</h2>
      {perguntando && <p role="status">Buscando a resposta. Os cartões já estão disponíveis.</p>}
      {erro ? (
        <>
          <p role="alert">{erro}</p>
          <Botao variante="secondary" disabled={!online} onClick={aoTentarNovamente}>
            Tentar responder novamente
          </Botao>
        </>
      ) : (
        resposta && (
          <>
            {resposta.abstencao && (
              <p className="api-notice" role="status">
                Não foi possível responder com segurança
                {resposta.motivo_abstencao === "dados_insuficientes" ? ": faltam dados na fatura confirmada." : "."}
              </p>
            )}
            <RespostaFormatada texto={resposta.resposta} />
            {resposta.citacoes.length > 0 && (
              <ul className="pergunta-fontes">
                {resposta.citacoes.map((c, i) => (
                  <li key={`${c.ato}-${c.dispositivo}-${i}`}>
                    <a href={c.url} rel="noreferrer" target="_blank">{c.ato}, {c.dispositivo}</a>
                    {" · "}{formatarVigencia(c.vigencia_inicio, c.vigencia_fim)}
                  </li>
                ))}
              </ul>
            )}
          </>
        )
      )}
    </section>
  );
}
