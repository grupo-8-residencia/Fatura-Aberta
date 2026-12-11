/**
 * Contrato com a API (`POST /analisar`): monta a `Fatura` a partir dos campos confirmados e
 * converte cada `Achado` em um cartão de decisão. Os tipos espelham `fa_contratos`.
 */

export type Nivel = "A" | "B" | "C";

export type Citacao = {
  ato: string;
  dispositivo: string;
  vigencia_inicio: string;
  vigencia_fim?: string | null;
  url: string;
};

/** Categoria do achado (contrato 1.1.0): as cinco classes da análise jurídico-regulatória. */
export type CategoriaAchado =
  | "compativel"
  | "divergencia_identificada"
  | "verificacao_necessaria"
  | "dados_insuficientes"
  | "fora_do_escopo";

/** O que permite refazer e questionar o achado (fonte e vigência ficam em `citacoes`). */
export type RegistroAuditavel = {
  regra_aplicada: string;
  calculo?: string | null;
  data_consulta?: string | null;
  limitacoes?: string[];
};

export type Achado = {
  item: string;
  nivel: Nivel;
  descricao: string;
  valor_esperado?: string | null;
  valor_cobrado?: string | null;
  citacoes?: Citacao[];
  abstencao?: boolean;
  categoria?: CategoriaAchado | null;
  registro?: RegistroAuditavel | null;
};

export type RespostaAnalise = { achados: Achado[]; aviso?: string | null };

export type ItemDigitado = {
  id: number;
  descricao: string;
  quantidade: string;
  unidade: string;
  tarifa: string;
  tarifaSemTributos: string;
  valor: string;
};

export type DadosConfirmados = {
  distribuidora: string;
  grupoTarifario: string;
  baseIcms: string;
  valorIcms: string;
  medidores: { leituraAnterior: string; leituraAtual: string; constante: string }[];
  mesReferencia: string;
  leituraAnterior: string;
  leituraAtual: string;
  consumo: string;
  /** Somente meses impressos na fatura atual; nunca persistidos no navegador. */
  historicoConsumo?: { id: number; mesReferencia: string; consumo: string }[];
  historicoConsumoParcial?: boolean;
  /** Opcionais: vazios quando a fatura não informa, e então não entram na conferência. */
  bandeira: string;
  aliquotaIcms: string;
  itens: ItemDigitado[];
  total: string;
};

export type Resultado =
  | "Compatível"
  | "Divergência identificada"
  | "Não foi possível concluir"
  | "Referência normativa"
  | "Verificação necessária"
  | "Dados insuficientes"
  | "Fora do escopo";

/** Resultados que não concluem sobre a cobrança (pedem atenção e orientação no cartão). */
export const RESULTADOS_SEM_CONCLUSAO: readonly Resultado[] = [
  "Não foi possível concluir",
  "Verificação necessária",
  "Dados insuficientes",
  "Fora do escopo",
];

export type Decisao = {
  chave: string;
  titulo: string;
  nivel: Nivel;
  resultado: Resultado;
  explicacao: string;
  valores?: string;
  /** Valores comparados, já formatados, para o relatório impresso. */
  comparacao?: { calculado: string; fatura: string; diferenca?: string };
  fontes: Citacao[];
  /** Explicações do nível C para o mesmo item. */
  explicacoes: Decisao[];
  /** Regra, cálculo e limitações do achado (vazio para explicações dos agentes). */
  registro?: RegistroAuditavel | null;
};

export const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "/api";

/** "14.512" -> "14512"; "1.234,56" -> "1234.56". */
export function numeroParaApi(valor: string): string {
  return valor.trim().replaceAll(".", "").replace(",", ".");
}

/** Soma exata dos itens, com a maior escala necessária entre os valores digitados. */
export function somarItens(itens: ItemDigitado[]): string {
  const valores = itens.map((item) => numeroParaApi(item.valor)).filter((valor) => /^-?\d+(?:\.\d+)?$/.test(valor));
  const partes = valores.map((valor) => valor.split("."));
  const casas = partes.reduce((maior, [, fracao = ""]) => Math.max(maior, fracao.length), 2);
  const total = partes.reduce(
    (soma, [inteiro, fracao = ""]) => soma + BigInt(inteiro + fracao.padEnd(casas, "0")),
    BigInt(0),
  );
  return decimalBrasileiro(deslocarDecimal(total.toString(), -casas), 2);
}

