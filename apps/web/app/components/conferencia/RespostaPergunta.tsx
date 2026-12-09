"use client";

import { useMemo } from "react";
import { formatarVigencia, type RespostaPergunta as Resposta } from "../../lib/api";
import { organizarResposta, type BlocoResposta, type ItemResposta } from "../../lib/resposta";
import { Faisca } from "../comum/Faisca";
import { TextoComSiglas } from "../comum/Siglas";
import { Botao } from "../comum/ui";

function ItemDaResposta({ item }: { item: ItemResposta }) {
  return (
    <>
      <p>
        {item.rotulo && <strong><TextoComSiglas>{item.rotulo}</TextoComSiglas>: </strong>}
        <TextoComSiglas>{item.texto}</TextoComSiglas>
      </p>
      {item.valores && <p className="pergunta-detalhe"><TextoComSiglas>{item.valores}</TextoComSiglas></p>}
      {item.fonte && <p className="pergunta-detalhe">Fonte: <TextoComSiglas>{item.fonte}</TextoComSiglas></p>}
    </>
  );
}

type BlocoDeConteudo = Exclude<BlocoResposta, { tipo: "titulo" }>;
type Secao = { titulo: string | null; blocos: BlocoDeConteudo[] };

/** Agrupa os blocos sob o título que os precede. */
function secoes(blocos: BlocoResposta[]): Secao[] {
  const grupos: Secao[] = [{ titulo: null, blocos: [] }];
  for (const bloco of blocos) {
    if (bloco.tipo === "titulo") grupos.push({ titulo: bloco.texto, blocos: [] });
    else grupos[grupos.length - 1].blocos.push(bloco);
  }
  return grupos.filter((g) => g.titulo || g.blocos.length);
}

function Bloco({ bloco }: { bloco: BlocoDeConteudo }) {
  if (bloco.tipo === "nota") return <p className="pergunta-detalhe"><TextoComSiglas>{bloco.texto}</TextoComSiglas></p>;
  if (bloco.tipo === "paragrafo") return <p><TextoComSiglas>{bloco.texto}</TextoComSiglas></p>;
  return (
    <ul className="pergunta-lista">
      {bloco.itens.map((item, j) => (
        <li key={j}>
          <ItemDaResposta item={item} />
        </li>
      ))}
    </ul>
  );
}

/** Mostra a resposta de /perguntar em blocos legíveis; o texto vem da API, linha por linha. */
function RespostaFormatada({ texto }: { texto: string }) {
  const resposta = useMemo(() => organizarResposta(texto), [texto]);
  return (
    <div className="pergunta-texto">
      {resposta.pergunta && (
        <p className="pergunta-detalhe">
          Sua pergunta: <q><TextoComSiglas>{resposta.pergunta}</TextoComSiglas></q>
        </p>
      )}
      {resposta.resumo && (
        <div className="pergunta-resumo">
          <h3>Resultado da conferência</h3>
          <ItemDaResposta item={resposta.resumo} />
        </div>
      )}
      {secoes(resposta.blocos).map((secao, i) =>
        secao.titulo && /fundamenta/i.test(secao.titulo) ? (
          // O texto literal da norma é longo: fica recolhido, e os links das fontes seguem visíveis.
          <div key={i}>
            <details className="pergunta-norma">
              <summary><TextoComSiglas>{secao.titulo}</TextoComSiglas>: ver o texto da norma</summary>
              {secao.blocos.filter((b) => b.tipo !== "nota").map((bloco, j) => <Bloco key={j} bloco={bloco} />)}
            </details>
            {/* A ressalva sobre a aplicação da norma fica sempre visível. */}
            {secao.blocos.filter((b) => b.tipo === "nota").map((bloco, j) => <Bloco key={j} bloco={bloco} />)}
          </div>
        ) : (
          <div key={i}>
            {secao.titulo && <h3><TextoComSiglas>{secao.titulo}</TextoComSiglas></h3>}
            {secao.blocos.map((bloco, j) => <Bloco key={j} bloco={bloco} />)}
          </div>
        ))}
    </div>
  );
}

/** Resposta à pergunta opcional: carregando, falha com nova tentativa, abstenção ou resposta. */
export function RespostaPergunta({
  perguntando,
  resposta,
  erro,
  temDivergencia,
  online,
  aoTentarNovamente,
}: {
  perguntando: boolean;
  resposta: Resposta | null;
  erro: string | null;
  temDivergencia: boolean;
  online: boolean;
  aoTentarNovamente: () => void;
}) {
  if (!perguntando && !resposta && !erro) return null;
  return (
    <section className="content-card pergunta-resposta" aria-labelledby="pergunta-titulo">
      <h2 id="pergunta-titulo">Resposta à sua pergunta</h2>
      {perguntando && (
        <div className="pergunta-faisca">
          <Faisca
            estado="thinking"
            mensagem={<p role="status">Estou procurando a resposta. Os cartões já estão disponíveis.</p>}
          />
        </div>
      )}
      {erro ? (
        <>
          <div className="pergunta-faisca">
            <Faisca estado="alert" mensagem={<p role="alert">{erro}</p>} />
          </div>
          <Botao variante="secondary" disabled={!online} onClick={aoTentarNovamente}>
            Tentar responder novamente
          </Botao>
        </>
      ) : (
        resposta && (
          <div className="pergunta-faisca">
            <Faisca
              estado={temDivergencia ? "alert" : "guiding"}
              mensagem={
                <div>
                  <p className="pergunta-abertura">Olhei sua pergunta. Veja o que encontrei:</p>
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
                          <a href={c.url} rel="noreferrer" target="_blank">
                            <TextoComSiglas>{c.ato}</TextoComSiglas>, <TextoComSiglas>{c.dispositivo}</TextoComSiglas>
                          </a>
                          {" · "}{formatarVigencia(c.vigencia_inicio, c.vigencia_fim)}
                        </li>
                      ))}
                    </ul>
                  )}
                </div>
              }
            />
          </div>
        )
      )}
    </section>
  );
}
