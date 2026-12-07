"""Exercita a entrada, a prontidão e a conversão do OCR em campos para confirmação."""

import base64
import shutil
import subprocess
from io import BytesIO
from typing import Any

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from pypdf import PdfWriter

import fa_api.documentos as documentos
import fa_api.main as api_main
from fa_extracao import VlmIndisponivel

_TEXTO = """
NEOENERGIA DISTRIBUIÇÃO BRASÍLIA S.A.
CLASSIFICAÇÃO B1 RESIDENCIAL
REF: MÊÉS/ANO 03/2026
LEITURA ANTERIOR (kWh) 65.200
LEITURA ATUAL (kWh) 65.284
CONSUMO (kWh) 84
BANDEIRA TARIFÁRIA Vermelha 1
ALÍQUOTA DO ICMS (Yo) 20,00
DESCRIÇÃO QTD (kWh) TARIFA VALOR (R$)
Consumo de energia 84 0,80000 67,20
Adicional de bandeira 84 0,05000 4,20
Contribuição municipal (sintética) 12,00
CPF 111.222.333-44
TOTAL A PAGAR (R$) 83,40
"""


def _imagem() -> bytes:
    arquivo = BytesIO()
    with Image.new("RGB", (8, 8), "white") as imagem:
        imagem.save(arquivo, "PNG")
    return arquivo.getvalue()