/** "10/2026" -> "2026-10-01". */
export function mesParaApi(mes: string): string {
  const [m, a] = mes.split("/");
  return `${a}-${m}-01`;
}

/** Mantém as casas decimais recebidas, para campos editáveis e leituras. */
export function formatarNumero(valor: string): string {
  return decimalBrasileiro(valor);
}

/** Arredonda a apresentação do cartão usando aritmética decimal exata. */
export function formatarValorCartao(valor: string, casas = 2): string {
  const expandido = /e/i.test(valor) ? deslocarDecimal(valor, 0) : valor;
  const partes = /^(-?)(\d+)(?:\.(\d+))?$/.exec(expandido);
  if (!partes) return formatarNumero(valor);
  const [, sinal, inteiro, fracao = ""] = partes;
  const escala = BigInt(10) ** BigInt(casas);
  const conservada = fracao.slice(0, casas).padEnd(casas, "0");
  const arredondamento = Number(fracao[casas] ?? "0") >= 5 ? BigInt(1) : BigInt(0);
  const absoluto = BigInt(inteiro) * escala + BigInt(conservada || "0") + arredondamento;
  const texto = absoluto.toString().padStart(casas + 1, "0");
  const decimal = casas ? `${texto.slice(0, -casas)}.${texto.slice(-casas)}` : texto;
  return decimalBrasileiro(`${sinal && absoluto !== BigInt(0) ? "-" : ""}${decimal}`, casas);
}

/** Exibe o consumo confirmado sem perder casas significativas. */
export function formatarConsumo(valor: string): string {
  return decimalBrasileiro(deslocarDecimal(valor, 0), 2);
}

/** Mantém os valores distintos visíveis quando o arredondamento os igualaria. */
export function formatarValoresComparados(esperado: string, cobrado: string, item = ""): [string, string] {
  // Tarifas unitárias usam mais casas decimais que os subtotais em reais.
  const casas = item === "Tarifa TUSD+TE" || item === "Bandeira tarifária" ? 5 : 2;
  const calculado = formatarValorCartao(esperado, casas);
  const informado = formatarValorCartao(cobrado, casas);
  if (calculado !== informado) return [calculado, informado];

  const esperadoExato = deslocarDecimal(esperado, 0);
  const cobradoExato = deslocarDecimal(cobrado, 0);
  if (esperadoExato === cobradoExato) return [calculado, informado];

  const precisao = Math.max(
    casas,
    esperadoExato.split(".")[1]?.length ?? 0,
    cobradoExato.split(".")[1]?.length ?? 0,
  );
  return [decimalBrasileiro(esperadoExato, precisao), decimalBrasileiro(cobradoExato, precisao)];
}

export function formatarComparacao(esperado: string, cobrado: string, item?: string): string {
  const [calculado, informado] = formatarValoresComparados(esperado, cobrado, item);
  return `Valor calculado: ${calculado} · Valor na fatura: ${informado}`;
}

/**
 * Calculado, valor na fatura e a diferença (fatura menos cálculo), quando os dois são números.
 * A diferença usa as casas decimais do valor mais preciso, para não esconder centavos.
 */
export function compararValores(esperado: string, cobrado: string, item?: string) {
  const [calculado, fatura] = formatarValoresComparados(esperado, cobrado, item);
  const numero = /^-?\d+(?:\.\d+)?$/;
  if (!numero.test(esperado) || !numero.test(cobrado)) return { calculado, fatura };
  const casas = Math.max(2, ...[esperado, cobrado].map((v) => v.split(".")[1]?.length ?? 0));
  const escala = 10 ** casas;
  const centesimos = Math.round(Number(cobrado) * escala) - Math.round(Number(esperado) * escala);
  if (centesimos === 0) return { calculado, fatura };
  const absoluto = (Math.abs(centesimos) / escala).toLocaleString("pt-BR", {
    minimumFractionDigits: casas,
    maximumFractionDigits: casas,
  });
  return { calculado, fatura, diferenca: `${centesimos > 0 ? "+" : "−"}${absoluto}` };
}

