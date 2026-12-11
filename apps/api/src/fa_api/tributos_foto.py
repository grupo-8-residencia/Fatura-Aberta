"""Lê as três colunas impressas da linha ICMS de uma tabela de tributos."""

import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation

from PIL import Image, ImageChops, ImageFilter, ImageOps

CAMPOS_ICMS = ("base_icms", "aliquota_icms", "valor_icms")
_NUMERO = re.compile(r"(?:\d{1,3}(?:\.\d{3})+,\d{2}|\d{1,9}[.,]\d{2})")
_ROTULOS_COLUNA = {"base": 0, "aliquota": 1, "alíquota": 1, "valor": 2}


def ordem_fiscal_incompativel(texto: str) -> bool:
    """Um cabeçalho fiscal legível prevalece sobre a ordem presumida dos números."""
    if "cofins" not in texto.casefold() or "icms" not in texto.casefold():
        return False
    linhas = texto.casefold().splitlines()
    for i, linha in enumerate(linhas):
        indices = [_ROTULOS_COLUNA[r] for r in re.findall(r"\b(?:base|al[ií]quota|valor)\b", linha)]
        if set(indices) != {0, 1, 2} or indices == sorted(indices):
            continue
        proximas = "\n".join(linhas[i + 1 : i + 7])
        if "tribut" in linha or (
            re.search(r"(?m)^\s*[|]?\s*cofins\b", proximas)
            and re.search(r"(?m)^\s*[|]?\s*icms\b", proximas)
        ):
            return True
    return False


@dataclass(frozen=True)
class _Palavra:
    x: int
    y: int
    w: int
    h: int
    linha: tuple[str, ...]
    texto: str

    @property
    def rotulo(self) -> str:
        return self.texto.casefold().strip("|[]():.,;")


def _pagina(tsv: str) -> tuple[int, int, list[_Palavra]]:
    palavras: list[_Palavra] = []
    largura = altura = 0
    for linha in tsv.splitlines()[1:]:
        partes = linha.split("\t", 11)
        if len(partes) != 12 or not all(v.isdecimal() and len(v) < 8 for v in partes[6:10]):
            continue
        x, y, w, h = map(int, partes[6:10])
        if partes[0] == "1":
            largura, altura = w, h
        if partes[0] == "5" and w and h:
            palavras.append(_Palavra(x, y, w, h, tuple(partes[1:5]), partes[11].strip()))
    return largura, altura, palavras


def _linha_de_tributo(palavras: list[_Palavra], rotulo: _Palavra) -> list[_Palavra]:
    return sorted(
        (
            p
            for p in palavras
            if p.linha == rotulo.linha
            and p.x >= rotulo.x + rotulo.w
            and any(c.isdecimal() for c in p.texto)
        ),
        key=lambda p: p.x,
    )


def _decimal(texto: str) -> Decimal:
    return Decimal(texto.replace(".", "").replace(",", ".") if "," in texto else texto)


def _percentual_na_coluna_correta(
    palavras: list[_Palavra], rotulo: _Palavra, celulas: list[_Palavra]
) -> bool:
    """Um percentual separado pelo OCR precisa estar logo após a segunda célula."""
    base, aliquota, valor = celulas
    if "%" in base.texto or "%" in valor.texto:
        return False
    marcas = [
        p
        for p in palavras
        if p.linha == rotulo.linha and "%" in p.texto and not any(c.isdecimal() for c in p.texto)
    ]
    if not marcas:
        return True
    if len(marcas) != 1 or "%" in aliquota.texto:
        return False
    marca = marcas[0]
    fim_aliquota = aliquota.x + aliquota.w
    return (
        marca.texto.strip("|[]();:") == "%"
        and fim_aliquota <= marca.x <= fim_aliquota + rotulo.h
        and marca.x + marca.w <= valor.x
    )


