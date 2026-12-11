"""Interpreta texto de OCR com o parser da fatura e conserva só dados estruturados."""

import re
import unicodedata
from collections.abc import Mapping
from datetime import date
from decimal import Decimal
from typing import Any

from fa_contratos import ItemFatura, distribuidora_brasilia
from fa_extracao.anonimizacao import MARCA, anonimizar
from fa_extracao.erros import ErroExtracao
from fa_extracao.higienizacao import contem_instrucao_controle
from fa_extracao.historico import extrair_historico_texto
from fa_extracao.layouts import LAYOUT_NEOENERGIA_B1
from fa_extracao.parser import _bandeira, _decimal, _itens, parse_texto

_INTEIRO = r"(?:\d{1,3}(?:\.\d{3})+|\d+)"
_NUMERO = rf"{_INTEIRO}(?:,\d+)?"
_BANDEIRA = r"verde|amarela|vermelha(?:\s+(?:(?:patamar|p)\s*)?[12])?|escassez hidrica"
_MOEDA = rf"{_INTEIRO},\d{{2}}"
_MES = r"(?:0?[1-9]|1[0-2])/\d{4}"
_REF = r"ref(?:erencia)?[ \t:]+me{1,2}s[ \t]*[/|][ \t]*ano"
_TOTAL = r"total[ \t]+[ao][ \t]+pagar(?:[ \t]+r\$)?"

_DISTRIBUIDORA = re.compile(
    r"(?m)^[ \t|«»\[\]©]*neoenergia(?:[ \t]+distribuicao[.]?)?[ \t\n]+"
    r"brasilia\b(?:[ \t]+s\.?a\.?)?(?=[ \t,|.\n]|$)"
)
_LOGO_EM_DUAS_LINHAS = re.compile(r"(?m)^[^\n]{0,12}\bneoenergia\b[^\n]{0,75}\n[ \t|]*brasilia\b")
_REF_ISOLADA = re.compile(rf"(?m)^[ \t|]*{_REF}[ \t.:|]*\n[ \t|]*({_MES})(?=[ \t|]*$)")
_TOTAL_ISOLADO = re.compile(rf"(?m)^[ \t|]*{_TOTAL}[ \t.:|]*\n[ \t|]*({_MOEDA})[ \t|]*$")
_CABECALHO = re.compile(
    rf"(?m)^[^\n]{{0,12}}\b{_REF}[ \t.:|\[]+{_TOTAL}\b[^\n]{{0,42}}\n"
    rf"[^\n\d]{{0,8}}({_MES})[ \t|]+({_MOEDA})[ \t|]+\d{{2}}/\d{{2}}/\d{{4}}\b[^\n]{{0,12}}$"
)
_TOTAL_COM_VENCIMENTO = re.compile(
    rf"(?m)\bvencimento[ \t|]+{_TOTAL}\b[^\n]{{0,60}}\n[ \t|]*"
    rf"(?:\d{{7,12}}[ \t|]+)?\d{{2}}/\d{{2}}/\d{{4}}[ \t|]+({_MOEDA})(?=[ \t|]|$)"
)
_GRUPO_EM_LINHA_SEGUINTE = re.compile(
    r"(?m)^[ \t|]*classificacao[ \t:|]*\n[ \t|]*(b[1-4])\b[ \t]+residencial\b"
)
_CONSUMO_ITEM = re.compile(
    rf"(?m)^[ \t|]*consumo[ \t]*[-–][ \t]*(tusd|te)[ \t|]+kwh[ \t.|]+({_NUMERO})"
    r"[ \t|]+\d+[,.]\d{3,}"
)
_ITEM_CONSUMO_NF3E = re.compile(r"consumo[ \t]*[-–][ \t]*(?:tusd|te)", re.I)
_ICMS_EM_COLUNAS = re.compile(
    rf"(?m)\bicms[ \t|]+({_MOEDA})[ \t|]+(\d{{1,2}},\d{{2}})"
    rf"[ \t|]+({_MOEDA})[ \t|]*$"
)

_ROTULOS: dict[str, str] = {
    "grupo_tarifario": r"classificacao\s*[:\-]?[ \t]*(b[1-4])(?:\b.*)?",
    "mes_referencia": r"ref(?:erencia)?\s*:?\s*me{1,2}s\s*/\s*ano\s*:?\s*(\d{1,2}/\d{4})",
    "leitura_anterior": rf"leitura anterior[ \t]*\(kwh\)[ \t]*:?[ \t]*({_NUMERO})",
    "leitura_atual": rf"leitura atual[ \t]*\(kwh\)[ \t]*:?[ \t]*({_NUMERO})",
    "consumo_kwh": rf"consumo[ \t]*\(kwh\)[ \t]*:?[ \t]*({_NUMERO})",
    "bandeira": rf"bandeira tarifaria[ \t]*:?[ \t]*({_BANDEIRA})",
    # O rótulo indica uma porcentagem. O OCR pode ler o glifo % como "Yo", "Y%" ou "%o".
    "aliquota_icms": (
        rf"aliquota do icms[ \t]*(?:\((?:%|yo|y%|%o)\))?[ \t]*:?[ \t]*({_NUMERO})[ \t]*%?"
    ),
    "total": rf"total a pagar[ \t]*(?:\(?r\$\)?)?[ \t]*:?\s*({_INTEIRO},\d{{2}})",
}
_CAMPOS_DO_OCR = {
    nome: re.compile(rf"(?m)^[ \t]*{rotulo}[ \t]*$") for nome, rotulo in _ROTULOS.items()
}