/** Formata `calculado = X; informado = Y` do registro auditável sem expor casas artificiais. */
export function formatarCalculoRegistro(calculo: string, item?: string): string {
  const m = /^calculado\s*=\s*(-?\d+(?:\.\d+)?)\s*;\s*informado\s*=\s*(-?\d+(?:\.\d+)?)$/i.exec(
    calculo.trim(),
  );
  if (!m) return calculo;
  return formatarComparacao(m[1], m[2], item);
}

/** "2022-01-03" -> "03/01/2022". */
export function formatarData(iso: string): string {
  const [a, m, d] = iso.split("-");
  return d && m && a ? `${d}/${m}/${a}` : iso;
}

export function formatarVigencia(inicio: string, fim?: string | null): string {
  const inicioFormatado = formatarData(inicio);
  return fim
    ? `vigência de ${inicioFormatado} a ${formatarData(fim)}`
    : `vigência desde ${inicioFormatado}`;
}

export function montarFatura(dados: DadosConfirmados): FaturaApi {
  return {
    distribuidora: dados.distribuidora.trim(),
    mes_referencia: mesParaApi(dados.mesReferencia),
    grupo_tarifario: dados.grupoTarifario.trim().toUpperCase(),
    ...(dados.leituraAnterior && dados.medidores.length < 2 ? { leitura_anterior: numeroParaApi(dados.leituraAnterior) } : {}),
    ...(dados.leituraAtual && dados.medidores.length < 2 ? { leitura_atual: numeroParaApi(dados.leituraAtual) } : {}),
    ...(dados.baseIcms ? { base_icms: numeroParaApi(dados.baseIcms) } : {}),
    ...(dados.valorIcms ? { valor_icms: numeroParaApi(dados.valorIcms) } : {}),
    medidores: dados.medidores.map((m, indice) => ({
      leitura_anterior: numeroParaApi(indice === 0 ? dados.leituraAnterior : m.leituraAnterior),
      leitura_atual: numeroParaApi(indice === 0 ? dados.leituraAtual : m.leituraAtual),
      constante: numeroParaApi(m.constante),
    })),
    consumo_kwh: numeroParaApi(dados.consumo),
    ...((dados.historicoConsumo?.length ?? 0) > 0 ? {
      historico_consumo: [...(dados.historicoConsumo ?? [])]
        .sort((a, b) => mesParaApi(a.mesReferencia).localeCompare(mesParaApi(b.mesReferencia)))
        .map((item) => ({ mes_referencia: mesParaApi(item.mesReferencia), consumo_kwh: numeroParaApi(item.consumo) })),
    } : {}),
    ...(dados.historicoConsumoParcial ? { historico_consumo_parcial: true } : {}),
    itens: dados.itens.map((item) => ({
      descricao: item.descricao.trim(),
      ...(item.quantidade.trim() ? { quantidade: numeroParaApi(item.quantidade) } : {}),
      ...(item.unidade.trim() ? { unidade: item.unidade.trim() } : {}),
      ...(item.tarifaSemTributos.trim() ? { tarifa_sem_tributos: numeroParaApi(item.tarifaSemTributos) } : {}),
      ...(item.tarifa.trim() ? { tarifa: numeroParaApi(item.tarifa) } : {}),
      valor: numeroParaApi(item.valor),
    })),
    total: numeroParaApi(dados.total),
    ...(dados.bandeira.trim() ? { bandeira: dados.bandeira.trim() } : {}),
    // A tela mostra a alíquota em porcentagem (12,00); a API recebe a fração (0.12).
    ...(dados.aliquotaIcms.trim()
      ? { aliquota_icms: deslocarDecimal(numeroParaApi(dados.aliquotaIcms), -2) }
      : {}),
  };
}

function divergente(a: Achado): boolean {
  return (
    !a.abstencao &&
    a.valor_esperado != null &&
    a.valor_cobrado != null &&
    deslocarDecimal(a.valor_esperado, 0) !== deslocarDecimal(a.valor_cobrado, 0)
  );
}

/**
 * Resultado do cartão. Um achado fora do nível A, sem abstenção e sem valores para comparar, é a
 * explicação de um agente (referência normativa do item), e não uma conclusão de compatibilidade.
 */
