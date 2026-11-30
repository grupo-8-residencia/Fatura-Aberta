"""Os avisos do pypdf repetem bytes crus do PDF e não podem chegar ao log."""

import logging
from io import BytesIO

import pytest
from reportlab.pdfgen import canvas

from fa_extracao.pdf import extrair_texto

NOME = "MARIA FICTICIA DA SILVA"  # dado pessoal FICTÍCIO


def _pdf_com_defeito_leve() -> bytes:
    """O pypdf contorna o defeito e lê o texto, mas avisa citando os bytes vizinhos (`/Author`)."""
    buffer = BytesIO()
    pagina = canvas.Canvas(buffer)
    pagina.setAuthor(NOME)
    pagina.drawString(50, 800, "Total a pagar: R$ 142,75")
    pagina.save()
    return buffer.getvalue().replace(b"/Type /Catalog", b"/Type /Catal}g", 1)


def test_loggers_do_pypdf_ficam_silenciados() -> None:
    for nome in ("pypdf", "pypdf._reader", "pypdf.generic._data_structures"):
        assert not logging.getLogger(nome).isEnabledFor(logging.CRITICAL)


def test_aviso_do_pypdf_nao_leva_dado_pessoal_ao_log(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.DEBUG):
        texto = extrair_texto(_pdf_com_defeito_leve())

    assert "142,75" in texto  # o PDF continua legível
    assert NOME not in caplog.text
