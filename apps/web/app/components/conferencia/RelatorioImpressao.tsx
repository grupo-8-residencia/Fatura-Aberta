"use client";

import type { Citacao, DadosConfirmados, Decisao, Resultado, RespostaPergunta } from "../../lib/api";
import { formatarData } from "../../lib/api";
import { organizarResposta, type BlocoResposta, type ItemResposta } from "../../lib/resposta";

/**
 * Relatório da conferência para impressão e "Salvar como PDF". Fica oculto na tela e substitui a
 * página inteira na impressão (estilos em estilos/relatorio.css). As normas citadas aparecem por
 * extenso uma única vez, no apêndice; os cartões levam só a referência curta.
 */

/** Ordem dos cartões: o que pede atenção primeiro, o compatível por último. */
const PRIORIDADE: Record<Resultado, number> = {
  "Divergência identificada": 0,
  "Verificação necessária": 1,
  "Dados insuficientes": 2,
  "Não foi possível concluir": 2,
  "Fora do escopo": 3,
  "Referência normativa": 4,
  "Compatível": 5,
};

const PLURAL: Record<Resultado, [string, string]> = {
  "Divergência identificada": ["divergência", "divergências"],
  "Verificação necessária": ["verificação necessária", "verificações necessárias"],
  "Dados insuficientes": ["dado insuficiente", "dados insuficientes"],
  "Não foi possível concluir": ["sem conclusão", "sem conclusão"],
  "Fora do escopo": ["fora do escopo", "fora do escopo"],
  "Referência normativa": ["referência normativa", "referências normativas"],
  "Compatível": ["compatível", "compatíveis"],
};

function tom(r: Resultado) {
  if (r === "Compatível") return "ok";
  if (r === "Divergência identificada") return "divergencia";
  if (r === "Verificação necessária") return "atencao";
  return "neutro";
}

const citacaoCurta = (c: Citacao) => `${c.ato}, ${c.dispositivo}`;
const chaveFonte = (c: Citacao) => `${c.ato}|${c.dispositivo}`;

function moeda(valor: string) {
  return valor ? `R$ ${valor}` : "—";
}

type Secao = { titulo: string | null; blocos: BlocoResposta[] };

function secoes(blocos: BlocoResposta[]): Secao[] {
  const grupos: Secao[] = [{ titulo: null, blocos: [] }];
  for (const b of blocos) {
    if (b.tipo === "titulo") grupos.push({ titulo: b.texto, blocos: [] });
    else grupos[grupos.length - 1].blocos.push(b);
  }
  return grupos.filter((g) => g.titulo || g.blocos.length);
}

const ehFundamentacao = (titulo: string | null) => !!titulo && /fundamenta|dispositivos/i.test(titulo);

function textoItem(i: ItemResposta) {
  return [i.rotulo ? `${i.rotulo}: ${i.texto}` : i.texto, i.valores, i.fonte && `Fonte: ${i.fonte}`]
    .filter(Boolean)
    .join(" — ");
}

function textoDosBlocos(blocos: BlocoResposta[]) {
  return blocos
    .map((b) => (b.tipo === "lista" ? b.itens.map((i) => `- ${textoItem(i)}`).join("\n") : b.tipo === "titulo" ? "" : b.texto))
    .filter(Boolean)
    .join("\n");
}

