"""Relê as duas células do cabeçalho NF3e a partir dos seus rótulos impressos."""

import re
import unicodedata
from collections.abc import Callable
from dataclasses import dataclass

from PIL import Image, ImageOps


@dataclass(frozen=True)
class _Palavra:
    x: float
    y: float
    w: float
    h: float
    texto: str

    @property
    def rotulo(self) -> str:
        return "".join(c for c in unicodedata.normalize("NFD", self.texto.lower()) if c.isalpha())


def _pagina(tsv: str) -> tuple[int, int, list[_Palavra]]:
    largura = altura = 0
    palavras = []
    for linha in tsv.splitlines()[1:]:
        celulas = linha.split("\t", 11)
        if len(celulas) != 12 or not all(c.isdecimal() for c in celulas[6:10]):
            continue
        x, y, w, h = map(int, celulas[6:10])
        if celulas[0] == "1":
            largura, altura = w, h
        elif celulas[0] == "5" and w and h and celulas[11].strip():
            palavras.append(_Palavra(x, y, w, h, celulas[11].strip()))
    return largura, altura, palavras


def _colunas(palavras: list[_Palavra]) -> list[tuple[_Palavra, _Palavra]]:
    referencias = [p for p in palavras if p.rotulo == "ref"]
    pagamentos = [p for p in palavras if p.rotulo == "pagar"]
    if len(referencias) > 4 or len(pagamentos) > 4:
        return []
    pares = []
    for ref in referencias:
        for pagar in pagamentos:
            distancia = pagar.x - ref.x
            if distancia <= ref.w or abs(pagar.y - ref.y) >= 2 * max(pagar.h, ref.h):
                continue
            tem_mes = any(
                p.rotulo in {"mes", "mesano"}
                and ref.x + 0.6 * ref.w < p.x < ref.x + 0.35 * distancia
                and abs(p.y - ref.y) < 1.2 * max(ref.h, p.h)
                for p in palavras
            )
            tem_total = any(
                p.rotulo == "total"
                and pagar.x - 0.35 * distancia < p.x < pagar.x
                and abs(p.y - pagar.y) < max(p.h, pagar.h)
                for p in palavras
            )
            if tem_mes and tem_total:
                pares.append((ref, pagar))
    return pares


_FORMAS = {
    "mes_referencia": re.compile(r"(?:0[1-9]|1[012])/(?:19|20)\d{2}"),
    "total": re.compile(r"(?:\d{1,3}(?:\.\d{3})+|\d+),\d{2}"),
}


def reler_celulas(
    foto: Image.Image,
    tsv: str,
    faltam: set[str],
    executar: Callable[[Image.Image, str, bool], str],
) -> dict[str, str]:
    """O callback compartilha o prazo do pedido. No máximo uma faixa e duas células."""
    largura, altura, palavras = _pagina(tsv)
    if not faltam.intersection(_FORMAS) or not largura or not altura:
        return {}
    ancoras = [p for p in palavras if p.rotulo == "vencimento" and 0.05 < p.y / altura < 0.5]
    if len(ancoras) != 1:
        return {}
    ancora = ancoras[0]
    topo = max(0, int((ancora.y - max(0.016 * altura, 4 * ancora.h)) * foto.height / altura))
    fim = min(
        foto.height, int((ancora.y + max(0.025 * altura, 6 * ancora.h)) * foto.height / altura)
    )
    faixa = foto.crop((0, topo, foto.width, fim))
    escala = min(3.0, 3000 / foto.width)
    faixa = ImageOps.autocontrast(faixa, cutoff=1).resize(
        (max(1, round(faixa.width * escala)), max(1, round(faixa.height * escala))),
        Image.Resampling.LANCZOS,
    )
    _, _, palavras = _pagina(executar(faixa, "6", True))
    pares = _colunas(palavras)
    if len(pares) != 1:
        return {}
    ref, pagar = pares[0]
    distancia = pagar.x - ref.x
    campos = {}
    for campo, rotulo in (("mes_referencia", ref), ("total", pagar)):
        if campo not in faltam:
            continue
        mes = campo == "mes_referencia"
        linha = [
            p
            for p in palavras
            if (-0.11 if mes else -0.15) < (p.x - rotulo.x) / distancia < (0.26 if mes else 0.27)
            and 0.6 < (p.y - rotulo.y) / rotulo.h < 2.95
            and p.h >= 0.46 * rotulo.h
            and (mes or any(c.isdigit() for c in p.texto))
        ]
        if not linha or max(p.y for p in linha) - min(p.y for p in linha) > 0.85 * rotulo.h:
            continue
        esquerda = min(p.x for p in linha) - (0.65 * rotulo.h if mes else 0)
        direita = max(p.x + p.w for p in linha)
        y = min(p.y for p in linha)
        altura_texto = max(p.y + p.h for p in linha) - y
        if direita - esquerda > 0.46 * distancia or altura_texto > 2 * rotulo.h:
            continue
        # Reutiliza pixels originais, inclusive o dígito de borda perdido na segmentação.
        caixa = (
            int((esquerda - 0.2 * altura_texto) / escala),
            topo + int((y - 0.13 * altura_texto) / escala),
            int((direita + 0.2 * altura_texto) / escala) + 1,
            topo + int((y + 1.13 * altura_texto) / escala) + 1,
        )
        celula = ImageOps.autocontrast(foto.crop(caixa), cutoff=1)
        celula = celula.resize(
            (max(1, min(1600, round(celula.width * 50 / celula.height))), 50),
            Image.Resampling.LANCZOS,
        )
        leitura = executar(ImageOps.expand(celula, border=8, fill="white"), "7", False).strip()
        if _FORMAS[campo].fullmatch(leitura):
            campos[campo] = leitura
    return campos
