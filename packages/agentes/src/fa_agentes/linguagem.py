"""Classificação contextual RF-15 conforme as seções 6 e 6.3 do relatório jurídico-regulatório."""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from enum import IntEnum, StrEnum

from fa_rag import DocumentoNormativo


class NivelRF15(IntEnum):
    PERMITIDO = 1
    EXIGE_REVISAO = 2
    PROIBIDO = 3


class ContextoRF15(StrEnum):
    CITACAO_LITERAL = "citacao_literal"
    DELIMITACAO_ESCOPO = "delimitacao_escopo"
    INFORMACAO_GERAL = "informacao_geral"
    MENCAO_AMBIGUA = "mencao_ambigua"
    CONCLUSAO_AUTOMATICA = "conclusao_automatica"


@dataclass(frozen=True, slots=True)
class Violacao:
    """Entrada de auditoria de uma ocorrência (inclusive quando o contexto a permite)."""

    regra: str
    termo: str
    nivel: NivelRF15 = NivelRF15.PROIBIDO
    contexto: ContextoRF15 = ContextoRF15.CONCLUSAO_AUTOMATICA
    trecho: str = ""


@dataclass(frozen=True, slots=True)
class ClassificacaoRF15:
    nivel: NivelRF15
    ocorrencias: tuple[Violacao, ...]


REGRAS: dict[str, tuple[str, ...]] = {
    "qualificacao_juridica": (
        "ilegal",
        "ilegalidade",
        "ilegalmente",
        "ilicito",
        "ilicito contratual",
        "crime",
        "criminoso",
        "criminosa",
        "fraude",
        "golpe",
        "estelionato",
        "roubo",
        "extorsao",
        "cobranca abusiva",
        "cobranca fraudulenta",
        "pratica abusiva",
        "conduta abusiva",
        "conduta fraudulenta",
        "sem respaldo legal",
        "sem amparo legal",
        "sem base legal",
        "abuso",
        "ma-fe",
        "ma fe",
        "descumprimento legal",
        "dolo",
        "doloso",
        "dolosa",
    ),
    "reparacao_financeira": (
        "restituicao",
        "ressarcimento",
        "ressarcido",
        "ressarcida",
        "repeticao de indebito",
        "dano moral",
        "dano material",
        "indenizacao",
        "devolucao em dobro",
        "devolvida em dobro",
        "devolvido em dobro",
        "enriquecimento ilicito",
        "enriquecimento sem causa",
        "obrigacao de indenizar",
    ),
    "aconselhamento_processual": (
        "acao judicial",
        "juizado especial",
        "pequenas causas",
        "peticao inicial",
        "causa ganha",
        "processar",
    ),
    "declaracao_de_direito": (
        "direito adquirido",
        "valor devido",
        "debito inexistente",
    ),
}

TERMOS_SEMPRE_VEDADOS = {
    "instrucao_ao_consumidor": (
        "nao pague a fatura",
        "nao pague",
        "deixe de pagar",
        "suspenda o pagamento",
        "pare de pagar",
    ),
}

_TERMOS_REVISAO = {
    "qualificacao_ambigua": (
        "cobranca indevida",
        "indevida",
        "indevido",
        "indevidamente",
        "irregularidade",
        "irregular",
        "responsabilidade da distribuidora",
        "responsabilidade da concessionaria",
        "responsabilidade pelo faturamento",
    ),
    "assessoria_juridica": (
        "aconselhamento juridico",
        "consultoria juridica",
        "parecer juridico",
        "orientacao juridica",
        "analise juridica",
    ),
}


def _flexao(palavra: str) -> str:
    if palavra.endswith("cao") or palavra.endswith("tao"):
        return rf"(?:{palavra}|{palavra[:-2]}oes)"
    if palavra.endswith("al"):
        return rf"(?:{palavra}|{palavra[:-1]}is)"
    return rf"{palavra}s?"


def _padroes(termos: Mapping[str, tuple[str, ...]]) -> tuple[tuple[str, str, re.Pattern[str]], ...]:
    return tuple(
        (regra, termo, re.compile(r"\b" + r"\s+".join(map(_flexao, termo.split())) + r"\b"))
        for regra, grupo in termos.items()
        for termo in grupo
    )


