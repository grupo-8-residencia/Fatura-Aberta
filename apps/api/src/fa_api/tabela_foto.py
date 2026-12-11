"""Confere o consumo impresso nas cobranças de energia com o quadro do medidor."""

import re

from fa_api.celulas_ocr import _pagina, _Palavra

_QUANTIDADE = r"\d{1,6}[.,]\d{2}"
_QUANTIDADE_TARIFA = re.compile(rf"({_QUANTIDADE})[/|\]]\d[.,]\d{{6,9}}[|\]]?[.]?")
_QUANTIDADE_COM_DIVISA = re.compile(rf"({_QUANTIDADE})[/|\]][^\d\s]{{0,2}}")
_CONSTANTE = re.compile(r"\d{1,3}[,.]\d{5,6}")


def _quantidade_da_linha(
    palavras: list[_Palavra], rotulo: _Palavra, intervalo: float
) -> tuple[_Palavra, str, bool] | None:
    linha = [
        p
        for p in palavras
        if p.x > rotulo.x + rotulo.w
        and abs((p.y + p.h / 2) - (rotulo.y + rotulo.h / 2)) < intervalo * 0.60
    ]
    candidatas = []
    for p in linha:
        completa = _QUANTIDADE_TARIFA.fullmatch(p.texto)
        if completa:
            candidatas.append((p, completa[1].replace(".", ","), True))
            continue
        # O OCR às vezes separa a tarifa no delimitador vertical da célula.
        curta = _QUANTIDADE_COM_DIVISA.fullmatch(p.texto)
        if curta and any(
            p.x + p.w <= q.x <= p.x + p.w + 2 * p.h and re.fullmatch(r"\d{6,9}(?:\]|\|)?", q.texto)
            for q in linha
        ):
            candidatas.append((p, curta[1].replace(".", ","), False))
    return candidatas[0] if len(candidatas) == 1 else None


def consumo_confirmado_na_tabela(tsv: str) -> str | None:
    """Exige duas quantidades coincidentes e confirmação no quadro separado do medidor."""
    largura, altura_pagina, palavras = _pagina(tsv)
    if min(largura, altura_pagina) <= 0:
        return None
    tusd = [p for p in palavras if p.rotulo in {"consumotusd", "consumotuso"}]
    te = [p for p in palavras if p.rotulo == "consumote"]
    if len(tusd) != 1 or len(te) != 1:
        return None
    primeira, segunda = tusd[0], te[0]
    altura = max(primeira.h, segunda.h)
    intervalo = (segunda.y + segunda.h / 2) - (primeira.y + primeira.h / 2)
    if not 0.65 * altura < intervalo < 3 * altura or abs(segunda.x - primeira.x) > altura:
        return None
    a = _quantidade_da_linha(palavras, primeira, intervalo)
    b = _quantidade_da_linha(palavras, segunda, intervalo)
    if not a or not b or a[1] != b[1] or not (a[2] or b[2]):
        return None
    if abs(a[0].x - b[0].x) > altura or b[0].y - a[0].y < intervalo * 0.5:
        return None

    postos = [p for p in palavras if p.rotulo == "postos" and p.y > segunda.y + 5 * intervalo]
    if len(postos) != 1:
        return None
    cabecalho = postos[0]
    # As leituras anterior/atual e a constante ficam sob o cabeçalho de postos horários.
    if not any(
        p.rotulo in {"grandezas", "anterior", "atual"} and abs(p.y - cabecalho.y) <= 3 * altura
        for p in palavras
    ):
        return None
    constantes = [
        p
        for p in palavras
        if p.x > cabecalho.x + cabecalho.w
        and 0 < p.y - cabecalho.y < 8 * altura
        and _CONSTANTE.fullmatch(p.texto.strip("|[]()'"))
    ]
    if len(constantes) != 1:
        return None
    constante = constantes[0]
    consumos = [
        p.texto.strip("|[]()'").replace(".", ",")
        for p in palavras
        if constante.x + constante.w <= p.x < constante.x + 4 * constante.w
        and abs(p.y + p.h / 2 - constante.y - constante.h / 2) <= altura
        and re.fullmatch(_QUANTIDADE, p.texto.strip("|[]()'"))
    ]
    return a[1] if consumos == [a[1]] else None
