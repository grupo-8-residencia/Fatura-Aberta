"""Inspeciona imagens e rasteriza PDF digitalizado em memória."""

import os
import shutil
import subprocess  # noqa: S404
import time
from collections.abc import Mapping
from io import BytesIO
from typing import Any

from PIL import Image, ImageChops, ImageFilter, ImageOps

from fa_api.celulas_ocr import reler_celulas
from fa_api.regioes_ocr import consumo_em_colunas, reler_classificacao
from fa_api.tabela_foto import consumo_confirmado_na_tabela
from fa_api.tributos_foto import CAMPOS_ICMS, ordem_fiscal_incompativel, reler_tributos
from fa_extracao import ErroExtracao, VlmIndisponivel, formato_da_imagem
from fa_extracao.ocr import SemCamposOCR, campos_lidos_por_ocr
from fa_extracao.posicao_ocr import faixa_do_cabecalho, ler_tsv

MAX_PIXELS = 40_000_000
MAX_PIXELS_TESSERACT = 12_000_000
_CAMPOS_PARA_ENCERRAR = {
    "distribuidora",
    "grupo_tarifario",
    "mes_referencia",
    "total",
    "consumo_kwh",
    "bandeira",
    "aliquota_icms",
    "itens",
}


def validar_foto(dados: bytes, *, max_pixels: int = MAX_PIXELS) -> None:
    formato = formato_da_imagem(dados)
    try:
        with Image.open(BytesIO(dados), formats=[formato]) as imagem:
            largura, altura = imagem.size
            if largura * altura > max_pixels:
                raise ErroExtracao(
                    "A imagem tem resolução muito alta. Reduza a foto e tente de novo."
                )
            if getattr(imagem, "n_frames", 1) > 1:
                raise ErroExtracao("Envie uma única foto da fatura.")
            imagem.load()
    except (OSError, SyntaxError, ValueError, Image.DecompressionBombError) as erro:
        raise ErroExtracao("O arquivo não contém uma imagem legível.") from erro


def renderizar_pagina(
    dados: bytes, numero: int, prazo: float, *, alta_resolucao: bool = False
) -> bytes:
    """Renderiza uma página pelo Poppler, com resolução e tempo limitados."""
    executavel = shutil.which("pdftoppm")
    if executavel is None:
        raise VlmIndisponivel("Renderizador de PDF indisponível.")
    try:
        resultado = subprocess.run(  # noqa: S603
            [
                executavel,
                "-f",
                str(numero),
                "-l",
                str(numero),
                "-singlefile",
                "-scale-to",
                "3200" if alta_resolucao else "1900",
                "-png",
                "-",
            ],
            input=dados,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            check=True,
            timeout=prazo,
        )
    except subprocess.TimeoutExpired as erro:
        raise TimeoutError("A renderização do PDF excedeu o prazo.") from erro
    except (OSError, subprocess.CalledProcessError) as erro:
        raise ErroExtracao("Não foi possível renderizar o PDF digitalizado.") from erro
    validar_foto(resultado.stdout)
    return resultado.stdout


def _executavel_tesseract() -> str:
    executavel = shutil.which("tesseract")
    if executavel is None:
        raise VlmIndisponivel("Leitor OCR indisponível.")
    return executavel


def tesseract_disponivel() -> bool:
    try:
        resultado = subprocess.run(  # noqa: S603
            [_executavel_tesseract(), "--list-langs"],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            check=True,
            timeout=2,
        )
    except (VlmIndisponivel, OSError, subprocess.SubprocessError):
        return False
    return b"por" in resultado.stdout.splitlines()


def _executar_tesseract(
    executavel: str, imagem: Image.Image, limite: float, modo: str, *, tsv: bool = False
) -> str:
    entrada = BytesIO()
    imagem.save(entrada, "PNG", **({"dpi": (300, 300)} if tsv else {}))
    restante = limite - time.monotonic()
    if restante <= 0:
        raise TimeoutError("A leitura OCR excedeu o prazo.")
    comando = [executavel, "stdin", "stdout", "-l", "por", "--psm", modo]
    if tsv:
        comando.append("tsv")
    try:
        resultado = subprocess.run(  # noqa: S603
            comando,
            input=entrada.getvalue(),
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            env={**os.environ, "OMP_THREAD_LIMIT": "1"},
            check=True,
            timeout=restante,
        )
    except subprocess.TimeoutExpired:
        raise TimeoutError("A leitura OCR excedeu o prazo.") from None
    except (OSError, subprocess.CalledProcessError):
        raise VlmIndisponivel("Leitor OCR indisponível.") from None
    return resultado.stdout.decode("utf-8", errors="replace")


def _campos_da_pagina(texto: str, cabecalho: dict[str, str]) -> dict[str, Any]:
    try:
        campos = dict(campos_lidos_por_ocr(texto))
    except SemCamposOCR:
        return cabecalho
    for campo, valor in cabecalho.items():
        if not campos.get(campo):
            campos[campo] = valor
    return campos


