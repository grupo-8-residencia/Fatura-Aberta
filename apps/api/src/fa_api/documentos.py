"""Inspeciona imagens e rasteriza PDF digitalizado em memória."""

import shutil
import subprocess  # noqa: S404
from io import BytesIO

from PIL import Image

from fa_extracao import ErroExtracao, VlmIndisponivel, formato_da_imagem

MAX_PIXELS = 40_000_000


def validar_foto(dados: bytes) -> None:
    formato = formato_da_imagem(dados)
    try:
        with Image.open(BytesIO(dados), formats=[formato]) as imagem:
            largura, altura = imagem.size
            if largura * altura > MAX_PIXELS:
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