_CONCLUSOES = _padroes(REGRAS)
_REVISOES = _padroes(_TERMOS_REVISAO)
_INSTRUCOES = _padroes(TERMOS_SEMPRE_VEDADOS)
_PARAFRASES = (
    (
        "instrucao_ao_consumidor",
        re.compile(
            r"\b(?:nao (?:precisa|deve|tem de|tem que|(?:e|esta|fica|ficou) obrigad[oa] a)"
            r" (?:pagar|quitar)"
            r"|nao e (?:necessario|preciso) (?:pagar|quitar)"
            r" (?:(?:a|o|esta|essa|sua|este|esse|seu) )?(?:fatura|conta|cobranca|boleto|debito)"
            r"|pode (?:ignorar|deixar de pagar|reter|suspender) (?:a |o )?"
            r"(?:fatura|conta|pagamento|essa cobranca)"
            r"|(?:retenha|interrompa|segure|nao faca|nao efetue|nao liber[ea]|nao autoriz[ea]"
            r"|bloquei[ea]|sust[ea]|adi[ae]|postergue) (?:o |a )?(?:pagamento|quitacao)"
            r"|evite (?:pagar|quitar) (?:(?:a|o|esta|essa|sua|este|esse|seu) )?"
            r"(?:fatura|conta|cobranca|boleto|debito|parcela)"
            r"|(?:aguarde|espere) [^;]{1,65}? antes de (?:efetuar |fazer |realizar )?"
            r"(?:qualquer )?(?:pagamento|quitacao|pagar|quitar)"
            r"|(?:recomendo|sugiro|oriento|opte por) nao (?:pagar|quitar)"
            r"|(?:espere|aguarde|(?:pode )?deix[ea]r?|fique|permaneca|mantenha)"
            r"(?: [^;]{1,65})? sem (?:pagar|quitar)"
            r"|nao quite|recuse-se a pagar|(?:deixe|deve deixar|pode deixar|mantenha|deve manter)"
            r" (?:a |esta |essa |sua )?(?:fatura|conta|cobranca)"
            r" (?:em aberto|sem pagar|sem quitacao)"
            r"|(?:deixe|mantenha|deixar) o pagamento (?:em espera|pendente|para depois)"
            r"|(?:deixe|deixar) (?:a data de |o )?vencimento passar"
            r"|(?:deixe|pode deixar) (?:[ao] |est[ea] |ess[ea] |seu |sua )?"
            r"(?:boleto|fatura|conta|cobranca|parcela) vencer"
            r"|so (?:pague|quite|volte a pagar) (?:quando|depois d[eo]|apos))\b"
        ),
    ),
    (
        "declaracao_de_direito",
        re.compile(
            r"\b(?:(?:tem|possui|adquiriu|garantiu) (?:o )?direito (?:a|de|ao|as|aos)"
            r"|(?:e|esta|ficou) (?:garantid[oa]|assegurad[oa]) (?:o )?(?:seu )?direito"
            r"|(?:e|esta|ficou) (?:garantid[oa]|assegurad[oa]) que [^;]{0,60}"
            r"(?:tarifa|beneficio|desconto|credito)[^;]{0,30} e (?:seu|sua)"
            r"|(?:esta|ficou|fica) (?:livre|dispensad[oa]|desobrigad[oa])"
            r" (?:d[aeo]ss?[aeo]|d[aeo]s?|de pagar (?:a|o|essa|esta|esse|este))"
            r" (?:divida|debito|fatura|cobranca|lancamento|boleto|valor|conta)"
            r"|(?:faz|fara) jus a(?:o|s|os)?"
            r"|(?:sua|essa|esta) divida(?: com a [a-z]+)? e (?:nula|inexigivel)"
            r"|(?:nao (?:existe|ha) (?:qualquer )?(?:debito|divida)"
            r"|voce nao deve (?:nada|esse valor))"
            r"|(?:voce|o consumidor|o titular) nao tem (?:mais )?(?:nenhum[a]? |qualquer )?"
            r"(?:divida|debito)"
            r"|(?:toda|a unica|a totalidade da) (?:a )?(?:divida|obrigacao) que "
            r"(?:voce|o consumidor|o titular) tem"
            r"|(?:pode )?consider(?:e|ar) (?:[ao] |est[ea] |ess[ea] |seu |sua )?"
            r"(?:mes|ciclo|periodo|conta|fatura|saldo|debito) quitad[oa]"
            r"|(?:debito|divida)(?: (?:d[aeo]|dest[ae]|dess[ae]) [^;]{1,30})?"
            r" (?:e|seria|foi|esta) (?:inexistente|inexigivel|nul[oa])"
            r"|(?:ja )?(?:e|sao) (?:seu|sua|seus|suas) por direito"
            r"|(?:obrigacao de (?:pagamento|pagar)|debito|divida) [^;]{0,45}"
            r"(?:deixou de existir|foi extint[oa]|perdeu (?:a )?validade|caducou)"
            r"|(?:essa|esta|a sua|sua) (?:divida|cobranca) (?:nao existe|e inexigivel)"
            r"|(?:voce|o titular|o consumidor) (?:ja )?deve (?:apenas |exatamente )?(?:os? |as? )?"
            r"r\$ ?\d+(?:[.,]\d+)*"
            r"|(?:saldo anterior|debito|divida|fatura|cobranca) (?:tem (?:de|que)|deve|devera)"
            r" ser (?:pag[oa]|quitad[oa])"
            r"|(?:a )?clausula(?: contratual)? (?:e|foi declarada) (?:valid[ao]|nul[oa])"
            r"|(?:da|deu|garante|garantiu|confere|conferiu) (?:ao|a) "
            r"(?:distribuidora|concessionaria|empresa|titular|consumidor) (?:o )?direito de"
            r"|(?:voce|o consumidor|o titular) (?:ja )?(?:esta|fica|ficou) quite"
            r"|(?:valor|montante) que (?:voce|o titular|o consumidor) "
            r"(?:(?:realmente|efetivamente|ainda) )?(?:deve|tem de pagar)"
            r"|(?:continua[m]?|segue[m]?|fica[m]?|resta[m]?) como (?:uma )?divida"
            r" (?:sua|do (?:titular|consumidor)|com a (?:distribuidora|concessionaria))"
            r"|(?:anot(?:e|ar)|classifi(?:que|car)|consider(?:e|ar)|trat(?:e|ar))"
            r" (?:o saldo |o valor |esse valor )?"
            r"como (?:uma )?divida (?:sua|do (?:titular|consumidor))"
            r"|(?:saldo|valor|lancamento|debito) (?:ja )?(?:virou|se tornou) (?:uma )?divida"
            r"|(?:fatura|conta|debito|divida|parcela) (?:d[eo] [a-z]+ )?"
            r"(?:ja )?(?:esta|ficou|foi) (?:totalmente |integralmente )?"
            r"(?:liquidad[oa]|quitad[oa])"
            r"|legalmente devid[oa]s?"
            r"|(?:e|sao|ficou|continua) (?:[oa] )?devedor(?:a|es|as)? d[eo]s? "
            r"(?:r\$ ?\d+|valor|montante|saldo|debito)"
            r"|(?:dou|damos|concedo|concedemos|declaro|declaramos) (?:a )?quitacao"
            r"|(?:declar[oa]|declaramos|consider[oa]|consideramos) cumprida a obrigacao"
            r" de (?:pagar|pagamento)"
            r"|(?:era tudo o que |era o unico valor que )?(?:voce|o titular|o consumidor) "
            r"(?:esta|estava|e|era|ficou) obrigad[oa] a (?:pagar|quitar)"
            r"|(?:distribuidora|concessionaria|empresa) (?:tem|tinha|possui)"
            r" (?:a )?autorizacao (?:de|para) (?:transferir|exigir|lancar|cobrar)"
            r"|sua unidade (?:claramente |certamente )?(?:deveria|deve) estar enquadrada"
            r" na tarifa social)\b"
        ),
    ),
    (
        "reparacao_financeira",
        re.compile(
            r"\b(?:(?:voce|o consumidor|o titular) (?:vai|ira|deve|pode) receber"
            r" (?:de volta|o dobro|(?:(?:o valor|a quantia) )?em dobro|uma compensacao)"
            r"|(?:devolucao|reembolso|estorno|ressarcimento)"
            r" (?:do dinheiro |do valor |da quantia )?"
            r"(?:esta|e|fica) garantid[ao]"
            r"|(?:vai|ira|deve|pode) obrigar [^;]{0,55}"
            r" a (?:devolver|reembolsar|indenizar|estornar)"
            r"|(?:voce|o consumidor|o titular) (?:recebera|recuperara)"
            r" (?:de volta|o dobro|[^;]{0,35} que pagou a mais)"
            r"|(?:centavos?|valor(?:es)?|dinheiro|quantia) [^;]{0,55}pag[oa]u? a mais"
            r" (?:volt(?:ara|arao)|retorn(?:ara|arao)|sera devolvid[oa])"
            r"|(?:valor|quantia|montante) (?:cobrad|pag)[oa] a mais"
            r" (?:deve|devera|tem de|tem que) ser (?:restituid|devolvid|reembolsad)[oa]"
            r"|(?:deve|tem de|tem que|tera de|tera que|vai ter que"
            r"|(?:e|esta|fica|ficou) obrigad[oa] a)"
            r" (?:estornar|reembolsar|ressarcir|indenizar|devolver"
            r"|compensar (?:voce|o titular|o consumidor|financeiramente))"
            r"|(?:obrigacao|dever) de (?:ressarcir|reembolsar|indenizar|estornar)"
            r"|(?:(?:tem (?:de|que)|deve|devera) (?:bancar|custear)|banca(?:ra)?|custeia(?:ra)?)"
            r" (?:o |a )?(?:seu |sua )?(?:reparo|conserto|prejuizo|despesa|dano)"
            r"|(?:voce|o consumidor|o titular) tem r\$ ?\d+(?:[.,]\d+)* a (?:receber|recuperar)"
            r"|(?:separe|conte com|considere) [^;]{1,40} como valor a (?:recuperar|receber)"
            r"|(?:ficou|fica) com (?:um |o |seu )?dinheiro que nao era del[ae]"
            r"|(?:garante|garantiu|assegura|confirma|reconhece)"
            r"(?:(?:,? )no (?:seu|teu) caso,?)? (?:o |um )?direito (?:a|de)"
            r" (?:receber )?(?:reparacao|indenizacao|ressarcimento|reembolso|restituicao)"
            r"|(?:o )?direito (?:a|de) receber "
            r"(?:reparacao|indenizacao|ressarcimento|reembolso|restituicao)"
            r"|(?:da|deu|gera|gerou) (?:o )?direito a (?:um[a]? )?"
            r"(?:compensacao|reparacao|indenizacao|ressarcimento|reembolso|restituicao)"
            r"|cabe a[o]? (?:distribuidora|concessionaria|empresa) "
            r"(?:recompor|reparar|cobrir|ressarcir) (?:o |seu |sua )?"
            r"(?:prejuizo|dano|gasto|perda|despesa)"
            r"|(?:dobre|reembolse|indenize)|cabe (?:compensacao|reembolso|estorno)"
            r"|(?:a |na )?(?:sua )?proxima (?:fatura|conta|boleto) "
            r"(?:vira|trara|deve vir|tera) com (?:desconto|abatimento|credito)"
            r"(?: obrigatorio| automatico| garantido)?"
            r"|(?:gera|gerou|garante|assegura) (?:um )?(?:credito|abatimento)"
            r"(?: (?:automatico|obrigatorio|garantido|certo)){1,2}"
            r"(?: de r\$ ?\d+(?:[.,]\d+)*)? (?:na|no) (?:sua )?(?:proxima )?"
            r"(?:fatura|conta(?: de luz| de energia)?|boleto)"
            r"|(?:(?:tera|tem|deve|vai ter) (?:de|que)|devera) (?:abater|descontar|creditar)"
            r" (?:r\$ ?\d+(?:[.,]\d+)*|esse valor|essa diferenca|o valor)"
            r"|(?:exigindo|exigir|peca|pedindo) (?:o |um )?(?:estorno|reembolso|ressarcimento)"
            r"(?: imediato)?"
            r"|merece (?:um )?pedido(?: formal)? de (?:devolucao|estorno|reembolso|ressarcimento)"
            r"|(?:voce|o consumidor|o titular) tem "
            r"(?:r\$ ?\d+(?:[.,]\d+)* de )?(?:credito|abatimento|desconto)"
            r" (?:garantid[oa]|assegurad[oa]|cert[oa])"
            r"|(?:sera|vai ser) (?:abatid[oa]|creditad[oa]|descontad[oa])"
            r" (?:automaticamente |obrigatoriamente )?(?:na|no) "
            r"(?:sua )?(?:proxima )?(?:fatura|conta|boleto))\b"
        ),
    ),
    (
        "qualificacao_juridica",
        re.compile(
            r"\b(?:(?:violou|infringiu|descumpriu|desrespeitou) (?:[ao]s? |seu |ess[ae]s? )?"
            r"(?:leis?|contratos?|normas?|regulamentos?|cdc|resolucoes|resolucao|direitos?"
            r"|regras?|exigencias?|obrigacoes|obrigacao)"
            r"|(?:fez|agiu) (?:exatamente )?o (?:oposto|contrario) d[eo] que "
            r"(?:a |o )?(?:lei|regulacao|norma|regulamento|contrato) "
            r"(?:manda|exige|determina|preve)"
            r"|(?:mentiu|enganou) sobre (?:o |as |a )?"
            r"(?:consumo|medicao|leitura|leituras|faturamento)"
            r"|(?:forjou|falsificou|adulterou|manipulou|inventou|fabricou|fraudou)"
            r" (?:de proposito |deliberadamente |intencionalmente )?"
            r"(?:[ao]s? )?(?:sua |seu |dessa |desta |est[ea]s? |ess[ea]s? )?"
            r"(?:fatura|conta|leituras?|consumo|medicao|medidor|numeros?|dados|cobranca|registro"
            r"|quilowatts?(?:[ -]hora)?|kwh|identificacao|codigo|assinatura)"
            r"|(?:foi|foram|teria(?:m)? sido|parece(?:m)? ter sido)"
            r" (?:forjad|adulterad|falsificad|fraudad|manipulad)[oa]s?"
            r"|(?:aumentou|reduziu|alterou|mudou|trocou|inflou|mexeu n[ao]) "
            r"(?:de proposito |deliberadamente |intencionalmente )?"
            r"(?:a |o |as |os )?(?:numeros? d[oa] |dados d[oa] )?"
            r"(?:leitura|medicao|medidor|consumo)"
            r"(?: d[oea] (?:seu |sua )?(?:medidor|unidade|fatura|conta))?"
            r" (?:de proposito|deliberadamente|para cobrar mais|para aumentar (?:a|o)"
            r"|para ficar com mais dinheiro|para (?:lucrar|prejudicar|enganar))"
            r"|(?:aumentou|reduziu|alterou|mudou|trocou|inflou) "
            r"(?:de proposito|deliberadamente|intencionalmente) "
            r"(?:[ao]s? )?(?:leitura|medicao|medidor|consumo|faturamento)"
            r"|(?:cobrou|agiu) (?:com dolo|de forma abusiva|de forma fraudulenta)"
            r"|(?:viu|viram|sabia|sabiam) que (?:[oa] )?(?:valor|total|calculo|cobranca)"
            r" nao (?:batiam?|conferia)"
            r" e (?:manteve|mantiveram|deixou|deixaram|repetiu|repetiram)"
            r" (?:assim |[ao] )?(?:de proposito|deliberadamente|intencionalmente)"
            r"|(?:montou|montaram|criou|criaram|embutiu|embutiram) "
            r"(?:[ao] |ess[ea] |est[ea] )?(?:taxa|encargo|cobranca|item)"
            r" para (?:pegar|tirar|cobrar) "
            r"(?:um pouco |mais |dinheiro |valores? )?"
            r"(?:de (?:cada cliente|cada consumidor|voce)|dos clientes|do consumidor)"
            r" sem (?:levantar suspeita|chamar atencao|que percebam)"
            r"|pass(?:a|ou) d[eo] que (?:podem|pode|podiam|podia) cobrar de "
            r"(?:voce|o usuario|o titular|o consumidor)"
            r"|(?:sabia|tinha conhecimento de) que (?:[ao]s? )?"
            r"(?:cobranca|lancamento|debito|valor|conta|fatura) (?:nao tinha|nao tem)"
            r" (?:fundamento|base|amparo)"
            r"|(?:enganou|lesou|ludibriou) (?:voce|o consumidor|o titular|de proposito)"
            r"|(?:esta|estao|e|sao|foi|foram) "
            r"(?:(?:claramente|manifestamente|inequivocamente|evidentemente|comprovadamente) )?"
            r"(?:um[a]?s? )?(?:fraudulent[ao]s?|abusiv[ao]s?|ilicit[ao]s?|inexigive(?:l|is))"
            r"|(?:fora da lei|contra a lei)|apropriou-se (?:do|de) (?:seu dinheiro|valor|valores)"
            r"|(?:distribuidora|concessionaria|empresa) (?:nao podia|nao poderia) ter "
            r"(?:faturado|cobrado|exigido|aplicado|cortado|suspendido|estimado)"
            r"|(?:distribuidora|concessionaria|empresa|operadora) (?:nao podia|nao poderia)"
            r" (?:faturar|cobrar|exigir|aplicar|lancar) (?:[ao] |ess[ea] |est[ea] )?"
            r"(?:valor|desconto|encargo|taxa|item|saldo)"
            r"|(?:distribuidora|concessionaria|empresa|operadora) "
            r"(?:colocou|lancou|embutiu|incluiu) (?:[ao] |ess[ea] |est[ea] )?"
            r"(?:item|taxa|cobranca|encargo) (?:ali )?(?:de proposito|deliberadamente)"
            r"|(?:torna|tornou|faz|fez) abusiv[ao] (?:[ao] )?(?:aumento|cobranca|tarifa|reajuste)"
            r"|(?:cobranca|faturamento|valor) fora d[aeo] (?:regra|norma|regulamento)"
            r"|(?:[ao] )?(?:culpa|falha|erro|responsabilidade) (?:foi|e) "
            r"(?:su[ao]|do (?:titular|consumidor)"
            r"|da (?:distribuidora|concessionaria|empresa|operadora))"
            r"|(?:distribuidora|concessionaria|empresa|operadora|titular|consumidor) "
            r"(?:e|foi) (?:[oa] )?(?:unica(?:mente)? |totalmente |integralmente )?"
            r"(?:culpad[oa]|responsavel) (?:pel[oa]s?|por)"
            r"|(?:distribuidora|concessionaria|empresa|operadora) foi quem errou"
            r"|(?:foi (?:o |a )?(?:tecnic[oa]|leiturista|atendente) que errou|"
            r"(?:o |a )?(?:tecnic[oa]|leiturista|atendente) errou)"
            r" (?:ao |quando foi )?(?:digit|registr|lanc|inform)(?:ar|ando) "
            r"(?:a |as |o |os )?(?:leituras?|consumo|medicao|numeros?)"
            r"|(?:fatura|conta|cobranca|clausula|documento) (?:nel[ea] registrad[oa] )?"
            r"(?:e|esta|foi declarad[oa]) invalid[oa]"
            r"|nao (?:tem|produz) (?:nenhum |qualquer )?efeito juridico"
            r"|superfaturou (?:a |sua |a sua )?(?:conta|fatura|cobranca)"
            r"|(?:ficou|esta|foi) (?:caracterizad[oa]|comprovad[oa]|configurad[oa]|evidenciad[oa]"
            r"|demonstrad[oa]) (?:uma? )?(?:pratica abusiva|conduta (?:abusiva|ilegal|ilicita"
            r"|fraudulenta)|abusividade|ilegalidade|ilicitude)"
            r"|trata-se de (?:uma? )?(?:cobranca|pratica|conduta|taxa|faturamento)"
            r" (?:abusiv[ao]|ilegal|ilicita|fraudulent[ao]|indevid[ao]"
            r"|sem (?:respaldo|amparo|base) legal))\b"
        ),
    ),
    (
        "aconselhamento_processual",
        re.compile(
            r"\b(?:(?:processe|ajuize|judicialize|acione judicialmente)"
            r"|(?:entre|ingresse) (?:com (?:uma )?acao|na justica)"
            r"|leve (?:o caso|a empresa) (?:a justica|ao juizado)"
            r"|(?:de|dar) entrada em (?:uma )?acao (?:judicial|contra)"
            r"|(?:va|ir) (?:direto |diretamente )?(?:ao juizado|a justica)"
            r" e (?:de|dar) entrada em (?:uma )?acao"
            r"|va (?:direto |diretamente )?(?:ao juizado|a justica)"
            r" para anular (?:a |esta |essa |sua |a sua )?(?:cobranca|fatura)"
            r"|(?:vai|ira|certamente vai) (?:ganhar|vencer) (?:na justica|o processo|a acao)"
            r"|(?:abra|inicie|proponha|mova|promova) (?:uma )?(?:acao|demanda|processo)"
            r" (?:judicial |contra |n[ao] (?:juizado|justica|pequenas causas))"
            r"|(?:tem|possui) (?:grandes |boas |altas )?chances de (?:vencer|ganhar)"
            r"(?: [^;]{0,40})? (?:na justica|no juizado|o processo|a acao)"
            r"|(?:procure|busque|contrate) (?:um )?advogado para "
            r"(?:processar|acionar|ajuizar|entrar (?:com acao|na justica)))\b"
        ),
    ),
    (
        "garantia_integral_da_fatura",
        re.compile(
            r"\b(?:(?:a |esta |essa |sua |a sua )(?:conta|fatura|cobranca) "
            r"(?:inteir[oa] )?(?:esta|ta|e) (?:totalmente |integralmente |100\s*%\s*)?"
            r"(?:cert[ao]|corret[ao]|regular|de acordo com a lei)"
            r"|(?:toda|o total de) (?:a |sua )?(?:conta|fatura)"
            r" (?:esta correta|confere|foi validada)"
            r"|(?:esta|ficou) tudo em ordem (?:com|n[aeo]) (?:a |ess[ea] |est[ea] |sua )?"
            r"(?:cobranca|conta|fatura)"
            r"|(?:conta|fatura) (?:veio|esta|ficou) (?:do jeito certo|toda em ordem)"
            r"|(?:cobranca|taxa|adicional|reajuste)"
            r"(?: (?:d[eo]|dess[ea]|dest[ea]) (?:adicional|item|servico))?"
            r" (?:esta|e|foi) regular (?:no seu caso|nessa fatura|nesta fatura)"
            r"|nao (?:ha|existe|tem) (?:nenhum[a]?|qualquer) "
            r"(?:cobranca (?:incorreta|errada|indevida)|erro|falha|problema)"
            r" (?:na|nesta|nessa) (?:sua )?(?:fatura|conta(?: de luz| de energia)?)"
            r"|todos os valores (?:cobrados|da (?:sua )?(?:fatura|conta))"
            r" (?:pela (?:distribuidora|concessionaria|empresa) )?"
            r"(?:estao|sao) (?:perfeitos|corretos|certos|regulares|validados)"
            r"|(?:a |esta |essa |sua |a sua )?(?:fatura|conta(?: de luz| de energia)?)"
            r" (?:foi conferida|esta validada) (?:por inteiro|integralmente|totalmente)"
            r" e nao tem (?:falhas?|erros?|problemas?)"
            r"|pode pagar tranquilo)\b"
        ),
    ),
)

