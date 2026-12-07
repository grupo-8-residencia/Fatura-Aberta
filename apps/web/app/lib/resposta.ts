import { formatarComparacao, formatarConsumo, formatarValoresComparados, formatarVigencia } from "./api";

/** Um item de lista da resposta: rótulo opcional, texto, valores do motor e fonte citada. */
export type ItemResposta = {
  rotulo?: string;
  texto: string;
  valores?: string;
  fonte?: string;
};

export type BlocoResposta =
  | { tipo: "titulo"; texto: string }
  | { tipo: "paragrafo"; texto: string }
  | { tipo: "nota"; texto: string }
  | { tipo: "lista"; itens: ItemResposta[]; conferencia: boolean };

export type RespostaOrganizada = {
  /** Pergunta ecoada pela API, sem aspas. */
  pergunta?: string;
  /** Resultado do motor quando a conferência tem um único item: a conclusão em uma frase. */
  resumo?: ItemResposta;
  blocos: BlocoResposta[];
};

const NUMERO = String.raw`-?\d+(?:\.\d+)?`;
const VALORES = new RegExp(String.raw`\s*\(calculado: (${NUMERO}); informado: (${NUMERO})\)$`);
const PERGUNTA = /^Pergunta(?: recebida)?: [“"]?(.*?)[”"]?$/;

/** Converte as linhas da API preservando a grafia das transcrições normativas. */
export function formatarTextoResposta(texto: string): string {
  return texto.split(/(“[^”]*”|"[^"]*"|«[^»]*»)/).map((trecho, indice) => {
    if (indice % 2) return trecho;
    return trecho
      .replace(new RegExp(String.raw`(\bconsumo )(${NUMERO})( kWh)`, "g"),
        (_, antes, numero, depois) => antes + formatarConsumo(numero) + depois)
      .replace(/vigência: (\d{4}-\d{2}-\d{2})(?: a (\d{4}-\d{2}-\d{2}))?/g,
        (_, inicio, fim) => formatarVigencia(inicio, fim))
      .replace(new RegExp(String.raw`\(calculado: (${NUMERO}); informado: (${NUMERO})\)`, "g"),
        (_, calculado, informado) => {
          const [esperado, cobrado] = formatarValoresComparados(calculado, informado);
          return `(calculado: ${esperado}; na fatura: ${cobrado})`;
        });
  }).join("");
}

/** Separa o último parêntese balanceado do fim da linha, se houver. */
function parenteseFinal(texto: string): [string, string] | null {
  if (!texto.endsWith(")")) return null;
  let profundidade = 0;
  for (let i = texto.length - 1; i >= 0; i--) {
    if (texto[i] === ")") profundidade++;
    else if (texto[i] === "(") {
      profundidade--;
      if (profundidade === 0) return [texto.slice(0, i).trimEnd(), texto.slice(i + 1, -1)];
    }
  }
  return null;
}

function itemDaLinha(linha: string, conferencia: boolean): ItemResposta {
  let texto = linha.slice(2).trim();
  const item: ItemResposta = { texto };
  const valores = VALORES.exec(texto);
  if (conferencia) {
    const separador = texto.indexOf(": ");
    if (separador > 0 && separador <= 60) {
      item.rotulo = texto.slice(0, separador);
      texto = texto.slice(separador + 2);
    }
  }
  if (valores) {
    item.valores = formatarComparacao(valores[1], valores[2], item.rotulo);
    texto = texto.replace(VALORES, "");
  } else {
    const fim = parenteseFinal(texto);
    if (fim && /\bart\.|\bnº|\bLei\b|Resolução|REN\b|REH\b/.test(fim[1])) {
      texto = fim[0];
      item.fonte = formatarTextoResposta(fim[1]);
    }
  }
  item.texto = formatarTextoResposta(texto);
  return item;
}

/**
 * Organiza o texto de /perguntar em blocos para a tela. O texto segue linhas fixas da API
 * (cabeçalhos que terminam em ":", itens com "- "). Nada é inventado: cada bloco vem de uma
 * linha recebida, e uma linha que não segue o padrão vira parágrafo.
 */
export function organizarResposta(texto: string): RespostaOrganizada {
  const organizada: RespostaOrganizada = { blocos: [] };
  let conferencia = false;
  for (const bruta of texto.split("\n")) {
    const linha = bruta.trim();
    if (!linha) continue;
    const blocos = organizada.blocos;
    const ultimo = blocos[blocos.length - 1];
    const pergunta = organizada.pergunta === undefined && blocos.length === 0 ? PERGUNTA.exec(linha) : null;
    if (pergunta) {
      organizada.pergunta = pergunta[1];
    } else if (linha.startsWith("- ")) {
      const item = itemDaLinha(linha, conferencia);
      if (ultimo?.tipo === "lista") ultimo.itens.push(item);
      else blocos.push({ tipo: "lista", itens: [item], conferencia });
    } else if (linha.startsWith("Isto é o texto da norma")) {
      blocos.push({ tipo: "nota", texto: linha });
    } else if (linha.endsWith(":") && ultimo?.tipo !== "titulo") {
      const titulo = linha.slice(0, -1);
      conferencia = /^Conferência/.test(titulo);
      blocos.push({ tipo: "titulo", texto: titulo });
    } else {
      const cabecalho = /^(Fundamentação normativa): (.+)$/.exec(linha);
      if (cabecalho) {
        conferencia = false;
        blocos.push({ tipo: "titulo", texto: cabecalho[1] });
        blocos.push({ tipo: "paragrafo", texto: formatarTextoResposta(cabecalho[2]) });
      } else {
        blocos.push({ tipo: "paragrafo", texto: formatarTextoResposta(linha) });
      }
    }
  }
  const listas = organizada.blocos.filter((b): b is Extract<BlocoResposta, { tipo: "lista" }> => b.tipo === "lista" && b.conferencia);
  if (listas.length === 1 && listas[0].itens.length === 1) {
    organizada.resumo = listas[0].itens[0];
    const indice = organizada.blocos.indexOf(listas[0]);
    const titulo = organizada.blocos[indice - 1];
    organizada.blocos.splice(titulo?.tipo === "titulo" ? indice - 1 : indice, titulo?.tipo === "titulo" ? 2 : 1);
  }
  return organizada;
}