def _ler_tabela(tsv: str) -> dict[str, str]:
    _, _, palavras = _pagina(tsv)
    icms = [p for p in palavras if p.rotulo == "icms"]
    if len(icms) != 1:
        return {}
    rotulo = icms[0]
    cofins = [
        p
        for p in palavras
        if p.rotulo == "cofins"
        and abs(p.x - rotulo.x) < rotulo.h
        and 0.5 * rotulo.h < rotulo.y - p.y < 3 * rotulo.h
    ]
    if len(cofins) != 1:
        return {}
    linha = _linha_de_tributo(palavras, rotulo)
    vizinha = _linha_de_tributo(palavras, cofins[0])
    if len(linha) != 3 or len(vizinha) != 3:
        return {}
    centros = [c.x + c.w / 2 for c in linha]
    for p in palavras:
        posicao = _ROTULOS_COLUNA.get(p.rotulo)
        if posicao is None or not 0 < cofins[0].y - p.y < 7 * rotulo.h:
            continue
        centro = p.x + p.w / 2
        if (
            centros[0] - rotulo.h <= centro <= centros[-1] + rotulo.h
            and min(range(3), key=lambda i: abs(centros[i] - centro)) != posicao
        ):
            return {}
    for celula, acima in zip(linha, vizinha, strict=True):
        centro = celula.x + celula.w / 2
        if abs(centro - (acima.x + acima.w / 2)) > rotulo.h:
            return {}
    if not _percentual_na_coluna_correta(
        palavras, rotulo, linha
    ) or not _percentual_na_coluna_correta(palavras, cofins[0], vizinha):
        return {}
    textos = [celula.texto.strip("|[]();:") for celula in linha]
    textos[1] = textos[1].removesuffix("%")
    if not all(_NUMERO.fullmatch(t) for t in textos):
        return {}
    base, percentual, valor = map(_decimal, textos)
    if not (base > 0 and 0 < percentual <= 100 and valor > 0):
        return {}
    if abs(base * percentual / 100 - valor) > Decimal("0.01"):
        return {}
    return dict(
        zip(
            CAMPOS_ICMS,
            (format(v, ".2f").replace(".", ",") for v in (base, percentual, valor)),
            strict=True,
        )
    )


def reler_tributos(
    foto: Image.Image,
    tsv: str,
    ler_tsv: Callable[[Image.Image], str],
    campos: Mapping[str, object],
) -> dict[str, str]:
    """Relê até dois quadros com o prazo comum do chamador. Retorna só novos campos."""
    if all(campos.get(c) not in (None, "") for c in CAMPOS_ICMS):
        return {}
    largura, altura, palavras = _pagina(tsv)
    rotulos = [
        p
        for p in palavras
        if p.rotulo in {"pis", "cofins", "icms"}
        and altura * 0.30 < p.y < altura
        and 0 <= p.x < largura
    ]
    if not rotulos:
        return {}
    ancora = max(rotulos, key=lambda p: (p.y, -p.x))
    x = ancora.x / largura
    y = (ancora.y + ancora.h / 2) / altura
    caixas = [(max(0.0, x - 0.055), max(0.0, y - 0.085), min(1.0, x + 0.46), min(1.0, y + 0.052))]
    # Em NF3e com ICMS também no cabeçalho dos itens, o quadro fiscal fica abaixo.
    if any(p.rotulo.startswith("base") and p.y > (y + 0.13) * altura for p in palavras):
        caixas.append((0.425, min(0.81, y + 0.16), 0.985, 1.0))
    for x1, y1, x2, y2 in caixas:
        largura_foto, altura_foto = foto.size
        recorte = foto.crop(
            (
                round(x1 * largura_foto),
                round(y1 * altura_foto),
                round(x2 * largura_foto),
                round(y2 * altura_foto),
            )
        ).convert("L")
        if not min(recorte.size):
            continue
        escala = min(4.0, 1470 / recorte.width)
        recorte = recorte.resize(
            (round(recorte.width * escala), max(1, round(recorte.height * escala))),
            Image.Resampling.LANCZOS,
        )
        fundo = recorte.filter(ImageFilter.BoxBlur(22))
        realce = ImageOps.autocontrast(ImageChops.subtract(recorte, fundo, offset=230), cutoff=1)
        lidos = _ler_tabela(ler_tsv(realce))
        if lidos:
            try:
                if any(
                    campos.get(c) not in (None, "")
                    and _decimal(str(campos[c])) != _decimal(lidos[c])
                    for c in CAMPOS_ICMS
                ):
                    return {}
            except InvalidOperation:
                return {}
            return {c: v for c, v in lidos.items() if campos.get(c) in (None, "")}
    return {}
