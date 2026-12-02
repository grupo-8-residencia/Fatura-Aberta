"""Inspeciona imagens e rasteriza PDF digitalizado em memória."""

import os
import shutil
import subprocess  # noqa: S404
from collections.abc import Mapping
from io import BytesIO
from typing import Any

from PIL import Image, ImageOps

from fa_extracao import ErroExtracao, VlmIndisponivel, formato_da_imagem
from fa_extracao.ocr import campos_lidos_por_ocr

MAX_PIXELS = 40_000_000
MAX_PIXELS_TESSERACT = 12_000_000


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


def primeira_pagina(dados: bytes, prazo: float) -> bytes:
    """Renderiza a primeira página pelo Poppler, com resolução e tempo limitados."""
    executavel = shutil.which("pdftoppm")
    if executavel is None:
        raise VlmIndisponivel("Renderizador de PDF indisponível.")
    try:
        resultado = subprocess.run(  # noqa: S603
            [executavel, "-f", "1", "-l", "1", "-singlefile", "-scale-to", "1900", "-png", "-"],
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


class ExtratorTesseract:
    """Alternativa ao modelo de visão com OCR em português, sem rede ou arquivo intermediário."""

    def __init__(self, prazo: float) -> None:
        self.prazo = prazo

    def extrair(self, imagem: bytes) -> Mapping[str, Any]:
        executavel = _executavel_tesseract()
        with Image.open(BytesIO(imagem)) as original:
            original.draft("L", (1900, 1900))
            original.thumbnail((1900, 1900))
            ImageOps.exif_transpose(original, in_place=True)
            entrada = BytesIO()
            original.convert("L").save(entrada, "PNG")

        try:
            resultado = subprocess.run(  # noqa: S603
                [executavel, "stdin", "stdout", "-l", "por", "--psm", "6"],
                input=entrada.getvalue(),
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                env={**os.environ, "OMP_THREAD_LIMIT": "1"},
                check=True,
                timeout=self.prazo,
            )
        except subprocess.TimeoutExpired:
            raise TimeoutError("A leitura OCR excedeu o prazo.") from None
        except (OSError, subprocess.CalledProcessError):
            raise VlmIndisponivel("Leitor OCR indisponível.") from None
        return campos_lidos_por_ocr(resultado.stdout.decode("utf-8", errors="replace"))
