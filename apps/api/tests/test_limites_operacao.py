"""Contratos de entrada e prontidão exercitados sem serviços externos."""

import pytest
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient

import fa_api.main as api_main
from fa_api.limites import LimitesDeEntrada


def test_limite_de_bytes_antes_da_leitura_json() -> None:
    resposta = TestClient(api_main.app).post(
        "/analisar", content=b" " * (256 * 1024 + 1), headers={"content-type": "application/json"}
    )
    assert resposta.status_code == 413
    assert resposta.headers["cache-control"] == "no-store"
    assert resposta.headers["x-content-type-options"] == "nosniff"


@pytest.mark.parametrize("rota", ["/analisar", "/perguntar"])
def test_limite_de_itens_da_fatura_configuravel(monkeypatch: pytest.MonkeyPatch, rota: str) -> None:
    monkeypatch.setattr(api_main, "ITENS_MAXIMOS_FATURA", 1)
    fatura = {
        "distribuidora": "Distribuidora Sintética",
        "mes_referencia": "2026-03-01",
        "consumo_kwh": "50",
        "itens": [
            {"descricao": "Energia", "valor": "40"},
            {"descricao": "Bandeira", "valor": "10"},
        ],
        "total": "50",
    }
    pedido = fatura if rota == "/analisar" else {"pergunta": "Qual a regra?", "fatura": fatura}
    resposta = TestClient(api_main.app).post(rota, json=pedido)
    assert resposta.status_code == 422
    assert resposta.json() == {"detail": "A fatura excede o limite de 1 itens."}


def test_limite_por_cliente_indica_quando_tentar_novamente() -> None:
    app = FastAPI()

    @app.post("/")
    async def eco(pedido: Request) -> dict[str, int]:
        return {"bytes": len(await pedido.body())}

    app.add_middleware(
        LimitesDeEntrada, bytes_por_rota={"/": 8}, simultaneas=1, por_minuto=2, tempo_corpo=1
    )
    cliente = TestClient(app)
    assert cliente.post("/", content=b"abc").json() == {"bytes": 3}
    assert cliente.post("/", content=iter([b"abcde", b"fghi"])).status_code == 413
    resposta = cliente.post("/", content=b"abc")
    assert resposta.status_code == 429
    assert resposta.headers["retry-after"] == "60"


def test_falta_de_leitor_afeta_prontidao_quando_obrigatorio(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        api_main,
        "_capacidades",
        lambda: {"tarifas": True, "corpus": True, "foto": False, "pdf_digitalizado": False},
    )
    monkeypatch.setattr(api_main, "VISAO_OBRIGATORIA", True)
    cliente = TestClient(api_main.app)
    assert cliente.get("/saude").status_code == 200
    pronta = cliente.get("/ready")
    assert pronta.status_code == 503
    assert pronta.json()["capacidades"]["foto"] is False


def test_erro_de_validacao_nao_expoe_nome_de_chave_enviada() -> None:
    resposta = TestClient(api_main.app).post("/extrair", json={"MARCADOR_SINTETICO": "xyz"})
    assert resposta.status_code == 422
    assert resposta.headers["cache-control"] == "no-store"
    assert "MARCADOR_SINTETICO" not in resposta.text


def test_erro_externo_do_ingresso_tem_resposta_sanitizada(monkeypatch: pytest.MonkeyPatch) -> None:
    def falhar(*_: object) -> bool:
        raise RuntimeError("MARCADOR_SINTETICO")

    monkeypatch.setattr(LimitesDeEntrada, "_permite", falhar)
    resposta = TestClient(api_main.app, raise_server_exceptions=False).post("/extrair", json={})
    assert resposta.status_code == 500
    assert resposta.headers["cache-control"] == "no-store"
    assert resposta.headers["x-request-id"] == resposta.json()["request_id"]
    assert "MARCADOR_SINTETICO" not in resposta.text


def test_metricas_de_processamento_usam_janela_limitada_e_rotas_conhecidas() -> None:
    metricas = api_main.MetricasAnalise()
    for tempo in range(300):
        metricas.registrar_rota("/extrair-foto", float(tempo))
    metricas.registrar_rota("/MARCADOR_SINTETICO", 32.0)

    resumo = metricas.processamento()
    assert resumo["extrair_foto_p95_amostras"] == 256
    assert resumo["extrair_foto_p95_segundos"] == 287.0
    assert resumo["extrair_pdf_p95_amostras"] == 0
    assert all("MARCADOR_SINTETICO" not in chave for chave in resumo)