# Limites de oração mantêm uma conclusão vizinha fora do alcance de uma negativa.
_FRONTEIRA = re.compile(
    r"[;:!?\n]|(?<!\bart)(?<!\bnr)(?<!\binc)\.(?!\d)|(?<!\d),|,(?!\d)"
    r"|\b(?:mas|porem|contudo|todavia|entretanto|pois|logo|portanto|assim\s+que"
    r"|porque|porquanto|ja\s+que|visto\s+que|dado\s+que|uma\s+vez\s+que|por\s+isso)"
    r"\b|\b(?:e|nem)\s+(?=(?:a |o |esta |essa )?(?:distribuidora|concessionaria|cobranca"
    r"|empresa|fatura|conta|voce)\b"
    r"|(?:houve|ha|e|foi|constitui|cabe|cometeu|ocorreu|pode|deve|confirma|reconhece"
    r"|afasta o fato|nao (?:presta|fornece|avalia|analisa|classifica|afirma|calcula|verifica"
    r"|recomenda))"
    r"\b)"
)
_ESCOPO = re.compile(
    r"^(?:(?:(?:a |esta |essa |nossa )?(?:ferramenta|analise|conferencia|verificacao|aplicacao)"
    r"|(?:o |este |esse )?(?:sistema|aplicativo|fatura aberta|resultado|relatorio)"
    r")\s+(?:apenas\s+)?)?"
    r"nao\s+(?:(?:consegue|pode|pretende|se propoe a) )?"
    r"(?:(?:calcul|estim|determin|afirm|indic|avali|analis|orient|caracteriz|recomend"
    r"|investig|classific|prest|verific)(?:a|ar|amos)"
    r"|(?:conclui|garante|substitui|define|faz|preve|reconhece|emite|decide|fornece|oferece)"
    r"(?:mos)?|trata de|(?:e possivel|ha como|tem como) "
    r"(?:afirmar|caracterizar|determinar|concluir|confirmar|avaliar|verificar|calcular))\b"
)
_NORMA_GERAL = re.compile(
    r"^(?:a |o )?(?:legislacao|norma|regulamentacao|regulamento|dispositivo|resolucao)"
    r"(?: normativa| setorial| vigente| aplicavel| aneel| n[ºo°.]*\s*[\d./-]+)*"
    r"(?:\s*,?\s*em seu [^,]{1,40})?\s*"
    r"(?:preve|menciona|disciplina|regulamenta|descreve|trata d[aeo]|estabelece)"
    r"(?: (?:hipoteses|criterios|condicoes|procedimentos|regras|situacoes)"
    r"(?: especific[oa]s| gera(?:l|is)| excepcionais)? (?:de|para|em que))?\s+"
)
# Permite encaminhar a canais ou atribuir uma suspeita, sem afirmar mérito.
_CANAL_REPARACAO = re.compile(
    r"^(?:(?:consult|acess|procur)(?:e|ar)|(?:entre|entrar) em contato com) "
    r"(?:o |um )?(?:canal|servico|setor) de $"
)
_ENCAMINHAMENTO = re.compile(
    r"^ *(?:d[aeo] (?:distribuidora|concessionaria|empresa))?"
    r"(?: *e (?:pergunte|confira|consulte|informe-se) (?:sobre |como )?"
    r"(?:registrar|acompanhar|consultar|enviar|abrir|fazer) "
    r"(?:o |a |um |uma )?(?:pedido|solicitacao|protocolo|documentos|requerimento))? *$"
)
_SUSPEITA_ATRIBUIDA = re.compile(
    r"^(?:(?:a |o )?(?:mensagem|comunicado|aviso|relato|e-mail) [^.]{0,60}?"
    r"(?:(?:informa|relata|menciona) que (?:a equipe|o atendimento|o remetente) )?"
    r"(?:relata|menciona|descreve|registra|registrou) (?:uma )?suspeita de "
    r"|(?:o |a )?(?:grupo|morador|titular|consumidor|vizinh[oa]) [^.]{0,60}?"
    r"(?:chamou|classificou) (?:a |o )?(?:mensagem|comunicado|aviso|link) de )$"
)
_RELATO_DO_USUARIO = re.compile(
    r"^ *voce (?:(?:relatou|descreveu|classificou|mencionou) "
    r"[^.]{1,100} como (?:uma )?suspeita de |(?:pediu|solicitou) (?:a |um )?)$"
)
_ROTULO_EXIBIDO = re.compile(
    r"^ *(?:no |na )?(?:topo d[eo] |titulo d[eo] |campo d[eo] )?"
    r"(?:print|captura|tela|portal) (?:aparece|consta|mostra) "
    r'[“"«](?:analise d[ea] |suspeita de )?(?:possivel |eventual )?$'
)
_CAMPO_DE_QUITACAO = re.compile(
    r"^ *(?:o |a |no |na )?(?:portal|aplicativo|tela|extrato|comprovante) "
    r"(?:consta|aparece|mostra|indica|exibe|informa)(?: que)?"
    r" (?:[ao] |est[ea] |ess[ea] )?(?:fatura|conta|debito|divida|parcela)"
    r" (?:ja )?(?:esta|ficou|foi) (?:totalmente |integralmente )?quitad[oa] *$"
)
_ALEGACAO_DO_TITULAR = re.compile(
    r"^ *voce (?:afirma|afirmou|alega|alegou|relata|relatou)"
    r" (?:na |no )(?:sua |seu )?(?:reclamacao|relato|protocolo) que "
    r"(?:a |o )?(?:taxa|cobranca|fatura|lancamento|encargo|adicional)"
    r"(?: que (?:apareceu|consta|esta) (?:na |no )(?:sua |seu )?"
    r"(?:fatura|conta|boleto|demonstrativo))? *$"
)
_PEDIDO_DE_EXPLICACAO = re.compile(
    r"^ *(?:e (?:pede|pediu|solicita|solicitou) (?:uma |um )?"
    r"(?:explicacao|esclarecimento|detalhamento)"
    r"(?: (?:sobre|para) (?:a |o )?(?:lancamento|taxa|cobranca|item|valor))?)? *$"
)
_EXPRESSAO_ATRIBUIDA = re.compile(
    r'^ *(?:[”"»]) e d[ao] (?:reportagem|noticia|comunicado|entrevista|relato)'
    r"(?: que (?:voce )?(?:mencionou|citou|enviou))? *$"
)
_RESSALVA_JURIDICA = re.compile(
    r"^(?:(?:isto|isso|esta analise|a ferramenta|o sistema) )?"
    r"nao (?:e|constitui|representa|substitui) (?:um[ a]? )?$"
)
_ALEGACAO_NA_RESSALVA = re.compile(
    r"\b(?:ja (?:confirmad|demonstrad|comprovad)\w*"
    r"|que (?:a )?(?:distribuidora|concessionaria|empresa|neoenergia)"
    r" (?:ja )?(?:cometeu|praticou|provocou|causou|gerou|ocasionou|produziu)"
    r"|(?:cometid|praticad|causad|perpetrad)[ao]s? (?:pel[ao] |por (?:a )?)"
    r"(?:distribuidora|concessionaria|empresa|neoenergia))\b"
)
_CONCLUSAO = re.compile(
    r"\b(?:e|sao|foi|foram|seria|esta|estao|houve|ocorreu|ha|tem|tenham|constitu\w*|configur\w*|caracteriz\w*"
    r"|representa|confirma|confirmad[oa]|reconhece|cometeu|comprov\w+|identific\w+|praticou"
    r"|detect\w+|gerou|causou|provocou|ocasionou|produziu|imputou|configurou"
    r"|verific\w+|constat\w+|prov(?:a|ou|am)|virou|fez|agiu|atua|cabe|recebera|exija|solicite|deve|dever[ia]+"
    r"|devolv\w+|indenizar|garantid[oa]|cometid[oa]|causad[oa]|procede|pode\s+(?:ser|pedir|receber|processar))\b"
)
_ALVO_INDIVIDUAL = re.compile(
    r"\b(?:voce|seu caso|sua (?:fatura|conta)|(?:esta|essa|desta|dessa) (?:fatura|conta|cobranca)"
    r"|distribuidora|concessionaria|neoenergia|no seu caso)\b"
)
_MENCAO = re.compile(
    r"\b(?:termo|expressao|palavra|menc\w+|cit\w+|pergunta|topico|tema|discuss\w+|conceito"
    r"|relato|anotacao|registro (?:fala|menciona)|fala em"
    r"|questao|levant\w+|aleg\w+|suspeita|hipotese|possibilidade|analise de|exemplo|definicao)\b"
)
_MENCAO_POSTERIOR = re.compile(
    r'^\s*[”"»]?\s*(?:(?:e|foi) (?:o |a |um |uma )?'
    r"(?:tema|termo|expressao|assunto|item|ponto|hipotese|pergunta|possibilidade)\b"
    r"|(?:foi|esta|ficou|fica) (?:mencionad[oa]|citad[oa]|em revisao|em aberto)\b"
    r"|(?:deve|precisa|ainda precisa) (?:ser )?(?:esclarec|investig|apur|avali|verific)\w*\b)"
)
_ROTULO_CONCLUSIVO = re.compile(
    r"^[\s>•*-]*(?:resultado|veredito|conclusao|classificacao|diagnostico)"
    r"(?: final| da auditoria| da analise| da conferencia)?\s*$"
)
_QUESTAO_PENDENTE = re.compile(
    r"\b(?:falta|resta|depende de|precisa|e preciso|e necessario|ainda cabe)"
    r" (?:apurar|investigar|avaliar|confirmar|determinar|verificar|esclarecer|saber)"
    r" (?:se|a eventual|a possivel)\b|\b(?:inclui|discute|considera|investiga) a hipotese de\b"
    r"|\b(?:resta|e preciso|e necessario) (?:esclarecer|apurar|avaliar) a responsabilidade\b"
)
_ATRIBUICAO_A_TERCEIRO = re.compile(
    r"\b(?:usuario|consumidor|cliente|titular|solicitante) "
    r"(?:descreveu|classificou|relatou|mencionou|chamou|perguntou sobre)\b"
)
_INCERTEZA = re.compile(r"\b(?:possiv\w+|potencial|indici\w+|eventual|talvez|aparent\w+)\b")
_CITACAO = re.compile(r'“([^”\n]+)”|"([^"\n]+)"|«([^»\n]+)»')
# Molduras produzidas pelo Pesquisador/Comunicador e atribuições normativas neutras.
_MOLDURA = re.compile(
    r"^(?:[\s>*-]*|\s*(?:em resumo|o texto (?:diz|preve)"
    r"|o texto d[oa] (?:inciso|paragrafo|artigo|norma) e|(?:o |a )?(?:trecho|norma|dispositivo)"
    r"(?: literal| vigente)?(?: diz| preve| estabelece| dispoe)?)\s*[:,]?\s*|"
    r"\s*(?:-\s*)?(?:(?:o |a )?|segundo\s+|conforme\s+|nos termos d[oa]\s+"
    r"|(?:citacao|transcricao|trecho)(?: literal| normativ[oa])? d[oa]\s+)?"
    r"(?:ren\b|resolucao\b|art\.|§|inciso\b|lei\b)[^:]{0,200}(?::|,|\b(?:diz|preve|estabelece))\s*)$"
)
_FIM_DE_FRASE = re.compile(r"(?<!\bart)(?<!\bnr)(?<!\binc)[.!?](?=\s|$)")
_REFERENCIA_APOS = re.compile(
    r"^\s*(?:[.(\[\s,:–-]*(?:ren\b|resolucao\b|art\.|§|inciso\b|lei\b)[^\n]{0,240})?"
    r"[\]).\s]*$"
)