_CABECALHO_ITENS = re.compile(r"descricao[ \t]+qtd\s*\(kwh\)\s+tarifa\s+valor\s*\(r\$\)")
_FIM_ITENS = re.compile(r"total a pagar\b")
_LINHA_COBRANCA = re.compile(
    rf"(?P<descricao>[A-Za-zÀ-ÿ][^\d\r\n]*?)[ \t]+"
    rf"(?:(?P<quantidade>{_NUMERO})[ \t]+(?P<tarifa>{_NUMERO})[ \t]+)?"
    rf"(?P<valor>-?{_INTEIRO},\d{{2}}-?)"
)
_PREFIXOS_ITENS = (
    "consumo",
    "energia",
    "adicional de bandeira",
    "acrescimo de bandeira",
    "contribuicao",
    "ilum",
    "credito",
    "multa",
    "juros",
)


class SemCamposOCR(ErroExtracao):
    """Leitura válida como operação, sem campos identificáveis no texto."""


def _sem_acentos(texto: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFKD", texto) if not unicodedata.combining(c)
    ).lower()


def _itens_de_tabela(texto: str) -> list[dict[str, str | None]]:
    """Lê somente as linhas de cobrança situadas na tabela identificada pelos rótulos."""
    linhas = anonimizar(texto).splitlines()
    cabecalhos = [
        i
        for i, linha in enumerate(linhas)
        if _CABECALHO_ITENS.fullmatch(_sem_acentos(linha.strip()))
    ]
    if len(cabecalhos) != 1:
        return []

    itens: list[dict[str, str | None]] = []
    for linha in linhas[cabecalhos[0] + 1 :]:
        limpa = linha.strip()
        if _FIM_ITENS.match(_sem_acentos(limpa)):
            break
        if not limpa or MARCA in limpa:
            continue
        achado = _LINHA_COBRANCA.fullmatch(limpa)
        if not achado or not _sem_acentos(achado["descricao"]).startswith(_PREFIXOS_ITENS):
            continue
        item = achado.groupdict()
        item["unidade"] = "kWh" if item["quantidade"] else None
        itens.append(item)
    return itens


def _br(valor: Decimal | None, fator: int = 1) -> str | None:
    return None if valor is None else format(valor * fator, "f").replace(".", ",")


def _item(item: ItemFatura) -> dict[str, str | None]:
    return {
        "descricao": item.descricao,
        "quantidade": _br(item.quantidade),
        "unidade": item.unidade,
        "tarifa": _br(item.tarifa),
        "tarifa_sem_tributos": _br(item.tarifa_sem_tributos),
        "valor": _br(item.valor),
    }


def _completar_layout(texto: str, parcial: dict[str, Any]) -> None:
    """Aproveita as tabelas conhecidas mesmo quando um rótulo obrigatório não é legível."""
    layout = LAYOUT_NEOENERGIA_B1
    if layout.bandeira_item.search(texto):
        parcial["bandeira"] = _bandeira(layout, texto)
    elif "bandeira" not in parcial and (bandeira := _bandeira(layout, texto)):
        parcial["bandeira"] = bandeira
    tributos = list(layout.icms.finditer(texto))
    if not tributos:
        tributos = [
            m
            for m in _ICMS_EM_COLUNAS.finditer(_sem_acentos(texto))
            if abs(_decimal(m[1]) * _decimal(m[2]) / 100 - _decimal(m[3])) <= Decimal("0.02")
        ]
    if len(tributos) == 1:
        parcial.setdefault("base_icms", tributos[0][1])
        parcial.setdefault("aliquota_icms", tributos[0][2])
        parcial.setdefault("valor_icms", tributos[0][3])

    medidores = list(layout.medidor.finditer(texto))
    if medidores:
        parcial["medidores"] = [
            {"leitura_anterior": m[1], "leitura_atual": m[2], "constante": m[3]} for m in medidores
        ]
        parcial.setdefault(
            "consumo_kwh", _br(sum((_decimal(m[4]) for m in medidores), start=Decimal(0)))
        )
    if "itens" not in parcial:
        itens = _itens(texto)
        if not medidores:
            # Sem a tabela do medidor, reconhece apenas as linhas NF3e com rótulo,
            # unidade e oito colunas numéricas. Uma leitura isolada não identifica uma cobrança.
            itens = [
                item
                for item in itens
                if _ITEM_CONSUMO_NF3E.fullmatch(item.descricao)
                and item.unidade == "kWh"
                and item.tarifa_sem_tributos is not None
            ]
        if itens:
            parcial["itens"] = [_item(item) for item in itens]


