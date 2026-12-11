"""Releitura local da célula de classificação nas fotos de faturas."""

import re
import unicodedata
from collections.abc import Callable
from typing import NamedTuple

from PIL import Image, ImageOps

_CLASSES = {"residencial", "comercial", "industrial", "rural"}
_CLASSE_LIDA = re.compile(
    r"(?i)(?<!\w)B[ \t]*([1-4])[ \t]*(residencial|comercial|industrial|rural)\b"
)
_QTD_TARIFA = re.compile(r"(\d{1,3}(?:\.\d{3})*,\d{2}|\d+,\d{2})[/|\]]\d[.,]\d{6,9}")


class _Celula(NamedTuple):
    texto: str
    x: float
    y: float
    altura: int


def consumo_em_colunas(tsv: str) -> str | None:
    """Duas quantidades iguais, lidas em linhas independentes de TE e TUSD."""
    rotulos: dict[str, list[_Celula]] = {"consumote": [], "consumotusd": []}
    unidades: list[_Celula] = []
    quantidades: list[_Celula] = []
    for linha in tsv.splitlines()[1:]:
        partes = linha.split("\t", 11)
        if len(partes) != 12 or partes[0] != "5":
            continue
        texto = partes[-1].strip()
        nome = re.sub(r"[-: ]", "", texto.casefold())
        quantidade = _QTD_TARIFA.fullmatch(texto)
        if nome not in rotulos and nome != "kwh" and quantidade is None:
            continue
        x, y, w, h = map(int, partes[6:10])
        # A borda esquerda mantém o alinhamento mesmo se a tarifa tiver mais dígitos.
        celula = _Celula(texto, x, y + h / 2, h)
        if nome in rotulos:
            rotulos[nome].append(celula)
        elif nome == "kwh":
            unidades.append(celula)
        elif quantidade is not None:
            quantidades.append(celula._replace(texto=quantidade[1]))
    if any(len(grupo) != 1 for grupo in rotulos.values()):
        return None
    tusd, te = rotulos["consumotusd"][0], rotulos["consumote"][0]
    altura = max(te.altura, tusd.altura)
    intervalo = te.y - tusd.y
    if not 0.65 * altura < intervalo < 3 * altura or abs(te.x - tusd.x) > altura:
        return None
    leituras: list[_Celula] = []
    for rotulo in (tusd, te):
        kwh = [u for u in unidades if u.x > rotulo.x and abs(u.y - rotulo.y) < intervalo * 0.56]
        if len(kwh) != 1:
            return None
        # Pequena inclinação: as colunas podem descer ou subir ao longo da mesma linha.
        u = kwh[0]
        inclinacao = (u.y - rotulo.y) / (u.x - rotulo.x)
        valores = [
            q
            for q in quantidades
            if u.x < q.x < u.x + (u.x - rotulo.x)
            and abs(q.y - (u.y + inclinacao * (q.x - u.x))) < intervalo * 0.43
        ]
        if len(valores) != 1:
            return None
        leituras.append(valores[0])
    a, b = leituras
    if a.texto == b.texto and abs(a.x - b.x) < altura and b.y - a.y > intervalo * 0.6:
        return a.texto
    return None


def reler_classificacao(
    imagem: Image.Image, tsv: str, ler: Callable[[Image.Image, str], str]
) -> str | None:
    """Relê o código impresso junto à classe, somente sob o rótulo de classificação."""
    largura = altura = 0
    cabecalhos: list[tuple[int, int, int]] = []
    classes: list[tuple[str, int, int, int, int]] = []
    for linha in tsv.splitlines()[1:]:
        partes = linha.split("\t", 11)
        if len(partes) != 12:
            continue
        if partes[0] == "1":
            largura, altura = int(partes[8]), int(partes[9])
        if partes[0] != "5":
            continue
        x, y, w, h = map(int, partes[6:10])
        if y > altura * 0.4 or x > largura * 0.5 or w < 1 or h < 1:
            continue
        rotulo = "".join(
            c for c in unicodedata.normalize("NFKD", partes[11].lower()) if c.isalpha()
        )
        # As bordas da tabela podem cortar o início da palavra "classificação".
        if rotulo in {"classificacao", "lassificacao", "assificacao", "sificacao"}:
            cabecalhos.append((x, y, h))
        elif rotulo in _CLASSES:
            classes.append((rotulo, x, y, w, h))
    if len(cabecalhos) != 1:
        return None
    cx, cy, ch = cabecalhos[0]
    candidatas = [
        classe
        for classe in classes
        if 0 < classe[2] - cy < 3 * max(ch, classe[4])
        and abs(classe[1] - cx) < 3 * max(ch, classe[4])
    ]
    if len(candidatas) != 1:
        return None
    nome, x, y, w, h_ocr = candidatas[0]
    h_texto = min(float(h_ocr), w * 0.25)
    esquerda, topo = max(0, round(x - 2.4 * h_texto)), max(0, round(y - 0.35 * h_texto))
    direita = min(largura, round(x + w + 0.8 * h_texto))
    base = min(altura, round(y + 1.22 * h_texto))
    dx, dy = direita - esquerda, base - topo
    if not (1 <= dx <= 24 * dy and dy >= 4):
        return None
    # Recorta só esta faixa da imagem nativa, respeitando a escala usada pelo TSV.
    sx, sy = imagem.width / largura, imagem.height / altura
    faixa = imagem.resize(
        (dx, dy), Image.Resampling.BICUBIC, box=(esquerda * sx, topo * sy, direita * sx, base * sy)
    )
    faixa = faixa.resize((max(1, round(dx * 84 / dy)), 84), Image.Resampling.LANCZOS)
    texto = ler(ImageOps.autocontrast(faixa.convert("L"), cutoff=1), "7")
    correspondencias = set(_CLASSE_LIDA.findall(texto.lower()))
    if len(correspondencias) == 1:
        numero, lida = correspondencias.pop()
        if nome == lida:
            return f"B{numero}"
    return None