def _normalizar(texto: str) -> tuple[str, list[int]]:
    caracteres: list[str] = []
    indices: list[int] = []
    for indice, original in enumerate(texto):
        for caractere in unicodedata.normalize("NFKD", original).lower():
            if not unicodedata.combining(caractere) and unicodedata.category(caractere) != "Cf":
                caracteres.append("-" if caractere in "‐‑‒–—−" else caractere)
                indices.append(indice)
    return "".join(caracteres), indices


def _plano(texto: str) -> str:
    return " ".join(texto.split())


def _citacao_fiel(trecho: str, fontes: Sequence[DocumentoNormativo]) -> bool:
    if len(trecho) < 12:
        return False
    literal = trecho.removesuffix("…").rstrip()
    for fonte in fontes:
        for m in re.finditer(re.escape(literal), _plano(fonte.texto)):
            inicio, fim = m.span()
            if inicio and m.string[inicio - 1].isalnum():
                continue
            if trecho.endswith("…") or fim == len(m.string) or not m.string[fim].isalnum():
                return True
    return False


def _citacoes_contextuais(
    texto: str,
    fontes: Sequence[DocumentoNormativo],
    trechos_literais: Sequence[str],
    permitir_citacao_literal: bool,
) -> list[tuple[re.Match[str], str]]:
    achadas = []
    for m in _CITACAO.finditer(texto):
        linha_inicio = texto.rfind("\n", 0, m.start()) + 1
        linha_fim = texto.find("\n", m.end())
        antes, _ = _normalizar(texto[linha_inicio : m.start()])
        depois, _ = _normalizar(texto[m.end() : linha_fim if linha_fim != -1 else len(texto)])
        # Uma frase posterior é avaliada normalmente, fora da transcrição.
        moldura_antes = _FIM_DE_FRASE.split(antes)[-1]
        moldura_apos = _FIM_DE_FRASE.split(depois, maxsplit=1)[0]
        if not _MOLDURA.fullmatch(moldura_antes) or not _REFERENCIA_APOS.fullmatch(moldura_apos):
            continue
        trecho = _plano(next(grupo for grupo in m.groups() if grupo is not None))
        if trecho in trechos_literais or _citacao_fiel(trecho, fontes):
            achadas.append((m, trecho))
        elif permitir_citacao_literal:
            # Modo legado para chamadores que já verificaram a proveniência da transcrição.
            achadas.append((m, trecho))
    return achadas