def _completar_campos_da_foto(texto: str, parcial: dict[str, Any]) -> None:
    for campo, padrao in (
        ("grupo_tarifario", _GRUPO_EM_LINHA_SEGUINTE),
        ("mes_referencia", _REF_ISOLADA),
        ("total", _TOTAL_ISOLADO),
    ):
        valores = set(padrao.findall(texto))
        if len(valores) == 1:
            parcial.setdefault(campo, valores.pop())

    pares = set(_CABECALHO.findall(texto))
    if len(pares) == 1:
        mes, total = pares.pop()
        parcial.setdefault("mes_referencia", mes)
        parcial.setdefault("total", total)

    valores = set(_TOTAL_COM_VENCIMENTO.findall(texto))
    if len(valores) == 1:
        parcial.setdefault("total", valores.pop())

    consumo_tusd: set[Decimal] = set()
    consumo_te: set[Decimal] = set()
    for item, quantidade in _CONSUMO_ITEM.findall(texto):
        (consumo_tusd if item == "tusd" else consumo_te).add(_decimal(quantidade))
    if consumo_tusd == consumo_te and len(consumo_tusd) == 1:
        parcial.setdefault("consumo_kwh", _br(consumo_tusd.pop()))


def campos_lidos_por_ocr(texto: str) -> Mapping[str, Any]:
    """Extrai o contrato quando o layout é conhecido ou preserva os campos identificados."""

    if contem_instrucao_controle(texto):
        raise ErroExtracao("O documento contém instruções que não fazem parte da fatura.")
    try:
        fatura = parse_texto(texto)
    except ErroExtracao:
        parcial: dict[str, Any] = {}
        sem_acentos = _sem_acentos(texto)
        for nome, padrao in _CAMPOS_DO_OCR.items():
            valores = set(padrao.findall(sem_acentos))
            if len(valores) == 1:
                parcial[nome] = valores.pop()
        linhas = [linha for linha in sem_acentos.splitlines() if linha.strip()]
        if (
            _DISTRIBUIDORA.search(sem_acentos)
            or _LOGO_EM_DUAS_LINHAS.search("\n".join(linhas[:8]))
            or any(distribuidora_brasilia(linha) for linha in texto.splitlines())
        ):
            parcial["distribuidora"] = "Neoenergia Brasília"
        if itens := _itens_de_tabela(texto):
            parcial["itens"] = itens
        _completar_layout(texto, parcial)
        _completar_campos_da_foto(sem_acentos, parcial)
        mes_texto = parcial.get("mes_referencia")
        if isinstance(mes_texto, str):
            achado_mes = re.fullmatch(r"(\d{1,2})/(\d{4})", mes_texto)
            if achado_mes:
                try:
                    mes_atual = date(int(achado_mes[2]), int(achado_mes[1]), 1)
                except ValueError:
                    mes_atual = None
                if mes_atual is not None:
                    historico, historico_parcial = extrair_historico_texto(texto, mes_atual)
                    parcial["historico_consumo"] = [
                        {
                            "mes_referencia": h.mes_referencia.strftime("%m/%Y"),
                            "consumo_kwh": _br(h.consumo_kwh),
                        }
                        for h in historico
                    ]
                    parcial["historico_consumo_parcial"] = historico_parcial
        if not parcial:
            raise SemCamposOCR("Não foram identificados campos da fatura.") from None
        return parcial

    return {
        "distribuidora": fatura.distribuidora,
        "grupo_tarifario": fatura.grupo_tarifario,
        "mes_referencia": fatura.mes_referencia.strftime("%m/%Y"),
        "leitura_anterior": _br(fatura.leitura_anterior),
        "leitura_atual": _br(fatura.leitura_atual),
        "consumo_kwh": _br(fatura.consumo_kwh),
        "historico_consumo": [
            {
                "mes_referencia": h.mes_referencia.strftime("%m/%Y"),
                "consumo_kwh": _br(h.consumo_kwh),
            }
            for h in fatura.historico_consumo
        ],
        "historico_consumo_parcial": fatura.historico_consumo_parcial,
        "bandeira": fatura.bandeira,
        "aliquota_icms": _br(fatura.aliquota_icms, 100),
        "base_icms": _br(fatura.base_icms),
        "valor_icms": _br(fatura.valor_icms),
        "total": _br(fatura.total),
        "itens": [_item(item) for item in fatura.itens],
        "medidores": [
            {
                "leitura_anterior": _br(m.leitura_anterior),
                "leitura_atual": _br(m.leitura_atual),
                "constante": _br(m.constante),
            }
            for m in fatura.medidores
        ],
    }
