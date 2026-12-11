"""Lê as colunas do cabeçalho a partir das caixas de palavras do Tesseract."""

import re
import unicodedata
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class _Palavra:
    texto: str
    x: float
    y: float
    altura: int


_MES = re.compile(r"(?:0?[1-9]|1[0-2])/(?:19|20)\d{2}")
_DINHEIRO = re.compile(r"(?:\d{1,3}(?:\.\d{3})+|\d+),\d{2}")
_DATA = re.compile(r"\d{2}/\d{2}/(?:19|20)\d{2}")


def _rotulo(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", texto.lower()) if c.isalpha())


def _data_valida(texto: str) -> bool:
    if not _DATA.fullmatch(texto):
        return False
    try:
        datetime.strptime(texto, "%d/%m/%Y")
    except ValueError:
        return False
    return True


def faixa_do_cabecalho(tsv: str, mes_lido: str | None) -> tuple[float, float, float, float] | None:
    """Localiza uma faixa curta para reler os pixels, sem atribuir valores pelo recorte."""
    linhas = tsv.splitlines()
    if len(linhas) < 2:
        return None
    pagina = linhas[1].split("\t", 11)
    if len(pagina) != 12 or pagina[0] != "1":
        return None
    largura, altura = int(pagina[8]), int(pagina[9])
    if min(largura, altura) <= 0:
        return None
    ancoras: list[tuple[int, float, float, float]] = []
    referencias: list[tuple[float, float, float]] = []
    vizinhos: list[tuple[str, float, float, float]] = []
    for linha in linhas[2:]:
        p = linha.split("\t", 11)
        if len(p) != 12 or p[0] != "5":
            continue
        esquerda, topo, w, alto_px = map(int, p[6:10])
        centro_x = (esquerda + w / 2) / largura
        centro_y, alto = (topo + alto_px / 2) / altura, alto_px / altura
        if not 0.05 < centro_y < 0.58 or alto <= 0:
            continue
        valor = p[11].strip(" |[]:;")
        if mes_lido and valor == mes_lido:
            referencias.append((esquerda / largura, topo / altura, alto))
        rotulo = _rotulo(valor)
        if _MES.fullmatch(valor) or rotulo in {"ref", "refmesano", "mesano"}:
            ancoras.append(
                (
                    int(bool(_MES.fullmatch(valor))) + int(rotulo.startswith("ref")),
                    centro_x,
                    centro_y,
                    alto,
                )
            )
        if rotulo in {"pagar", "total", "totala", "apagar", "vencimento"}:
            vizinhos.append((rotulo, centro_x, centro_y, alto))
        elif _data_valida(valor) or _DINHEIRO.fullmatch(valor):
            vizinhos.append(("data" if "/" in valor else "moeda", centro_x, centro_y, alto))
    if len(ancoras) > 30 or len(vizinhos) > 150:
        return None
    candidatos = []
    for peso, x, y, h in ancoras:
        sinais = {
            tipo
            for tipo, xx, yy, hh in vizinhos
            if xx > x + 0.1 and abs(yy - y) <= min(0.028, 3 * max(h, hh))
        }
        if len(sinais) >= 2:
            candidatos.append((len(sinais), peso, -y, x, h))
    if not candidatos:
        return None
    _, _, menos_y, x, h = max(candidatos)
    y = -menos_y
    if len(referencias) == 1 and abs(referencias[0][1] - y) < 0.04:
        x, y, h = referencias[0]
        return (
            max(0, x - 0.10),
            max(0, y - 3.5 * h),
            min(1, x + 0.80),
            min(1, y + 3.8 * h),
        )
    return 0, max(0, y - max(3.8 * h, 0.033)), 1, min(1, y + max(6 * h, 0.047))


def ler_tsv(tsv: str) -> tuple[str, dict[str, str]]:
    """Preserva o texto por linha e recupera só valores ligados a rótulos no cabeçalho."""
    palavras: list[_Palavra] = []
    linhas: dict[tuple[str, ...], list[str]] = {}
    largura = altura = 0
    for registro in tsv.splitlines()[1:]:
        partes = registro.split("\t", 11)
        if len(partes) != 12:
            continue
        if partes[0] == "1":
            largura, altura = int(partes[8]), int(partes[9])
        if partes[0] != "5" or not partes[11].strip():
            continue
        texto = partes[11].strip()
        linhas.setdefault(tuple(partes[1:5]), []).append(texto)
        x, y, w, h = map(int, partes[6:10])
        if w > 0 and h > 0 and y < altura * 0.62:
            palavras.append(_Palavra(texto.strip("|[]:;"), x + w / 2, y + h / 2, h))
    transcricao = "\n".join(" ".join(linha) for linha in linhas.values())
    if not largura or not altura:
        return transcricao, {}

    rotulos_mes = {"ref", "referencia", "mes", "mesano", "refmesano"}
    rotulos_total = {"pagar", "apagar", "total", "totala", "totalapagar"}
    rotulos_vencimento = {"vencimento"}
    rotulos = [(p, _rotulo(p.texto)) for p in palavras]
    rotulos = [(p, r) for p, r in rotulos if r in rotulos_mes | rotulos_total | rotulos_vencimento]
    meses = [p for p in palavras if _MES.fullmatch(p.texto)]
    totais = [p for p in palavras if _DINHEIRO.fullmatch(p.texto)]
    datas = [p for p in palavras if _data_valida(p.texto)]
    # Um documento com repetição excessiva de candidatos não oferece um cabeçalho inequívoco.
    if len(meses) > 20 or len(totais) > 100 or len(datas) > 30 or len(rotulos) > 80:
        return transcricao, {}
    pares: set[tuple[str, str]] = set()
    meses_rotulados: set[str] = set()
    for mes in meses:
        for vencimento in datas:
            distancia = vencimento.x - mes.x
            if not (largura * 0.12 < distancia and abs(mes.y - vencimento.y) < 2 * mes.altura):
                continue
            for total in totais:
                if not mes.x + distancia * 0.18 < total.x < vencimento.x - distancia * 0.12:
                    continue
                # As três células seguem a mesma linha mesmo em fotos levemente inclinadas.
                y_linha = mes.y + (vencimento.y - mes.y) * (total.x - mes.x) / distancia
                if abs(total.y - y_linha) > max(total.altura, mes.altura) * 0.8:
                    continue
                colunas = set()
                for palavra, rotulo in rotulos:
                    if rotulo in rotulos_mes:
                        valor, coluna = mes, "mes"
                    elif rotulo in rotulos_total:
                        valor, coluna = total, "total"
                    else:
                        valor, coluna = vencimento, "vencimento"
                    if (
                        0 < valor.y - palavra.y < 4 * max(valor.altura, palavra.altura)
                        and abs(valor.x - palavra.x) < distancia * 0.20
                    ):
                        colunas.add(coluna)
                if len(colunas) >= 2 and "total" in colunas:
                    pares.add((mes.texto, total.texto))
                if "mes" in colunas and "vencimento" in colunas:
                    meses_rotulados.add(mes.texto)

    campos: dict[str, str] = {}
    if len(pares) == 1:
        campos["mes_referencia"], campos["total"] = pares.pop()
    elif not pares and len(meses_rotulados) == 1:
        campos["mes_referencia"] = meses_rotulados.pop()

    # A marca vem sobre o nome da distribuidora. Uma cidade no endereço fica fora da caixa.
    for marca in palavras:
        if marca.y > altura * 0.25 or _rotulo(marca.texto) != "neoenergia":
            continue
        if any(
            _rotulo(p.texto) == "brasilia"
            and 0 < p.y - marca.y <= 2.5 * max(marca.altura, p.altura)
            and abs(marca.x - p.x) <= 3 * marca.altura
            for p in palavras
        ):
            campos["distribuidora"] = "Neoenergia Brasília"
            break
    return transcricao, campos