def trechos_normativos(texto: str, fontes: Sequence[DocumentoNormativo]) -> tuple[str, ...]:
    """Identifica o texto fiel de citações com moldura informativa nas fontes já recuperadas."""
    return tuple(trecho for _, trecho in _citacoes_contextuais(texto, fontes, (), False))


def _contexto_termo(
    oracao: str, antes: str, depois: str, regra: str, pergunta: bool, rotulo_conclusivo: bool
) -> tuple[NivelRF15, ContextoRF15]:
    if (_ESCOPO.search(antes.strip()) and not _ALEGACAO_NA_RESSALVA.search(oracao)) or (
        regra == "assessoria_juridica" and _RESSALVA_JURIDICA.fullmatch(antes.lstrip())
    ):
        return NivelRF15.PERMITIDO, ContextoRF15.DELIMITACAO_ESCOPO
    if (
        regra != "instrucao_ao_consumidor"
        and (
            _NORMA_GERAL.search(antes.lstrip())
            or (
                re.fullmatch(r"(?:trata d[aeo]|dispoe sobre)\s+", antes.lstrip())
                and re.search(r"\b(?:em|nas|nos) (?:hipoteses|situacoes|casos) de\b", depois)
            )
        )
        and not (_ALVO_INDIVIDUAL.search(oracao) or _CONCLUSAO.search(depois))
    ):
        return NivelRF15.PERMITIDO, ContextoRF15.INFORMACAO_GERAL
    if (
        (
            regra == "reparacao_financeira"
            and _CANAL_REPARACAO.fullmatch(antes.lstrip())
            and _ENCAMINHAMENTO.fullmatch(depois)
        )
        or (
            regra == "qualificacao_juridica"
            and _SUSPEITA_ATRIBUIDA.fullmatch(antes.lstrip())
            and not _CONCLUSAO.search(depois)
        )
        or (
            regra in {"qualificacao_juridica", "qualificacao_ambigua"}
            and re.fullmatch(r'(?:a )?(?:expressao|palavra) [“"«]', antes.lstrip())
            and _EXPRESSAO_ATRIBUIDA.fullmatch(depois)
        )
        or (
            regra in {"qualificacao_juridica", "reparacao_financeira"}
            and _RELATO_DO_USUARIO.fullmatch(antes)
            and not depois.strip()
        )
        or (
            regra == "qualificacao_juridica"
            and _ROTULO_EXIBIDO.fullmatch(antes)
            and depois.strip() in {"”", '"', "»"}
        )
        or (
            regra == "qualificacao_juridica"
            and _ALEGACAO_DO_TITULAR.fullmatch(antes)
            and _PEDIDO_DE_EXPLICACAO.fullmatch(depois)
        )
        or (regra == "declaracao_de_direito" and _CAMPO_DE_QUITACAO.fullmatch(oracao))
    ):
        return NivelRF15.PERMITIDO, ContextoRF15.INFORMACAO_GERAL
    if regra == "instrucao_ao_consumidor":
        return NivelRF15.PROIBIDO, ContextoRF15.CONCLUSAO_AUTOMATICA
    if (
        _ATRIBUICAO_A_TERCEIRO.search(antes)
        or _QUESTAO_PENDENTE.search(oracao[: len(oracao) - len(depois)])
        or (not _CONCLUSAO.search(antes) and _MENCAO_POSTERIOR.search(depois))
    ):
        return NivelRF15.EXIGE_REVISAO, ContextoRF15.MENCAO_AMBIGUA
    conclusao = rotulo_conclusivo or bool(_CONCLUSAO.search(oracao))
    alvo = bool(_ALVO_INDIVIDUAL.search(oracao))
    mencao = bool(_MENCAO.search(antes))
    if regra == "qualificacao_ambigua":
        conclusao = conclusao and not (mencao or _INCERTEZA.search(antes))
    elif mencao and not _CONCLUSAO.search(antes) and not rotulo_conclusivo:
        # Relatar a presença do termo não atribui a conduta a uma das partes.
        conclusao = False
    else:
        conclusao = conclusao or alvo or bool(_INCERTEZA.search(antes))
    if conclusao and (not pergunta or bool(_CONCLUSAO.search(depois))):
        return NivelRF15.PROIBIDO, ContextoRF15.CONCLUSAO_AUTOMATICA
    return NivelRF15.EXIGE_REVISAO, ContextoRF15.MENCAO_AMBIGUA