function resultadoDe(a: Achado): Resultado {
  const porCategoria = resultadoDaCategoria(a.categoria);
  if (porCategoria) return porCategoria;
  if (a.abstencao) return "Não foi possível concluir";
  if (divergente(a)) return "Divergência identificada";
  const semValores = a.valor_esperado == null || a.valor_cobrado == null;
  if (a.nivel !== "A" && semValores) return "Referência normativa";
  return "Compatível";
}

/** Rótulo do cartão para a categoria do contrato; `undefined` para achados sem categoria. */
function resultadoDaCategoria(categoria: CategoriaAchado | null | undefined): Resultado | undefined {
  switch (categoria) {
    case "compativel":
      return "Compatível";
    case "divergencia_identificada":
      return "Divergência identificada";
    case "verificacao_necessaria":
      return "Verificação necessária";
    case "dados_insuficientes":
      return "Dados insuficientes";
    case "fora_do_escopo":
      return "Fora do escopo";
    default:
      return undefined;
  }
}

export function paraDecisao(a: Achado, indice: number): Decisao {
  const resultado = resultadoDe(a);
  const valores =
    a.valor_esperado != null && a.valor_cobrado != null
      ? formatarComparacao(a.valor_esperado, a.valor_cobrado, a.item)
      : undefined;
  const comparacao =
    a.valor_esperado != null && a.valor_cobrado != null
      ? compararValores(a.valor_esperado, a.valor_cobrado, a.item)
      : undefined;
  return {
    registro: a.registro ?? null,
    comparacao,
    chave: `${indice}-${a.nivel}-${a.item}`,
    titulo: a.item,
    nivel: a.nivel,
    resultado,
    explicacao: a.descricao,
    valores,
    fontes: a.citacoes ?? [],
    explicacoes: [],
  };
}

/**
 * Mostra as checagens determinísticas A e B em cartões próprios.
 * Agrupa a explicação complementar C no cartão A do mesmo item, quando houver.
 */
export function montarDecisoes(achados: Achado[]): Decisao[] {
  const todas = achados.map(paraDecisao);
  const doMotor = new Map<string, Decisao>();
  for (const d of todas) {
    if (d.nivel === "A" && !doMotor.has(d.titulo)) doMotor.set(d.titulo, d);
  }
  const cartoes: Decisao[] = [];
  for (const d of todas) {
    const principal = doMotor.get(d.titulo);
    if (d.nivel === "C" && principal) {
      principal.explicacoes.push(d);
    } else {
      cartoes.push(d);
    }
  }
  return cartoes;
}

export async function analisarFatura(dados: DadosConfirmados, signal?: AbortSignal): Promise<RespostaAnalise> {
  const resposta = await fetch(`${API_URL}/analisar`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify(montarFatura(dados)),
    signal: prazo(signal, TEMPO_LIMITE_TEXTO_MS),
  });
  if (!resposta.ok) {
    throw erroHttp(resposta);
  }
  const dadosRecebidos: unknown = await resposta.json();
  if (!objeto(dadosRecebidos) || !Array.isArray(dadosRecebidos.achados) || !dadosRecebidos.achados.every(achadoValido) ||
      !textoOpcional(dadosRecebidos.aviso)) {
    throw new Error("A API devolveu um resultado em formato inesperado. Tente novamente.");
  }
  return dadosRecebidos as RespostaAnalise;
}

/** Fatura como a API devolve (`fa_contratos.Fatura`): números como texto com ponto decimal. */
export type FaturaApi = {
  distribuidora: string;
  grupo_tarifario?: string;
  base_icms?: string | null;
  valor_icms?: string | null;
  medidores?: {
    leitura_anterior: string;
    leitura_atual: string;
    constante: string;
  }[];
  mes_referencia: string;
  leitura_anterior?: string | null;
  leitura_atual?: string | null;
  consumo_kwh: string;
  historico_consumo?: { mes_referencia: string; consumo_kwh: string }[];
  historico_consumo_parcial?: boolean;
  itens: {
    descricao: string;
    quantidade?: string | null;
    unidade?: string | null;
    tarifa?: string | null;
    tarifa_sem_tributos?: string | null;
    valor: string;
  }[];
  total: string;
  bandeira?: string | null;
  aliquota_icms?: string | null;
};