def test_releitura_local_complementa_sem_substituir_campos(
    configurar: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    arquivo = BytesIO()
    with Image.new("L", (600, 1000), "white") as imagem:
        imagem.save(arquivo, "PNG")

    textos = iter(
        (
            "TOTAL A PAGAR (R$) 83,40",
            """NEOENERGIA DISTRIBUIÇÃO. BRASÍLIA S.A.
        CLASSIFICAÇÃO:
        B1 RESIDENCIAL
        REF: MÊS/ANO TOTAL A PAGAR R$ VENCIMENTO
        03/2026 84,40 20/03/2026
        Consumo-TUSD kWh 84,00 0,69001
        Consumo-TE kWh 84,00 0,29901
        Cobrança | ICMS 80,00 20,00 16,00
        Acrés. Band. Amarela 4,20
        Bandeira tarifária Verde
        """,
        )
    )
    imagens: list[tuple[int, int]] = []
    modos: list[str] = []
    prazos: list[float] = []

    def executar(comando: list[str], **opcoes: Any) -> subprocess.CompletedProcess[bytes]:
        modos.append(comando[-1])
        with Image.open(BytesIO(opcoes["input"])) as imagem:
            imagens.append(imagem.size)
        prazos.append(opcoes["timeout"])
        return subprocess.CompletedProcess(comando, 0, stdout=next(textos).encode())

    monkeypatch.setattr(subprocess, "run", executar)
    campos = documentos.ExtratorTesseract(15).extrair(arquivo.getvalue())
    assert imagens == [(600, 1000), (960, 1600)]
    assert modos == ["6", "11"]
    assert 0 < prazos[1] <= prazos[0] <= 15
    assert campos["distribuidora"] == "Neoenergia Brasília"
    assert campos["grupo_tarifario"] == "b1"
    assert campos["total"] == "83,40"
    assert campos["mes_referencia"] == "03/2026"
    assert campos["consumo_kwh"] == "84,00"
    assert campos["aliquota_icms"] == "20,00"
    assert campos["bandeira"] == "Amarela"


@pytest.fixture()
def configurar(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(api_main, "LEITOR_IMAGEM", "tesseract")
    monkeypatch.setattr(api_main, "OCR_PDF", True)
    monkeypatch.setattr(api_main, "VISAO_OBRIGATORIA", True)
    monkeypatch.setattr(documentos, "_executavel_tesseract", lambda: "/bin/tesseract")
    localizar = shutil.which
    monkeypatch.setattr(
        shutil,
        "which",
        lambda comando: "/bin/pdftoppm" if comando == "pdftoppm" else localizar(comando),
    )


def _configurar_leitura(monkeypatch: pytest.MonkeyPatch, texto: str) -> None:
    def executar(*args: object, **kw: object) -> subprocess.CompletedProcess[bytes]:
        comando = args[0]
        if comando == ["/bin/tesseract", "--list-langs"]:
            return subprocess.CompletedProcess(comando, 0, stdout=b"eng\nosd\npor\n")
        assert comando == ["/bin/tesseract", "stdin", "stdout", "-l", "por", "--psm", "6"]
        assert isinstance(kw["env"], dict) and kw["env"]["OMP_THREAD_LIMIT"] == "1"
        assert isinstance(kw["input"], bytes) and kw["input"].startswith(b"\x89PNG")
        return subprocess.CompletedProcess(comando, 0, stdout=texto.encode())

    monkeypatch.setattr(subprocess, "run", executar)


def test_perfil_ocr_ler_foto_e_pdf_digitalizado(
    configurar: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    _configurar_leitura(monkeypatch, _TEXTO)
    monkeypatch.setattr(api_main, "primeira_pagina", lambda _dados, _prazo: _imagem())
    cliente = TestClient(api_main.app)
    prontidao = cliente.get("/ready")
    assert prontidao.status_code == 200
    assert prontidao.json()["capacidades"]["foto"] is True
    assert prontidao.json()["capacidades"]["pdf_digitalizado"] is True

    pdf = BytesIO()
    gravador = PdfWriter()
    gravador.add_blank_page(width=200, height=300)
    gravador.write(pdf)
    for rota, campo, dados in (
        ("/extrair-foto", "imagem_base64", _imagem()),
        ("/extrair", "pdf_base64", pdf.getvalue()),
    ):
        resposta = cliente.post(rota, json={campo: base64.b64encode(dados).decode()})
        assert resposta.status_code == 200 and resposta.headers["cache-control"] == "no-store"
        assert "111.222.333-44" not in resposta.text
        fatura = resposta.json()["fatura"]
        assert fatura["total"] == "83.40"
        assert fatura["mes_referencia"] == "2026-03-01"
        assert fatura["consumo_kwh"] == "84"
        assert fatura["aliquota_icms"] == "0.20"
        assert fatura["bandeira"] == "Vermelha 1"
        assert len(fatura["itens"]) == 3
        assert fatura["itens"][0]["tarifa_sem_tributos"] is None


def test_ocr_parcial_nao_completa_total_ausente(
    configurar: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    _configurar_leitura(monkeypatch, _TEXTO.split("TOTAL A PAGAR")[0])
    resposta = TestClient(api_main.app).post(
        "/extrair-foto", json={"imagem_base64": base64.b64encode(_imagem()).decode()}
    )
    assert resposta.status_code == 200
    corpo = resposta.json()
    assert corpo["motivo"] == "campos_pendentes"
    assert "total" in corpo["pendentes"]
    assert corpo["candidata"]["consumo_kwh"] == "84"
    assert corpo["candidata"]["total"] is None


def test_ocr_sem_tesseract_sinaliza_indisponibilidade(
    configurar: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    def indisponivel() -> str:
        raise VlmIndisponivel("Leitor OCR indisponível.")

    monkeypatch.setattr(documentos, "_executavel_tesseract", indisponivel)
    cliente = TestClient(api_main.app)
    assert cliente.get("/ready").status_code == 503
    resposta = cliente.post(
        "/extrair-foto", json={"imagem_base64": base64.b64encode(_imagem()).decode()}
    )
    assert resposta.status_code == 503 and resposta.headers["cache-control"] == "no-store"


def test_scan_com_grupo_ilegivel_preserva_medidores_tributos_e_cobrancas(
    configurar: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    _configurar_leitura(
        monkeypatch,
        """
        NEOENERGIA DISTRIBUIÇÃO BRASÍLIA S.A.
        CLASSIFICAÇÃO: Bt RESIDENCIAL
        REF:MÉS/ANO
        06/2026
        TOTAL A PAGAR R$
        130,40
        ICMS 119,40 12,00 14,33
        0000000000 Energia Ativa Único 1.000,00 1.120,00 1,00000 120,00
        0000000000 Energia Ativa Único 1.000,00 1.000,00 1,00000 0,00
        Consumo-TUSD kWh 120,00 0,50000000 60,00 2,50 60,00 12,00 7,20 0,42000000
        """,
    )
    resposta = TestClient(api_main.app).post(
        "/extrair-foto", json={"imagem_base64": base64.b64encode(_imagem()).decode()}
    )
    corpo = resposta.json()
    assert corpo["fatura"] is None
    assert corpo["pendentes"] == ["grupo_tarifario"]
    candidata = corpo["candidata"]
    assert candidata["total"] == "130,40"
    assert candidata["consumo_kwh"] == "120,00"
    assert candidata["base_icms"] == "119,40"
    assert candidata["valor_icms"] == "14,33"
    assert len(candidata["medidores"]) == 2
    assert candidata["itens"][0]["tarifa_sem_tributos"] == "0,42000000"


def test_timeout_do_tesseract_vira_504_sem_texto_do_subprocesso(
    configurar: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    def demorou(*_args: object, **_kwargs: object) -> None:
        raise subprocess.TimeoutExpired("tesseract", 0.1, output=b"DADO-PESSOAL")

    monkeypatch.setattr(subprocess, "run", demorou)
    resposta = TestClient(api_main.app).post(
        "/extrair-foto", json={"imagem_base64": base64.b64encode(_imagem()).decode()}
    )
    assert resposta.status_code == 504
    assert resposta.headers["cache-control"] == "no-store"
    assert "DADO-PESSOAL" not in resposta.text


def test_ocr_leve_rejeita_foto_acima_de_12_megapixels_antes_de_decodificar(
    configurar: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    imagem = BytesIO()
    with Image.new("L", (4_000, 3_100), "white") as grande:
        grande.save(imagem, "PNG")

    def nao_decodificar(*_args: object, **_kwargs: object) -> None:
        pytest.fail("A foto excede o limite de pixels antes da decodificação.")

    monkeypatch.setattr("PIL.PngImagePlugin.PngImageFile.load", nao_decodificar)
    resposta = TestClient(api_main.app).post(
        "/extrair-foto", json={"imagem_base64": base64.b64encode(imagem.getvalue()).decode()}
    )
    assert resposta.status_code == 200
    assert resposta.json()["motivo"] == "imagem_invalida"