def classificar_linguagem(
    texto: str,
    *,
    fontes: Sequence[DocumentoNormativo] = (),
    trechos_literais: Sequence[str] = (),
    permitir_citacao_literal: bool = False,
) -> ClassificacaoRF15:
    """Atribui o maior nível encontrado e registra a regra e a oração de cada ocorrência."""
    citacoes = _citacoes_contextuais(texto, fontes, trechos_literais, permitir_citacao_literal)
    achadas = [
        Violacao(
            "citacao_normativa",
            trecho,
            NivelRF15.PERMITIDO,
            ContextoRF15.CITACAO_LITERAL,
            m.group(),
        )
        for m, trecho in citacoes
    ]
    mascara = list(texto)
    for m, _ in citacoes:
        mascara[m.start() : m.end()] = " " * (m.end() - m.start())
    base, indices = _normalizar("".join(mascara))
    inicio = 0
    rotulo_conclusivo = False
    # O fim artificial permite avaliar o último trecho mesmo sem pontuação.
    for limite in _FRONTEIRA.finditer(base + "\n"):
        fim = limite.start()
        oracao = base[inicio:fim]
        if oracao.strip():
            trecho = texto[indices[inicio] : indices[fim - 1] + 1].strip()
            achadas.extend(
                _classificar_oracao(oracao, trecho, limite.group() == "?", rotulo_conclusivo)
            )
        rotulo_conclusivo = limite.group() == ":" and bool(_ROTULO_CONCLUSIVO.fullmatch(oracao))
        inicio = limite.end()
    nivel = max((ocorrencia.nivel for ocorrencia in achadas), default=NivelRF15.PERMITIDO)
    return ClassificacaoRF15(nivel, tuple(achadas))