/** Resposta de `POST /extrair`: campos lidos do PDF para confirmar, ou o motivo claro da falha. */
export type RespostaExtracao = {
  fatura?: FaturaApi | null;
  candidata?: CandidataApi | null;
  erro?: string | null;
  motivo?: string | null;
  /** Campos obrigatórios que a foto não trouxe (só vem em `POST /extrair-foto`). */
  pendentes?: string[] | null;
};

/** Resposta de `POST /perguntar` usada na tela (os demais campos existem e são ignorados aqui). */
export type RespostaPergunta = {
  resposta: string;
  citacoes: Citacao[];
  abstencao: boolean;
  origem: string;
  motivo_abstencao: string;
  aviso?: string | null;
  modo: "texto" | "fatura";
};

export const PDF_TAMANHO_MAXIMO_BYTES = 5 * 1024 * 1024;

/** Desloca a vírgula usando o texto decimal. Pesos tarifários e leituras não passam por float. */
function deslocarDecimal(valor: string, casas: number): string {
  const m = /^(-?)(\d+)(?:\.(\d+))?(?:e([+-]?\d+))?$/i.exec(valor);
  if (!m) return valor;
  const [, sinal, inteiro, fracao = "", expoente = "0"] = m;
  const posicao = inteiro.length + Number(expoente) + casas;
  if (Math.abs(posicao) > 1000) return valor;
  const digitos = inteiro + fracao;
  const esquerda = posicao <= 0 ? "0" : digitos.slice(0, posicao).padEnd(posicao, "0");
  const direita = ("0".repeat(Math.max(0, -posicao)) + digitos.slice(Math.max(0, posicao))).replace(/0+$/, "");
  const inteiroNormalizado = esquerda.replace(/^0+(?=\d)/, "");
  const negativo = sinal && (inteiroNormalizado !== "0" || direita) ? "-" : "";
  return negativo + inteiroNormalizado + (direita ? "." + direita : "");
}

function decimalBrasileiro(valor?: string | null, minimo = 0): string {
  if (valor == null || valor === "") return "";
  const expandido = /e/i.test(valor) ? deslocarDecimal(valor, 0) : valor;
  const [inteiro, fracao = ""] = expandido.split(".");
  const parte = inteiro.replace(/\B(?=(\d{3})+(?!\d))/g, ".");
  const centavos = fracao.padEnd(minimo, "0");
  return parte + (centavos ? "," + centavos : "");
}

export function mesDaApi(iso: string): string {
  const [a, m] = iso.split("-");
  return m && a ? `${m}/${a}` : "";
}

export const ITEM_VAZIO: ItemDigitado = {
  id: 1, descricao: "", quantidade: "", unidade: "", tarifa: "", tarifaSemTributos: "", valor: "",
};

export const DADOS_VAZIOS: DadosConfirmados = {
  distribuidora: "", grupoTarifario: "", mesReferencia: "", leituraAnterior: "", leituraAtual: "",
  consumo: "", bandeira: "", aliquotaIcms: "", baseIcms: "", valorIcms: "", medidores: [],
  itens: [], total: "",
  historicoConsumo: [], historicoConsumoParcial: false,
};

export function faturaParaDados(f: FaturaApi): DadosConfirmados {
  const medidores = (f.medidores ?? []).map(m => ({
    leituraAnterior: decimalBrasileiro(m.leitura_anterior),
    leituraAtual: decimalBrasileiro(m.leitura_atual),
    constante: decimalBrasileiro(m.constante),
  }));
  return {
    distribuidora: f.distribuidora,
    grupoTarifario: f.grupo_tarifario ?? "",
    mesReferencia: mesDaApi(f.mes_referencia),
    medidores,
    leituraAnterior: medidores[0]?.leituraAnterior ?? decimalBrasileiro(f.leitura_anterior),
    leituraAtual: medidores[0]?.leituraAtual ?? decimalBrasileiro(f.leitura_atual),
    consumo: decimalBrasileiro(f.consumo_kwh),
    historicoConsumo: (f.historico_consumo ?? []).map((item, i) => ({
      id: i + 1, mesReferencia: mesDaApi(item.mes_referencia), consumo: decimalBrasileiro(item.consumo_kwh),
    })),
    historicoConsumoParcial: f.historico_consumo_parcial ?? false,
    bandeira: f.bandeira ?? "",
    baseIcms: decimalBrasileiro(f.base_icms, 2),
    valorIcms: decimalBrasileiro(f.valor_icms, 2),
    aliquotaIcms: f.aliquota_icms != null ? decimalBrasileiro(deslocarDecimal(f.aliquota_icms, 2), 2) : "",
    itens: f.itens.map((item, i) => ({
      id: i + 1, descricao: item.descricao, unidade: item.unidade ?? "",
      quantidade: decimalBrasileiro(item.quantidade),
      tarifa: decimalBrasileiro(item.tarifa),
      tarifaSemTributos: decimalBrasileiro(item.tarifa_sem_tributos),
      valor: decimalBrasileiro(item.valor, 2),
    })),
    total: decimalBrasileiro(f.total, 2),
  };
}