class ExtratorTesseract:
    """Alternativa ao modelo de visão com OCR em português, sem rede ou arquivo intermediário."""

    def __init__(self, prazo: float) -> None:
        self.prazo = prazo

    def extrair(self, imagem: bytes) -> Mapping[str, Any]:
        executavel = _executavel_tesseract()
        limite = time.monotonic() + self.prazo
        texto = self._ler_texto(executavel, imagem, limite)
        ordem_incompativel = ordem_fiscal_incompativel(texto)
        try:
            campos = dict(campos_lidos_por_ocr(texto))
        except SemCamposOCR:
            campos = {}
        if ordem_incompativel:
            for nome in CAMPOS_ICMS:
                campos.pop(nome, None)
        tabela_incompleta = (
            "cofins" in texto.casefold()
            and "icms" in texto.casefold()
            and not all(campos.get(c) for c in CAMPOS_ICMS)
        )
        if all(campos.get(campo) for campo in _CAMPOS_PARA_ENCERRAR) and not tabela_incompleta:
            return campos

        with Image.open(BytesIO(imagem)) as original:
            pode_reler = min(original.size) >= 320
        if pode_reler:
            try:
                self._complementar(executavel, imagem, limite, campos, ordem_incompativel)
            except SemCamposOCR:
                pass
            except (TimeoutError, VlmIndisponivel):
                if not campos:
                    raise
        if not campos:
            raise SemCamposOCR("Não foram identificados campos da fatura.")
        return campos

    def _ler_texto(self, executavel: str, imagem: bytes, limite: float) -> str:
        if time.monotonic() >= limite:
            raise TimeoutError("A leitura OCR excedeu o prazo.")
        with Image.open(BytesIO(imagem)) as original:
            original.draft("L", (1900, 1900))
            original.thumbnail((1900, 1900))
            ImageOps.exif_transpose(original, in_place=True)
            return _executar_tesseract(executavel, original.convert("L"), limite, "6")

    def _complementar(
        self,
        executavel: str,
        imagem: bytes,
        limite: float,
        campos: dict[str, Any],
        ordem_incompativel: bool,
    ) -> None:
        with Image.open(BytesIO(imagem)) as original:
            original.draft("L", (3200, 3200))
            original.thumbnail((3200, 3200))
            ImageOps.exif_transpose(original, in_place=True)
            foto = original.convert("L")
        cinza = foto.copy()
        cinza.thumbnail((2300, 2300))
        escala = min(1.6, 2300 / max(cinza.size))
        cinza = cinza.resize(
            tuple(max(1, round(e * escala)) for e in cinza.size), Image.Resampling.BICUBIC
        )
        fundo = cinza.filter(ImageFilter.BoxBlur(18))
        realce = ImageOps.autocontrast(ImageChops.subtract(cinza, fundo, offset=232), cutoff=1)
        tsv = _executar_tesseract(executavel, realce, limite, "11", tsv=True)
        del cinza, fundo, realce
        texto, cabecalho = ler_tsv(tsv)
        ordem_incompativel = ordem_incompativel or ordem_fiscal_incompativel(texto)
        for campo, valor in _campos_da_pagina(texto, cabecalho).items():
            fora_do_escopo = campo == "grupo_tarifario" and str(valor).lower() in {"b2", "b3", "b4"}
            if fora_do_escopo or campos.get(campo) in (None, "", []):
                campos[campo] = valor
        if ordem_incompativel:
            for nome in CAMPOS_ICMS:
                campos.pop(nome, None)

        if not campos.get("consumo_kwh"):
            consumo = consumo_em_colunas(tsv) or consumo_confirmado_na_tabela(tsv)
            if consumo:
                campos["consumo_kwh"] = consumo

        if not campos.get("grupo_tarifario"):
            grupo = reler_classificacao(
                foto,
                tsv,
                lambda recorte, modo: _executar_tesseract(executavel, recorte, limite, modo),
            )
            if grupo:
                campos["grupo_tarifario"] = grupo

        if not (campos.get("mes_referencia") and campos.get("total")):
            self._reler_cabecalho(executavel, foto, tsv, limite, campos)

        if ordem_incompativel:
            return
        campos.update(
            reler_tributos(
                foto,
                tsv,
                lambda recorte: _executar_tesseract(executavel, recorte, limite, "6", tsv=True),
                campos,
            )
        )

    def _reler_cabecalho(
        self, executavel: str, foto: Image.Image, tsv: str, limite: float, campos: dict[str, Any]
    ) -> None:
        mes_lido = campos.get("mes_referencia")
        faixa = faixa_do_cabecalho(tsv, mes_lido)
        if faixa is None:
            # Com uma única âncora, exige dois rótulos na releitura antes de usar suas células.
            confirmados = reler_celulas(
                foto,
                tsv,
                {"mes_referencia", "total"},
                lambda recorte, modo, tabular: _executar_tesseract(
                    executavel, recorte, limite, modo, tsv=tabular
                ),
            )
            self._completar_cabecalho(campos, confirmados)
            return
        x1, y1, x2, y2 = faixa
        recorte = foto.crop(
            (
                int(x1 * foto.width),
                int(y1 * foto.height),
                int(x2 * foto.width),
                int(y2 * foto.height),
            )
        )
        recorte.thumbnail((1500, 310))
        escala = min(2.2 if mes_lido else 2.5, 2700 / recorte.width)
        recorte = recorte.resize(
            tuple(max(1, int(e * escala)) for e in recorte.size), Image.Resampling.LANCZOS
        )
        trecho = _executar_tesseract(
            executavel,
            ImageOps.autocontrast(recorte, cutoff=1),
            limite,
            "11" if mes_lido else "6",
            tsv=True,
        )
        confirmados = _campos_da_pagina(*ler_tsv(trecho))
        self._completar_cabecalho(campos, confirmados)

    @staticmethod
    def _completar_cabecalho(campos: dict[str, Any], confirmados: Mapping[str, Any]) -> None:
        # As duas leituras precisam descrever o mesmo quadro da conta.
        if any(
            str(campos[campo]).lstrip("0").replace(".", "")
            != str(confirmados[campo]).lstrip("0").replace(".", "")
            for campo in ("mes_referencia", "total")
            if campos.get(campo) and confirmados.get(campo)
        ):
            return
        for campo in ("mes_referencia", "total"):
            if not campos.get(campo) and confirmados.get(campo):
                campos[campo] = confirmados[campo]
