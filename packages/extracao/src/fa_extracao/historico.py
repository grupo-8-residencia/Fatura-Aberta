"""Lê somente pares mês/kWh de uma tabela de histórico na fatura atual."""

import re
import unicodedata
from datetime import date
from decimal import Decimal, InvalidOperation

from fa_contratos import ConsumoMensal

_MES = r"(?:0?[1-9]|1[0-2]|jan|fev|mar|abr|mai|jun|jul|ago|set|out|nov|dez)/(?:\d{2}|\d{4})"
_VALOR = r"(?:\d{1,3}(?:\.\d{3})+|\d+)(?:,\d{1,3})?"
_PAR = re.compile(rf"^\s*(?P<mes>{_MES})\s*[|:;\-]?\s+(?P<valor>{_VALOR})\s*(?:kwh)?\s*$", re.I)
_MES_TOKEN = re.compile(rf"^{_MES}$", re.I)
_VALOR_TOKEN = re.compile(rf"^{_VALOR}$")
_FIM = re.compile(r"^(?:itens? de fatura|tributos?|medidor|total a pagar|dados da unidade)", re.I)
_ABREVIACOES = {
    "jan": 1,
    "fev": 2,
    "mar": 3,
    "abr": 4,
    "mai": 5,
    "jun": 6,
    "jul": 7,
    "ago": 8,
    "set": 9,
    "out": 10,
    "nov": 11,
    "dez": 12,
}


def _normalizar(texto: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFKD", texto) if not unicodedata.combining(c)
    ).lower()


def _mes(texto: str) -> date | None:
    if not _MES_TOKEN.fullmatch(texto):
        return None
    mes_txt, ano_txt = texto.lower().split("/")
    mes = _ABREVIACOES.get(mes_txt, int(mes_txt) if mes_txt.isdigit() else 0)
    ano = int(ano_txt)
    if len(ano_txt) == 2:
        ano += 2000
    try:
        return date(ano, mes, 1)
    except ValueError:
        return None


def _consumo(texto: str) -> Decimal | None:
    if not _VALOR_TOKEN.fullmatch(texto):
        return None
    try:
        valor = Decimal(texto.replace(".", "").replace(",", "."))
        if 0 <= valor <= 1_000_000:
            return valor
    except InvalidOperation:
        pass
    return None


def extrair_historico_texto(texto: str, mes_atual: date) -> tuple[list[ConsumoMensal], bool]:
    """Devolve meses anteriores em ordem crescente e sinaliza tabela ilegível/parcial.

    Reconhece linhas ``MM/AAAA 123,4`` ou ``JAN/26 123,4`` após o cabeçalho
    ``Histórico de consumo (kWh)``. Também reconhece duas linhas com meses e
    consumos em colunas. Não infere meses ausentes nem lê valores fora da tabela.
    """
    linhas = [_normalizar(linha).strip() for linha in texto.splitlines()]
    inicios = [i for i, linha in enumerate(linhas) if "historico" in linha and "consumo" in linha]
    if not inicios:
        return [], False
    valores: dict[date, Decimal] = {}
    conflitantes: set[date] = set()
    parcial = False

    def acrescentar(mes_txt: str, consumo_txt: str) -> None:
        nonlocal parcial
        mes, consumo = _mes(mes_txt), _consumo(consumo_txt)
        if mes is None or consumo is None or mes >= mes_atual:
            parcial = True
            return
        if mes in valores and valores[mes] != consumo:
            conflitantes.add(mes)
            parcial = True
        elif mes not in conflitantes:
            valores[mes] = consumo

    for posicao, inicio in enumerate(inicios):
        fim = inicios[posicao + 1] if posicao + 1 < len(inicios) else len(linhas)
        trecho = linhas[inicio + 1 : min(inicio + 20, fim)]
        for indice, linha in enumerate(trecho):
            if _FIM.match(linha):
                break
            if (
                not linha
                or ("historico" in linha and "consumo" in linha)
                or linha.startswith(("mes/ano", "mes consumo", "mes  consumo"))
            ):
                continue
            achado = _PAR.fullmatch(linha)
            if achado:
                acrescentar(achado["mes"], achado["valor"])
                continue
            partes = linha.replace("|", " ").split()
            meses = [token for token in partes if _MES_TOKEN.fullmatch(token)]
            if len(meses) >= 2 and indice + 1 < len(trecho):
                proxima = trecho[indice + 1].replace("|", " ").split()
                consumos = [token for token in proxima if _VALOR_TOKEN.fullmatch(token)]
                if len(meses) == len(consumos):
                    for mes_txt, consumo_txt in zip(meses, consumos, strict=True):
                        acrescentar(mes_txt, consumo_txt)
                    continue
            # Uma linha com mês ou kWh parcialmente reconhecido não vira valor estimado.
            if re.search(r"\b(?:\d{1,2}/\d{2,4}|kwh)\b", linha):
                parcial = True
    for mes in conflitantes:
        valores.pop(mes, None)
    if not valores:
        parcial = True
    if len(valores) > 13:
        parcial = True
    itens = [
        ConsumoMensal(mes_referencia=mes, consumo_kwh=valores[mes]) for mes in sorted(valores)[-13:]
    ]
    return itens, parcial