type CamposCandidatos<T> = { [K in keyof T]?: string | null };
type ItemCandidato = CamposCandidatos<FaturaApi["itens"][number]>;
export type CandidataApi = CamposCandidatos<Omit<FaturaApi, "itens" | "medidores" | "historico_consumo" | "historico_consumo_parcial">> & {
  itens?: ItemCandidato[];
  medidores?: CamposCandidatos<NonNullable<FaturaApi["medidores"]>[number]>[];
  historico_consumo?: { mes_referencia?: string | null; consumo_kwh?: string | null }[];
  historico_consumo_parcial?: boolean;
};

/** A candidata higienizada contém os valores impressos, ainda em formato brasileiro. */
export function candidataParaDados(f: CandidataApi): DadosConfirmados {
  const numero = (v?: string | null) => (v ?? "").replace(/R\$|%|\s/g, "").replace(/^(.+)-$/, "-$1");
  const medidores = (f.medidores ?? []).map(m => ({
    leituraAnterior: numero(m.leitura_anterior), leituraAtual: numero(m.leitura_atual),
    constante: numero(m.constante),
  }));
  return {
    distribuidora: f.distribuidora ?? "", grupoTarifario: f.grupo_tarifario ?? "",
    mesReferencia: (f.mes_referencia ?? "").replace(/^(\d)\//, "0$1/"),
    leituraAnterior: medidores[0]?.leituraAnterior ?? numero(f.leitura_anterior),
    leituraAtual: medidores[0]?.leituraAtual ?? numero(f.leitura_atual), medidores,
    consumo: numero(f.consumo_kwh), bandeira: f.bandeira ?? "", aliquotaIcms: numero(f.aliquota_icms),
    historicoConsumo: (f.historico_consumo ?? []).map((item, i) => ({
      id: i + 1, mesReferencia: item.mes_referencia ?? "", consumo: numero(item.consumo_kwh),
    })),
    historicoConsumoParcial: f.historico_consumo_parcial ?? false,
    baseIcms: numero(f.base_icms), valorIcms: numero(f.valor_icms), total: numero(f.total),
    itens: (f.itens ?? []).map((i, n) => ({
      id: n + 1, descricao: i.descricao ?? "", quantidade: numero(i.quantidade), unidade: i.unidade ?? "",
      tarifa: numero(i.tarifa), tarifaSemTributos: numero(i.tarifa_sem_tributos), valor: numero(i.valor),
    })),
  };
}

function paraBase64(bytes: Uint8Array): string {
  let binario = "";
  for (let i = 0; i < bytes.length; i += 0x8000) {
    binario += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
  }
  return btoa(binario);
}

/** Prazos do navegador: a leitura de foto roda um modelo local e pode levar minutos. */
const TEMPO_LIMITE_TEXTO_MS = 75_000;
const TEMPO_LIMITE_FOTO_MS = 330_000;

function erroHttp(resposta: Response) {
  if (resposta.status === 429) return new Error("Há muitas solicitações. Aguarde um pouco e tente novamente.");
  if (resposta.status === 413) return new Error("O arquivo excede o limite aceito para envio.");
  if (resposta.status === 503) return new Error("Serviço temporariamente indisponível. Tente novamente.");
  return new Error(`A API respondeu ${resposta.status}.`);
}

function prazo(signal: AbortSignal | undefined, ms: number) {
  const limite = AbortSignal.timeout(ms);
  return signal ? AbortSignal.any([signal, limite]) : limite;
}

export const FORMATOS_FOTO = ["image/jpeg", "image/png", "image/webp"];
export const FORMATOS_HEIF = ["image/heic", "image/heif", "image/heic-sequence", "image/heif-sequence"];
export const ACEITAR_FOTO = [...FORMATOS_FOTO, ...FORMATOS_HEIF, ".heic", ".heif"].join(",");
export const FOTO_TAMANHO_MAXIMO_BYTES = 10 * 1024 * 1024;

export async function extrairPdf(arquivo: File, signal?: AbortSignal): Promise<RespostaExtracao> {
  if (arquivo.size > PDF_TAMANHO_MAXIMO_BYTES) {
    return { erro: "O arquivo passa de 5 MB. Envie só as páginas da fatura ou digite os dados.", motivo: "tamanho" };
  }
  const dados = new Uint8Array(await arquivo.arrayBuffer());
  if (new TextDecoder().decode(dados.subarray(0, 5)) !== "%PDF-") {
    return { erro: "Selecione um arquivo PDF válido ou digite os dados.", motivo: "arquivo_invalido" };
  }
  const pdf_base64 = paraBase64(dados);
  const resposta = await fetch(`${API_URL}/extrair`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ pdf_base64 }),
    signal: prazo(signal, TEMPO_LIMITE_FOTO_MS),
  });
  if (resposta.status === 422) {
    const corpo: unknown = await resposta.json().catch(() => null);
    if (
      typeof corpo === "object" && corpo !== null &&
      "motivo" in corpo && typeof corpo.motivo === "string" &&
      "erro" in corpo && typeof corpo.erro === "string"
    ) {
      return { erro: corpo.erro, motivo: corpo.motivo };
    }
    return { erro: "O arquivo não parece um PDF válido ou passa do tamanho aceito.", motivo: "arquivo_invalido" };
  }
  if (resposta.status === 504) {
    return { erro: "A leitura do PDF demorou demais. Tente de novo ou digite os dados.", motivo: "tempo_esgotado" };
  }
  if (!resposta.ok) throw erroHttp(resposta);
  return lerExtracao(resposta);
}

