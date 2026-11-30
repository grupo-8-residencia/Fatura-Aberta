"""Leitura do texto de um PDF de fatura."""

import logging
from io import BytesIO
from pathlib import Path

from pypdf import PdfReader
from pypdf.errors import PyPdfError

from fa_extracao.erros import ErroExtracao

# PRIVACIDADE: ao contornar um defeito do arquivo, o pypdf registra avisos com cerca de 80 bytes
# crus do PDF, que podem conter nome e endereço (metadados `/Author` ou texto sem compressão).
# Os avisos saem pelos loggers `pypdf.*`; silenciar o pai `pypdf` cobre todos. Fica num nível
# acima de CRITICAL porque mensagens de erro do pypdf também podem repetir trechos do arquivo.
logging.getLogger("pypdf").setLevel(logging.CRITICAL + 1)


def extrair_texto(origem: Path | bytes) -> str:
    """Devolve o texto de todas as páginas do PDF, em ordem de leitura.

    O texto ainda contém dados pessoais: quem chama deve passá-lo direto ao parser e nunca
    registrá-lo em log nem gravá-lo em disco.
    """
    dados = origem if isinstance(origem, bytes) else origem.read_bytes()
    try:
        leitor = PdfReader(BytesIO(dados))
        return "\n".join(pagina.extract_text() for pagina in leitor.pages)
    except (
        PyPdfError,
        ValueError,
        KeyError,
        TypeError,
        IndexError,
        OSError,
        NotImplementedError,
    ) as erro:
        # NotImplementedError: o pypdf não implementa alguns filtros (ex.: ASCII85 corrompido).
        raise ErroExtracao("PDF ilegível ou corrompido.") from erro