/** Numera fontes e textos de norma sem repetir, na ordem em que aparecem nos cartões. */
function indexar(decisoes: Decisao[], resposta: RespostaPergunta | null, fundamentacao: string) {
  const fontes = new Map<string, { n: number; citacao: Citacao }>();
  const notas = new Map<string, { n: number; titulo: string; texto: string }>();
  const fonte = (c: Citacao) => {
    const k = chaveFonte(c);
    if (!fontes.has(k)) fontes.set(k, { n: fontes.size + 1, citacao: c });
    return fontes.get(k)!.n;
  };
  const nota = (d: Decisao) => {
    const k = d.explicacao.trim();
    if (!notas.has(k)) notas.set(k, { n: notas.size + 1, titulo: d.titulo, texto: k });
    return notas.get(k)!.n;
  };
  const notaDaResposta = fundamentacao
    ? nota({ titulo: "Resposta à sua pergunta", explicacao: fundamentacao } as Decisao)
    : null;
  const porCartao = new Map<string, { fontes: number[]; notas: number[] }>();
  for (const d of decisoes) {
    const fs = new Set<number>();
    const ns = new Set<number>();
    d.fontes.forEach((c) => fs.add(fonte(c)));
    for (const e of d.explicacoes) {
      ns.add(nota(e));
      e.fontes.forEach((c) => fs.add(fonte(c)));
    }
    porCartao.set(d.chave, { fontes: [...fs], notas: [...ns] });
  }
  resposta?.citacoes.forEach(fonte);
  return { fontes: [...fontes.values()], notas: [...notas.values()], porCartao, notaDaResposta };
}

function Selo({ children, tipo }: { children: React.ReactNode; tipo: string }) {
  return <span className={`rel-selo rel-selo--${tipo}`}>{children}</span>;
}

