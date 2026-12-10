"""Confere os agentes e o corpus normativo na API em execução no contêiner."""

import base64
import json
import os
from argparse import ArgumentParser
from io import BytesIO
from pathlib import Path
from typing import Any, cast
from urllib.request import Request, urlopen

BASE = os.getenv("FA_API_BASE_URL", "http://127.0.0.1:8000")
RAIZ = Path(__file__).resolve().parents[1]
PDF_DEMO = RAIZ / "docs/assets/demo-s5/fatura-sintetica-demo.pdf"


def enviar(caminho: str, dados: dict[str, Any], timeout: int = 30) -> dict[str, Any]:
    req = Request(
        BASE + caminho,
        data=json.dumps(dados).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urlopen(req, timeout=timeout) as resposta:
        assert resposta.status == 200, f"{caminho}: HTTP {resposta.status}"
        assert resposta.headers.get("X-Request-ID"), f"{caminho}: faltou X-Request-ID"
        return cast(dict[str, Any], json.load(resposta))


def conferir_ocr() -> None:
    from PIL import Image
    from reportlab.pdfgen.canvas import Canvas

    foto = RAIZ / "dados/benchmark/sinteticas/fotos/foto-01.jpg"
    # PDF sem camada de texto, para percorrer também a rasterização no contêiner.
    pdf = BytesIO()
    with Image.open(foto) as imagem:
        imagem.convert("RGB").save(pdf, format="PDF", resolution=150)
    # Capa sem dados e fatura na segunda página; o rodapé do scanner é texto selecionável.
    hibrido = BytesIO()
    with Image.open(foto) as imagem:
        largura, altura = imagem.size
    canvas = Canvas(hibrido, pagesize=(largura, altura + 36))
    canvas.drawString(20, 15, "Capa de digitalização")
    canvas.showPage()
    canvas.drawImage(str(foto), 0, 36, width=largura, height=altura)
    canvas.drawString(20, 15, "Documento digitalizado")
    canvas.save()
    for rota, campo, arquivo in (
        ("/extrair-foto", "imagem_base64", foto.read_bytes()),
        ("/extrair", "pdf_base64", pdf.getvalue()),
        ("/extrair", "pdf_base64", hibrido.getvalue()),
    ):
        leitura = enviar(rota, {campo: base64.b64encode(arquivo).decode()}, timeout=300)
        fatura = leitura["fatura"]
        assert fatura is not None, f"{rota}: leitura incompleta ({leitura['motivo']})"
        assert fatura["mes_referencia"] == "2026-03-01" and float(fatura["total"]) == 83.40
        assert float(fatura["consumo_kwh"]) == 84
        analise_ocr = enviar("/analisar", fatura)
        assert analise_ocr["agentes"] == "concluido" and analise_ocr["achados"]
        print(f"Smoke OCR: {rota} leu a fatura sintética e /analisar gerou os cartões.")


def conferir_api() -> None:
    analise = enviar(
        "/analisar",
        {
            "distribuidora": "Distribuidora Sintética",
            "mes_referencia": "2026-03-01",
            "leitura_anterior": "100",
            "leitura_atual": "150",
            "consumo_kwh": "40",
            "itens": [{"descricao": "Energia", "valor": "40"}],
            "total": "40",
        },
    )
    assert analise["aviso"] is None, f"Agentes indisponíveis: {analise['aviso']}"
    assert any(achado["nivel"] == "C" and achado["citacoes"] for achado in analise["achados"]), (
        "Faltou explicação de nível C com citação"
    )

    pergunta = enviar(
        "/perguntar",
        {
            "pergunta": "Posso ser cobrado pela média quando não conseguem ler o medidor?",
            "data_referencia": "2026-03-01",
            "persona": "celina",
        },
    )
    assert pergunta["citacoes"], "Resposta regulatória sem citação"
    combinada = enviar(
        "/perguntar",
        {
            "pergunta": "O consumo informado confere com as leituras?",
            "persona": "marcia",
            "fatura": {
                "distribuidora": "Distribuidora Sintética",
                "mes_referencia": "2026-03-01",
                "leitura_anterior": "100",
                "leitura_atual": "150",
                "consumo_kwh": "50",
                "itens": [{"descricao": "Energia", "valor": "40"}],
                "total": "40",
            },
        },
    )
    assert combinada["modo"] == "fatura" and combinada["achados_motor"], "Pergunta combinada falhou"
    extraido = enviar("/extrair", {"pdf_base64": base64.b64encode(PDF_DEMO.read_bytes()).decode()})
    assert extraido["fatura"] is not None and extraido["motivo"] is None, (
        f"Extração do PDF falhou: {extraido['motivo']}"
    )
    print("Smoke da API: PDF extraído para confirmação.")
    print("Smoke da API: análise de nível C e pergunta com citações aprovadas.")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--ocr", action="store_true", help="Exercita foto e PDF com Tesseract.")
    args = parser.parse_args()
    conferir_api()
    if args.ocr:
        conferir_ocr()
