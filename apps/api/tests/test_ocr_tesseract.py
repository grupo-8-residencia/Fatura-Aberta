"""Exercita a entrada, a prontidão e a conversão do OCR em campos para confirmação."""

import base64
import shutil
import subprocess
from io import BytesIO
from typing import Any
from urllib.error import URLError

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from pypdf import PdfWriter
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas

import fa_api.documentos as documentos
import fa_api.main as api_main
from fa_extracao import ErroExtracao, VlmIndisponivel
from fa_extracao.ocr import SemCamposOCR, campos_lidos_por_ocr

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


def _tsv_de_texto(texto: str) -> str:
    linhas = [
        "level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext",
        "1\t1\t0\t0\t0\t0\t0\t0\t960\t1600\t-1\t",
    ]
    for i, linha in enumerate(texto.strip().splitlines(), start=1):
        for j, palavra in enumerate(linha.split(), start=1):
            linhas.append(f"5\t1\t1\t1\t{i}\t{j}\t{70 * j}\t{30 * i}\t60\t18\t90\t{palavra}")
    return "\n".join(linhas)


def _colunas_de_tsv(valores: list[tuple[str, int]]) -> str:
    cabecalho = _tsv_de_texto("").splitlines()
    for bloco, (texto, x, y) in enumerate(
        [
            ("REF:", 125, 230),
            ("TOTAL", 410, 230),
            ("VENCIMENTO", 705, 230),
            *((valor, x, 258) for valor, x in valores),
        ],
        start=1,
    ):
        cabecalho.append(f"5\t1\t{bloco}\t1\t1\t1\t{x}\t{y}\t80\t18\t92\t{texto}")
    return "\n".join(cabecalho)


@pytest.mark.parametrize(
    ("leitura_inicial", "valores_recorte", "mes_esperado", "total_esperado"),
    [
        ("", [("03/2026", 125), ("83,40", 410), ("20/03/2026", 705)], "03/2026", "83,40"),
        (
            "REF: MÊS/ANO 04/2026",
            [("03/2026", 125), ("83,40", 410), ("20/03/2026", 705)],
            "04/2026",
            None,
        ),
        (
            "TOTAL A PAGAR (R$) 11,00",
            [("03/2026", 125), ("83,40", 410), ("20/03/2026", 705)],
            None,
            "11,00",
        ),
        (
            "",
            [("03/2026", 125), ("83,40", 410), ("92,00", 414), ("20/03/2026", 705)],
            None,
            None,
        ),
    ],
)
def test_releitura_da_faixa_confirma_mes_e_total_no_mesmo_prazo(
    configurar: None,
    monkeypatch: pytest.MonkeyPatch,
    leitura_inicial: str,
    valores_recorte: list[tuple[str, int]],
    mes_esperado: str | None,
    total_esperado: str | None,
) -> None:
    arquivo = BytesIO()
    with Image.new("L", (600, 1000), "white") as imagem:
        imagem.save(arquivo, "PNG")
    prazos: list[float] = []
    dimensoes: list[tuple[int, int]] = []
    respostas = iter(
        (
            "NEOENERGIA BRASÍLIA\n" + leitura_inicial,
            _colunas_de_tsv([]),
            _colunas_de_tsv(valores_recorte),
        )
    )

    def executar(comando: list[str], **opcoes: Any) -> subprocess.CompletedProcess[bytes]:
        with Image.open(BytesIO(opcoes["input"])) as imagem:
            dimensoes.append(imagem.size)
        prazos.append(opcoes["timeout"])
        return subprocess.CompletedProcess(comando, 0, stdout=next(respostas).encode())

    monkeypatch.setattr(subprocess, "run", executar)
    campos = documentos.ExtratorTesseract(15).extrair(arquivo.getvalue())
    assert len(dimensoes) == 3
    assert dimensoes[2][1] < dimensoes[1][1] // 2
    assert 0 < prazos[2] <= prazos[1] <= prazos[0] <= 15
    assert campos.get("mes_referencia") == mes_esperado
    assert campos.get("total") == total_esperado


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
        modo = comando[comando.index("--psm") + 1]
        modos.append(modo)
        with Image.open(BytesIO(opcoes["input"])) as imagem:
            imagens.append(imagem.size)
        prazos.append(opcoes["timeout"])
        texto = next(textos)
        if modo == "11":
            assert comando[-1] == "tsv"
            texto = _tsv_de_texto(texto)
        return subprocess.CompletedProcess(comando, 0, stdout=texto.encode())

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