export function RelatorioImpressao({
  dados,
  decisoes,
  aviso,
  pergunta,
  resposta,
  avisoLegal,
}: {
  dados: DadosConfirmados;
  decisoes: Decisao[];
  aviso: string | null;
  pergunta: string;
  resposta: RespostaPergunta | null;
  avisoLegal: string;
}) {
  const ordenadas = [...decisoes].sort((a, b) => PRIORIDADE[a.resultado] - PRIORIDADE[b.resultado]);
  const contagem = new Map<Resultado, number>();
  for (const d of ordenadas) contagem.set(d.resultado, (contagem.get(d.resultado) ?? 0) + 1);
  const organizada = resposta ? organizarResposta(resposta.resposta) : null;
  const partes = organizada ? secoes(organizada.blocos) : [];
  const fundamentacao = partes
    .filter((s) => ehFundamentacao(s.titulo))
    .map((s) => textoDosBlocos(s.blocos))
    .join("\n");
  const { fontes, notas, porCartao, notaDaResposta } = indexar(ordenadas, resposta, fundamentacao);
  const emissao = new Date().toLocaleDateString("pt-BR");
  const medidores = dados.medidores.length
    ? dados.medidores.map((m, i) => ({
        anterior: i === 0 ? dados.leituraAnterior : m.leituraAnterior,
        atual: i === 0 ? dados.leituraAtual : m.leituraAtual,
        constante: m.constante,
      }))
    : dados.leituraAnterior || dados.leituraAtual
      ? [{ anterior: dados.leituraAnterior, atual: dados.leituraAtual, constante: "" }]
      : [];

  return (
    <article className="relatorio-impressao" aria-label="Relatório para impressão">
      <header className="rel-cabecalho">
        <p className="rel-marca">Fatura Aberta</p>
        <h1>Relatório de Conferência — Fatura de Energia</h1>
        <p className="rel-subtitulo">
          {[dados.distribuidora, dados.grupoTarifario && `Grupo ${dados.grupoTarifario}`,
            dados.mesReferencia && `Referência ${dados.mesReferencia}`, `Emitido em ${emissao}`]
            .filter(Boolean)
            .join(" · ")}
        </p>
      </header>

      <section className="rel-resumo" aria-label="Resumo">
        <div className="rel-cartao-resumo">
          <p className="rel-rotulo">Valor total da fatura</p>
          <p className="rel-destaque rel-num">{moeda(dados.total)}</p>
        </div>
        <div className="rel-cartao-resumo">
          <p className="rel-rotulo">Consumo medido</p>
          <p className="rel-destaque rel-num">{dados.consumo ? `${dados.consumo} kWh` : "—"}</p>
          <p className="rel-apoio">{dados.bandeira ? `Bandeira ${dados.bandeira}` : "Bandeira não informada"}</p>
        </div>
        <div className="rel-cartao-resumo">
          <p className="rel-rotulo">Status da conferência</p>
          <p className="rel-selos">
            {[...contagem].map(([r, n]) => (
              <Selo key={r} tipo={tom(r)}>
                {n} {PLURAL[r][n === 1 ? 0 : 1]}
              </Selo>
            ))}
          </p>
        </div>
      </section>

      <section className="rel-secao">
        <h2>Dados confirmados da fatura</h2>
        <div className="rel-tabelas">
          <table className="rel-tabela">
            <caption>Medição e tributos</caption>
            <tbody>
              {medidores.map((m, i) => (
                <tr key={i}>
                  <th scope="row">{medidores.length > 1 ? `Medidor ${i + 1}` : "Leituras"}</th>
                  <td className="rel-num">
                    {m.anterior || "—"} → {m.atual || "—"}
                    {m.constante && ` · constante ${m.constante}`}
                  </td>
                </tr>
              ))}
              <tr><th scope="row">Consumo</th><td className="rel-num">{dados.consumo ? `${dados.consumo} kWh` : "—"}</td></tr>
              <tr><th scope="row">Bandeira tarifária</th><td>{dados.bandeira || "Não informada"}</td></tr>
              <tr><th scope="row">Base de cálculo do ICMS</th><td className="rel-num">{moeda(dados.baseIcms)}</td></tr>
              <tr><th scope="row">Alíquota do ICMS</th><td className="rel-num">{dados.aliquotaIcms ? `${dados.aliquotaIcms}%` : "—"}</td></tr>
              <tr><th scope="row">Valor do ICMS</th><td className="rel-num">{moeda(dados.valorIcms)}</td></tr>
            </tbody>
          </table>

          <table className="rel-tabela rel-tabela--itens">
            <caption>Composição financeira (itens faturados)</caption>
            <thead>
              <tr>
                <th scope="col">Item</th>
                <th scope="col" className="rel-dir">Quantidade</th>
                <th scope="col" className="rel-dir">Tarifa c/ tributos</th>
                <th scope="col" className="rel-dir">Tarifa s/ tributos</th>
                <th scope="col" className="rel-dir">Valor cobrado</th>
              </tr>
            </thead>
            <tbody>
              {dados.itens.map((item) => (
                <tr key={item.id}>
                  <th scope="row">{item.descricao}</th>
                  <td className="rel-num rel-dir">{[item.quantidade, item.unidade].filter(Boolean).join(" ") || "—"}</td>
                  <td className="rel-num rel-dir">{item.tarifa || "—"}</td>
                  <td className="rel-num rel-dir">{item.tarifaSemTributos || "—"}</td>
                  <td className="rel-num rel-dir">{moeda(item.valor)}</td>
                </tr>
              ))}
            </tbody>
            <tfoot>
              <tr>
                <th scope="row" colSpan={4}>Total da fatura</th>
                <td className="rel-num rel-dir">{moeda(dados.total)}</td>
              </tr>
            </tfoot>
          </table>
        </div>
      </section>

      {pergunta.trim() && (
        <section className="rel-secao rel-bloco">
          <h2>Sua pergunta</h2>
          <p className="rel-pergunta">“{pergunta.trim()}”</p>
          {resposta && organizada ? (
            <>
              {organizada.resumo && <p className="rel-resposta"><strong>Resultado:</strong> {textoItem(organizada.resumo)}</p>}
              {partes.filter((s) => !ehFundamentacao(s.titulo)).map((s, i) => (
                <div key={i} className="rel-resposta-secao">
                  {s.titulo && <h3>{s.titulo}</h3>}
                  {s.blocos.map((b, j) =>
                    b.tipo === "lista" ? (
                      <ul key={j}>{b.itens.map((it, k) => <li key={k}>{textoItem(it)}</li>)}</ul>
                    ) : b.tipo === "titulo" ? null : (
                      <p key={j} className={b.tipo === "nota" ? "rel-apoio" : undefined}>{b.texto}</p>
                    ),
                  )}
                </div>
              ))}
              {notaDaResposta && (
                <p className="rel-apoio"><strong>Fundamentação normativa:</strong> texto literal na Nota {notaDaResposta} do apêndice.</p>
              )}
              {resposta.abstencao && <p className="rel-apoio">{resposta.motivo_abstencao}</p>}
            </>
          ) : (
            <p className="rel-apoio">A resposta não estava disponível no momento da impressão.</p>
          )}
        </section>
      )}

      <section className="rel-secao">
        <h2>Resultados da conferência</h2>
        <p className="rel-apoio">Ordenados por prioridade: divergências primeiro, compatíveis por último.</p>
        {ordenadas.map((d) => {
          const refs = porCartao.get(d.chave);
          const r = d.registro;
          return (
            <section key={d.chave} className={`rel-achado rel-achado--${tom(d.resultado)}`}>
              <header className="rel-achado-topo">
                <h3>{d.titulo}</h3>
                <p className="rel-selos">
                  <Selo tipo="nivel">Nível {d.nivel}</Selo>
                  <Selo tipo={tom(d.resultado)}>{d.resultado}</Selo>
                </p>
              </header>
              {d.comparacao && (
                <dl className="rel-comparacao">
                  <div><dt>Valor calculado</dt><dd className="rel-num">{d.comparacao.calculado}</dd></div>
                  <div><dt>Valor na fatura</dt><dd className="rel-num">{d.comparacao.fatura}</dd></div>
                  {d.comparacao.diferenca && (
                    <div><dt>Diferença (fatura − cálculo)</dt><dd className="rel-num">{d.comparacao.diferenca}</dd></div>
                  )}
                </dl>
              )}
              <p className="rel-explicacao">{d.explicacao}</p>
              {(r || refs?.fontes.length || refs?.notas.length) ? (
                <div className="rel-meta">
                  {r?.regra_aplicada && <p><strong>Regra aplicada:</strong> {r.regra_aplicada}</p>}
                  {r?.calculo && <p><strong>Cálculo:</strong> {r.calculo}</p>}
                  {r?.data_consulta && <p><strong>Consulta:</strong> {formatarData(r.data_consulta)}</p>}
                  {r?.limitacoes?.map((l) => <p key={l}><strong>Limitação:</strong> {l}</p>)}
                  {!!refs?.fontes.length && (
                    <p>
                      <strong>Fontes:</strong>{" "}
                      {refs.fontes.map((n) => `[F${n}] ${citacaoCurta(fontes[n - 1].citacao)}`).join(" · ")}
                    </p>
                  )}
                  {!!refs?.notas.length && (
                    <p>
                      <strong>Texto da norma:</strong> ver {refs.notas.map((n) => `Nota ${n}`).join(", ")} no apêndice.
                    </p>
                  )}
                </div>
              ) : null}
            </section>
          );
        })}
        {aviso && <p className="rel-apoio">{aviso}</p>}
      </section>

      {(notas.length > 0 || fontes.length > 0) && (
        <section className="rel-secao rel-apendice">
          <h2>Apêndice — notas normativas e fontes</h2>
          {notas.map((n) => (
            <div key={n.n} className="rel-nota">
              <h3>Nota {n.n} · {n.titulo}</h3>
              <blockquote>{n.texto}</blockquote>
            </div>
          ))}
          {fontes.length > 0 && (
            <ol className="rel-fontes">
              {fontes.map(({ n, citacao }) => (
                <li key={n}>
                  <strong>[F{n}]</strong> {citacaoCurta(citacao)}, vigência desde {formatarData(citacao.vigencia_inicio)}
                  {citacao.vigencia_fim ? ` até ${formatarData(citacao.vigencia_fim)}` : ""}. <span className="rel-url">{citacao.url}</span>
                </li>
              ))}
            </ol>
          )}
        </section>
      )}

      <footer className="rel-rodape">
        <p>{avisoLegal}</p>
        <p>Ferramenta acadêmica e informativa. Não substitui a distribuidora, a ANEEL, o Procon-DF nem a Defensoria Pública.</p>
      </footer>
    </article>
  );
}