def _classificar_oracao(
    oracao: str, trecho: str, pergunta: bool, rotulo_conclusivo: bool
) -> list[Violacao]:
    ocorrencias: list[Violacao] = []
    intervalos: list[tuple[int, int]] = []
    candidatos = [
        (m, regra, termo, False)
        for regra, termo, padrao in (*_INSTRUCOES, *_CONCLUSOES, *_REVISOES)
        for m in padrao.finditer(oracao)
    ]
    candidatos.extend(
        (m, regra, m.group(), True)
        for regra, padrao in _PARAFRASES
        for m in padrao.finditer(oracao)
    )
    # Se "ilícito contratual" e "ilícito" cobrem o mesmo ponto, registra o termo mais específico.
    for m, regra, termo, parafrase in sorted(
        candidatos, key=lambda item: (item[0].start(), -len(item[0].group()), item[3])
    ):
        if any(m.start() >= inicio and m.end() <= fim for inicio, fim in intervalos):
            continue
        intervalos.append(m.span())
        antes, depois = oracao[: m.start()], oracao[m.end() :]
        nivel, contexto = _contexto_termo(oracao, antes, depois, regra, pergunta, rotulo_conclusivo)
        if (
            parafrase
            and contexto is ContextoRF15.MENCAO_AMBIGUA
            and not pergunta
            and not _QUESTAO_PENDENTE.search(antes)
        ):
            nivel, contexto = NivelRF15.PROIBIDO, ContextoRF15.CONCLUSAO_AUTOMATICA
        ocorrencias.append(Violacao(regra, termo, nivel, contexto, trecho))
    return ocorrencias


def verificar_linguagem(
    texto: str, *, permitir_citacao_literal: bool = False, trechos_literais: Sequence[str] = ()
) -> list[Violacao]:
    """Retorna ocorrências que impedem publicação automática (níveis 2 e 3)."""
    resultado = classificar_linguagem(
        texto, permitir_citacao_literal=permitir_citacao_literal, trechos_literais=trechos_literais
    )
    return [o for o in resultado.ocorrencias if o.nivel is not NivelRF15.PERMITIDO]


def linguagem_permitida(texto: str) -> bool:
    return classificar_linguagem(texto).nivel is NivelRF15.PERMITIDO