/** Envia a foto preparada pelo navegador ao leitor de imagens da API. */
export async function extrairFoto(arquivo: File, signal?: AbortSignal): Promise<RespostaExtracao> {
  if (!FORMATOS_FOTO.includes(arquivo.type)) {
    return {
      erro: "Use uma foto em JPG, PNG ou WEBP. Fotos HEIC do iPhone não são aceitas: troque o formato da câmera para JPEG ou envie o PDF.",
      motivo: "formato",
    };
  }
  if (arquivo.size > FOTO_TAMANHO_MAXIMO_BYTES) {
    return { erro: "A foto passa de 10 MB. Tire outra foto ou envie o PDF.", motivo: "tamanho" };
  }
  const imagem_base64 = paraBase64(new Uint8Array(await arquivo.arrayBuffer()));
  const resposta = await fetch(`${API_URL}/extrair-foto`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ imagem_base64 }),
    signal: prazo(signal, TEMPO_LIMITE_FOTO_MS),
  });
  if (resposta.status === 422) {
    return { erro: "Não foi possível enviar esta foto. Tente outra ou envie o PDF.", motivo: "arquivo_invalido" };
  }
  if (resposta.status === 503) {
    return {
      erro: "O leitor de fotos não está disponível agora. Envie o PDF da fatura ou digite os dados.",
      motivo: "leitor_indisponivel",
    };
  }
  if (resposta.status === 504) {
    return { erro: "A leitura da foto demorou demais. Tente outra foto ou digite os dados.", motivo: "tempo_esgotado" };
  }
  if (!resposta.ok) throw erroHttp(resposta);
  return lerExtracao(resposta);
}

export async function perguntar(dados: DadosConfirmados, pergunta: string, signal?: AbortSignal): Promise<RespostaPergunta> {
  const resposta = await fetch(`${API_URL}/perguntar`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ pergunta: pergunta.trim(), fatura: montarFatura(dados) }),
    signal: prazo(signal, TEMPO_LIMITE_TEXTO_MS),
  });
  if (!resposta.ok) throw erroHttp(resposta);
  const corpo: unknown = await resposta.json();
  if (!objeto(corpo) || typeof corpo.resposta !== "string" || !citacoesValidas(corpo.citacoes) ||
      typeof corpo.abstencao !== "boolean" || typeof corpo.origem !== "string" ||
      typeof corpo.motivo_abstencao !== "string" || !textoOpcional(corpo.aviso) ||
      (corpo.modo !== "fatura" && corpo.modo !== "texto")) {
    throw new Error("A API devolveu uma resposta à pergunta em formato inesperado.");
  }
  return corpo as RespostaPergunta;
}