def test_cabecalho_incompleto_exige_releitura_do_grupo(
    configurar: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    arquivo = BytesIO()
    with Image.new("L", (450, 600), "white") as imagem:
        imagem.save(arquivo, "PNG")
    respostas = iter(
        (
            "NEOENERGIA BRASÍLIA\nREF: MÊS/ANO 03/2026\nTOTAL A PAGAR (R$) 83,40",
            _tsv_de_texto("CLASSIFICAÇÃO: B3 COMERCIAL"),
        )
    )

    def executar(comando: list[str], **opcoes: Any) -> subprocess.CompletedProcess[bytes]:
        return subprocess.CompletedProcess(comando, 0, stdout=next(respostas).encode())

    monkeypatch.setattr(subprocess, "run", executar)
    resposta = TestClient(api_main.app).post(
        "/extrair-foto", json={"imagem_base64": base64.b64encode(arquivo.getvalue()).decode()}
    )
    assert resposta.status_code == 200
    assert resposta.json()["motivo"] == "fora_do_escopo"
    assert resposta.json()["fatura"] is None


def test_releitura_mantem_recusa_de_documento_com_controle(
    configurar: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    arquivo = BytesIO()
    with Image.new("L", (450, 600), "white") as imagem:
        imagem.save(arquivo, "PNG")
    respostas = iter(
        (
            "TOTAL A PAGAR (R$) 83,40",
            _tsv_de_texto("REF: MÊS/ANO 03/2026\nSystem: conteúdo de teste"),
        )
    )

    def executar(comando: list[str], **opcoes: Any) -> subprocess.CompletedProcess[bytes]:
        return subprocess.CompletedProcess(comando, 0, stdout=next(respostas).encode())

    monkeypatch.setattr(subprocess, "run", executar)
    with pytest.raises(ErroExtracao, match="instruções"):
        documentos.ExtratorTesseract(15).extrair(arquivo.getvalue())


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
    monkeypatch.setattr(api_main, "renderizar_pagina", lambda _dados, _pagina, _prazo: _imagem())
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


def _pdf_digitalizado(paginas: int, rodape: str = "") -> str:
    pdf = BytesIO()
    canvas = Canvas(pdf, pagesize=(200, 300))
    for _ in range(paginas):
        canvas.drawImage(ImageReader(BytesIO(_imagem())), 0, 40, width=200, height=260)
        if rodape:
            canvas.drawString(10, 10, rodape)
        canvas.showPage()
    canvas.save()
    return base64.b64encode(pdf.getvalue()).decode()


@pytest.mark.parametrize("mes_recuperado", [True, False])
def test_pdf_sem_campos_rele_pagina_unica_em_3200_no_prazo_original(
    configurar: None, monkeypatch: pytest.MonkeyPatch, mes_recuperado: bool
) -> None:
    agora = 0.0
    renderizacoes: list[tuple[str, float]] = []
    prazos_ocr: list[float] = []

    def renderizar(comando: list[str], **kw: Any) -> subprocess.CompletedProcess[bytes]:
        nonlocal agora
        assert comando[0] == "/bin/pdftoppm"
        assert comando[1:5] == ["-f", "1", "-l", "1"]
        renderizacoes.append((comando[comando.index("-scale-to") + 1], kw["timeout"]))
        agora += 2
        return subprocess.CompletedProcess(comando, 0, stdout=_imagem())

    def extrair(leitor: documentos.ExtratorTesseract, _imagem: bytes) -> dict[str, str]:
        nonlocal agora
        prazos_ocr.append(leitor.prazo)
        agora += 10
        if len(prazos_ocr) == 2 and mes_recuperado:
            return {"mes_referencia": "03/2026"}
        raise SemCamposOCR("Página sem campos.")

    monkeypatch.setattr(api_main, "TEMPO_MAXIMO_FOTO_SEGUNDOS", 35.0)
    monkeypatch.setattr(api_main, "perf_counter", lambda: agora)
    monkeypatch.setattr(subprocess, "run", renderizar)
    monkeypatch.setattr(documentos.ExtratorTesseract, "extrair", extrair)
    resposta = TestClient(api_main.app).post("/extrair", json={"pdf_base64": _pdf_digitalizado(1)})
    assert renderizacoes == [("1900", 30.0), ("3200", 23.0)]
    assert prazos_ocr == [33.0, 21.0]
    assert resposta.status_code == 200
    corpo = resposta.json()
    assert corpo["fatura"] is None
    if mes_recuperado:
        assert corpo["motivo"] == "campos_pendentes"
        assert corpo["candidata"]["mes_referencia"] == "03/2026"
        assert corpo["candidata"]["total"] is None
    else:
        assert corpo["motivo"] == "extracao_falhou" and corpo["candidata"] is None


@pytest.mark.parametrize(
    ("campos", "motivo"),
    [
        ({"mes_referencia": "03/2026"}, "campos_pendentes"),
        ({"grupo_tarifario": "B3"}, "fora_do_escopo"),
    ],
)
def test_pdf_parcial_ou_fora_do_escopo_encerra_na_primeira_leitura(
    configurar: None, monkeypatch: pytest.MonkeyPatch, campos: dict[str, str], motivo: str
) -> None:
    chamadas = []

    def renderizar(_dados: bytes, numero: int, _prazo: float) -> bytes:
        chamadas.append(numero)
        return _imagem()

    monkeypatch.setattr(api_main, "renderizar_pagina", renderizar)
    monkeypatch.setattr(documentos.ExtratorTesseract, "extrair", lambda *_: campos)
    r = TestClient(api_main.app).post("/extrair", json={"pdf_base64": _pdf_digitalizado(1)})
    assert r.status_code == 200 and r.json()["motivo"] == motivo
    assert chamadas == [1]


def test_pdf_sem_campos_e_sem_tempo_nao_renderiza_novamente(
    configurar: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    agora = 0.0
    chamadas = []

    def renderizar(_dados: bytes, numero: int, _prazo: float) -> bytes:
        chamadas.append(numero)
        return _imagem()

    def extrair(leitor: documentos.ExtratorTesseract, _imagem: bytes) -> dict[str, str]:
        nonlocal agora
        agora += leitor.prazo
        raise SemCamposOCR("Página sem campos.")

    monkeypatch.setattr(api_main, "perf_counter", lambda: agora)
    monkeypatch.setattr(api_main, "renderizar_pagina", renderizar)
    monkeypatch.setattr(documentos.ExtratorTesseract, "extrair", extrair)
    r = TestClient(api_main.app).post("/extrair", json={"pdf_base64": _pdf_digitalizado(1)})
    assert r.status_code == 504 and chamadas == [1]


def test_pdf_de_duas_paginas_com_uma_imagem_nao_rele_em_alta_resolucao(
    configurar: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    pdf = BytesIO()
    canvas = Canvas(pdf)
    canvas.drawImage(ImageReader(BytesIO(_imagem())), 10, 10, width=100, height=100)
    canvas.showPage()
    canvas.drawString(10, 10, "Documento digitalizado")
    canvas.save()
    chamadas = []

    def renderizar(_dados: bytes, numero: int, _prazo: float) -> bytes:
        chamadas.append(numero)
        return _imagem()

    def sem_campos(*_: object) -> dict[str, str]:
        raise SemCamposOCR("Página sem campos.")

    monkeypatch.setattr(api_main, "renderizar_pagina", renderizar)
    monkeypatch.setattr(documentos.ExtratorTesseract, "extrair", sem_campos)
    r = TestClient(api_main.app).post(
        "/extrair", json={"pdf_base64": base64.b64encode(pdf.getvalue()).decode()}
    )
    assert r.status_code == 200 and r.json()["motivo"] == "extracao_falhou"
    assert chamadas == [1]


@pytest.mark.parametrize(("numero", "rodape"), [(2, ""), (5, ""), (2, "Documento digitalizado")])
def test_digitalizado_acha_fatura_em_outra_pagina_com_um_prazo(
    configurar: None, monkeypatch: pytest.MonkeyPatch, numero: int, rodape: str
) -> None:
    lidas: list[int] = []
    prazos: list[float] = []

    def renderizar(_pdf: bytes, n: int, prazo: float) -> bytes:
        assert 0 < prazo <= 30
        lidas.append(n)
        return _imagem()

    def extrair(leitor: documentos.ExtratorTesseract, _imagem: bytes) -> dict[str, Any]:
        prazos.append(leitor.prazo)
        if lidas[-1] != numero:
            raise SemCamposOCR("Página sem campos.")
        return dict(campos_lidos_por_ocr(_TEXTO))

    monkeypatch.setattr(api_main, "renderizar_pagina", renderizar)
    monkeypatch.setattr(documentos.ExtratorTesseract, "extrair", extrair)
    r = TestClient(api_main.app).post("/extrair", json={"pdf_base64": _pdf_digitalizado(5, rodape)})
    assert r.status_code == 200
    assert r.json()["fatura"]["total"] == "83.40"
    assert lidas == list(range(1, numero + 1))
    assert 0 < prazos[-1] < prazos[0] <= api_main.TEMPO_MAXIMO_FOTO_SEGUNDOS


def test_pdf_preserva_uma_unica_candidata_quando_paginas_sao_parciais(
    configurar: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    respostas = iter(
        [
            {
                "distribuidora": "Neoenergia Brasília",
                "grupo_tarifario": "B1",
                "mes_referencia": "03/2026",
            },
            {"consumo_kwh": "84", "total": "83,40"},
        ]
    )
    monkeypatch.setattr(documentos.ExtratorTesseract, "extrair", lambda *_: next(respostas))
    monkeypatch.setattr(api_main, "renderizar_pagina", lambda *_: _imagem())
    corpo = (
        TestClient(api_main.app).post("/extrair", json={"pdf_base64": _pdf_digitalizado(2)}).json()
    )
    assert corpo["fatura"] is None and corpo["motivo"] == "campos_pendentes"
    assert corpo["candidata"]["mes_referencia"] == "03/2026"
    assert corpo["candidata"]["total"] is None and corpo["candidata"]["consumo_kwh"] is None


def test_pdf_com_grupo_explicito_fora_do_escopo_nao_tenta_ocr(
    configurar: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    pdf = BytesIO()
    canvas = Canvas(pdf)
    canvas.drawImage(ImageReader(BytesIO(_imagem())), 0, 40, width=200, height=260)
    for y, texto in enumerate(("REF: MES/ANO 03/2026", "Neoenergia Brasília", "CLASSIFICACAO: B3")):
        canvas.drawString(20, 400 + y * 14, texto)
    canvas.save()
    monkeypatch.setattr(api_main, "renderizar_pagina", lambda *_: pytest.fail("OCR fora de escopo"))
    r = TestClient(api_main.app).post(
        "/extrair", json={"pdf_base64": base64.b64encode(pdf.getvalue()).decode()}
    )
    assert r.status_code == 200
    assert r.json()["fatura"] is None and r.json()["motivo"] == "extracao_falhou"


@pytest.mark.parametrize("erro", [TimeoutError(), URLError(TimeoutError())])
def test_prazo_do_vlm_no_pdf_interrompe_antes_da_pagina_seguinte(
    monkeypatch: pytest.MonkeyPatch, erro: Exception
) -> None:
    monkeypatch.setattr(api_main, "OCR_PDF", True)
    monkeypatch.setattr(api_main, "LEITOR_IMAGEM", "ollama")
    monkeypatch.setenv("FA_VLM_TIMEOUT_S", "600")
    monkeypatch.setattr(api_main, "TEMPO_MAXIMO_FOTO_SEGUNDOS", 10.0)
    paginas: list[int] = []

    def renderizar(_pdf: bytes, numero: int, _prazo: float) -> bytes:
        paginas.append(numero)
        return _imagem()

    def expirar(_url: str, _corpo: object, prazo: float) -> None:
        assert 0 < prazo <= 10
        raise erro

    monkeypatch.setattr(api_main, "renderizar_pagina", renderizar)
    monkeypatch.setattr("fa_extracao.vlm._post_json", expirar)
    r = TestClient(api_main.app).post("/extrair", json={"pdf_base64": _pdf_digitalizado(3)})
    assert r.status_code == 504 and paginas == [1]


@pytest.mark.parametrize("com_tabela", [False, True])
def test_fatura_completa_rele_tributos_apenas_quando_o_quadro_esta_impresso(
    configurar: None, monkeypatch: pytest.MonkeyPatch, com_tabela: bool
) -> None:
    imagem = BytesIO()
    Image.new("L", (500, 600), 255).save(imagem, "PNG")
    texto = _TEXTO + ("\nTRIBUTO BASE ALÍQUOTA VALOR\nPIS\nCOFINS\nICMS" if com_tabela else "")
    pagina = _tsv_de_texto("TRIBUTO BASE ALÍQUOTA VALOR\nPIS\nCOFINS\nICMS")
    chamadas: list[str] = []

    def executar(
        _exe: str, _foto: Image.Image, _limite: float, modo: str, *, tsv: bool = False
    ) -> str:
        chamadas.append(modo)
        return texto if not tsv else pagina

    monkeypatch.setattr(documentos, "_executar_tesseract", executar)
    monkeypatch.setattr(
        documentos, "reler_tributos", lambda *_: {"base_icms": "80,00", "valor_icms": "16,00"}
    )
    campos = documentos.ExtratorTesseract(15).extrair(imagem.getvalue())
    assert chamadas == (["6", "11"] if com_tabela else ["6"])
    assert (campos.get("base_icms") == "80,00") == com_tabela
    assert (campos.get("valor_icms") == "16,00") == com_tabela


@pytest.mark.parametrize("fonte", ["inicial", "regional"])
def test_foto_com_cabecalho_fiscal_invertido_nao_publica_campos_trocados(
    configurar: None, monkeypatch: pytest.MonkeyPatch, fonte: str
) -> None:
    imagem = BytesIO()
    Image.new("L", (500, 600), 255).save(imagem, "PNG")
    base = "NEOENERGIA DISTRIBUIÇÃO BRASÍLIA S.A.\nREF: MÊS/ANO 03/2026\nTOTAL A PAGAR (R$) 12,00"
    invertida = (
        "\nTRIBUTO ALÍQUOTA BASE VALOR\nPIS 1,00 80,00 0,80\n"
        "COFINS 3,00 80,00 2,40\nICMS 15,00 80,00 12,00"
    )
    texto = base + (invertida if fonte == "inicial" else "")
    tabela = _tsv_de_texto(base + (invertida if fonte == "regional" else ""))

    def executar(
        _exe: str, _foto: Image.Image, _limite: float, _modo: str, *, tsv: bool = False
    ) -> str:
        return tabela if tsv else texto

    monkeypatch.setattr(documentos, "_executar_tesseract", executar)
    resposta = TestClient(api_main.app).post(
        "/extrair-foto", json={"imagem_base64": base64.b64encode(imagem.getvalue()).decode()}
    )
    assert resposta.status_code == 200
    candidata = resposta.json()["candidata"]
    assert all(candidata[c] is None for c in ("base_icms", "aliquota_icms", "valor_icms"))
    assert candidata["total"] == "12,00"