function objeto(valor: unknown): valor is Record<string, unknown> {
  return typeof valor === "object" && valor !== null && !Array.isArray(valor);
}

function textoOpcional(valor: unknown): boolean {
  return valor == null || typeof valor === "string";
}

function listaValida(valor: unknown, validarItem: (item: unknown) => boolean): boolean {
  return Array.isArray(valor) && valor.every(validarItem);
}

function citacoesValidas(valor: unknown): boolean {
  return listaValida(valor, (c) =>
    objeto(c) && typeof c.ato === "string" && typeof c.dispositivo === "string" &&
    typeof c.vigencia_inicio === "string" && textoOpcional(c.vigencia_fim) &&
    typeof c.url === "string" && /^https?:\/\//i.test(c.url),
  );
}

function achadoValido(valor: unknown): boolean {
  if (!objeto(valor)) return false;
  const { registro, citacoes, nivel } = valor;
  return typeof valor.item === "string" && typeof valor.descricao === "string" &&
    (nivel === "A" || nivel === "B" || nivel === "C") &&
    (citacoes == null || citacoesValidas(citacoes)) &&
    textoOpcional(valor.valor_esperado) && textoOpcional(valor.valor_cobrado) &&
    (registro == null || (objeto(registro) && typeof registro.regra_aplicada === "string" &&
      textoOpcional(registro.calculo) && textoOpcional(registro.data_consulta) &&
      (registro.limitacoes == null || listaValida(registro.limitacoes, (x) => typeof x === "string"))));
}

const CAMPOS_FATURA_API = [
  "distribuidora", "grupo_tarifario", "mes_referencia", "consumo_kwh", "total",
  "leitura_anterior", "leitura_atual", "bandeira", "base_icms", "valor_icms", "aliquota_icms",
] as const;
const CAMPOS_ITEM_API = ["descricao", "quantidade", "unidade", "tarifa", "tarifa_sem_tributos", "valor"] as const;
const CAMPOS_MEDIDOR_API = ["leitura_anterior", "leitura_atual", "constante"] as const;

function formatoExtracao(valor: unknown, parcial: boolean): boolean {
  if (!objeto(valor)) return false;
  if (!parcial && !["distribuidora", "mes_referencia", "consumo_kwh", "total"].every((chave) => typeof valor[chave] === "string")) {
    return false;
  }
  return CAMPOS_FATURA_API.every((chave) => textoOpcional(valor[chave])) &&
    (valor.historico_consumo_parcial == null || typeof valor.historico_consumo_parcial === "boolean") &&
    (valor.historico_consumo == null || listaValida(valor.historico_consumo, (h) => objeto(h) &&
      textoOpcional(h.mes_referencia) && textoOpcional(h.consumo_kwh))) &&
    (parcial && valor.itens == null || listaValida(valor.itens, (i) => objeto(i) &&
      (parcial || typeof i.descricao === "string" && typeof i.valor === "string") &&
      CAMPOS_ITEM_API.every((chave) => textoOpcional(i[chave])))) &&
    (valor.medidores == null || listaValida(valor.medidores, (m) => objeto(m) &&
      CAMPOS_MEDIDOR_API.every((chave) => parcial ? textoOpcional(m[chave]) : typeof m[chave] === "string")));
}

async function lerExtracao(resposta: Response): Promise<RespostaExtracao> {
  const corpo: unknown = await resposta.json();
  if (!objeto(corpo) || !textoOpcional(corpo.erro) || !textoOpcional(corpo.motivo) ||
      (corpo.pendentes != null && !listaValida(corpo.pendentes, (campo) => typeof campo === "string")) ||
      (corpo.fatura != null && !formatoExtracao(corpo.fatura, false)) ||
      (corpo.candidata != null && !formatoExtracao(corpo.candidata, true))) {
    throw new Error("O leitor devolveu dados em formato inesperado. Tente outro arquivo ou digite os valores.");
  }
  return corpo as RespostaExtracao;
}
