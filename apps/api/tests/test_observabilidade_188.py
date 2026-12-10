"""Métricas, correlação e prontidão da análise complementar (#188)."""

import base64
import json
import logging
from urllib.request import Request

import pytest
from fastapi.testclient import TestClient

import fa_agentes
import fa_api.main as api_main
from fa_agentes import ClienteFalso, Orquestrador, openrouter
from fa_contratos import Fatura
from fa_rag import EmbedderHash, ErroPersistenciaIndice, IndiceHibrido

ID = "55b2898f-0748-48db-8531-42aa2f6bb7fd"
MARCADOR_DISTRIBUIDORA = "Neoenergia Distribuição Brasília S.A."
MARCADOR_ITEM = "Item sintético privado 188"
FATURA = {
    "distribuidora": MARCADOR_DISTRIBUIDORA,
    "mes_referencia": "2026-03-01",
    "leitura_anterior": "100",
    "leitura_atual": "150",
    "consumo_kwh": "75",
    "itens": [{"descricao": MARCADOR_ITEM, "valor": "50"}],
    "total": "50",
}


@pytest.mark.parametrize("provedor", ["falso", "ollama"])
def test_analisar_registra_cada_agente_sem_conteudo_da_fatura(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture, provedor: str
) -> None:
    gerador = ClienteFalso()
    gerador.provedor = provedor
    orquestrador = Orquestrador(IndiceHibrido.do_corpus(embedder=EmbedderHash()), gerador)
    monkeypatch.setattr(fa_agentes, "obter_orquestrador", lambda: orquestrador)

    with caplog.at_level(logging.INFO, logger="uvicorn.error.fluxo"):
        resposta = TestClient(api_main.app).post(
            "/analisar", json=FATURA, headers={"X-Request-ID": ID}
        )

    assert resposta.status_code == 200 and resposta.json()["agentes"] == "concluido"
    assert resposta.headers["X-Request-ID"] == ID
    registros = [
        json.loads(registro.getMessage())
        for registro in caplog.records
        if registro.name == "uvicorn.error.fluxo"
    ]
    agentes = [r for r in registros if r["evento"] == "agente"]
    assert {r["agente"] for r in agentes} == {"Pesquisador", "Analista", "Auditor", "Comunicador"}
    for r in agentes:
        assert set(r) == {
            "evento", "request_id", "agente", "acao", "status", "erro", "duracao_ms", "origem",
            "timeout",
        }  # fmt: skip
        assert r["request_id"] == ID and r["duracao_ms"] >= 0 and r["timeout"] is False
        assert r["origem"] == (
            "llm" if r["agente"] == "Analista" and provedor == "ollama" else "fallback_t5"
        )
    assert MARCADOR_DISTRIBUIDORA not in caplog.text and MARCADOR_ITEM not in caplog.text
    assert all(campo not in caplog.text for campo in FATURA)


def test_perguntar_registra_timeout_do_openrouter_e_fallback_extrativo(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    indice = IndiceHibrido.do_corpus(embedder=EmbedderHash())
    redator = openrouter.RedatorCorpusOpenRouter("chave-de-teste", indice.documentos)
    orquestrador = Orquestrador(indice, ClienteFalso(), redator_publico=redator)
    tempos_http: list[float] = []

    def expirar_http(_: Request, timeout: float, *, limite_bytes: int | None = None) -> bytes:
        tempos_http.append(timeout)
        raise TimeoutError

    monkeypatch.setattr(openrouter, "abrir_http", expirar_http)
    monkeypatch.setattr(api_main, "obter_orquestrador", lambda: orquestrador)
    monkeypatch.setattr(api_main, "TEMPO_MAXIMO_AGENTES_SEGUNDOS", 2.0)
    cliente = TestClient(api_main.app)
    pedido = {
        "pergunta": "Qual o prazo para a distribuidora emitir a fatura de energia?",
        "data_referencia": "2026-11-09",
    }

    with caplog.at_level(logging.INFO, logger="uvicorn.error.fluxo"):
        apos_timeout = cliente.post("/perguntar", json=pedido, headers={"X-Request-ID": ID})
        durante_pausa = cliente.post("/perguntar", json=pedido)

    for resposta in (apos_timeout, durante_pausa):
        assert resposta.status_code == 200
        assert resposta.json()["origem"] == "pesquisador_extrativo"
        assert resposta.json()["citacoes"]
    assert len(tempos_http) == 1 and 0 < tempos_http[0] < 2.0
    registros = [
        json.loads(registro.getMessage())
        for registro in caplog.records
        if registro.name == "uvicorn.error.fluxo"
    ]
    analista = [r for r in registros if r.get("agente") == "Analista"]
    assert [(r["origem"], r["timeout"]) for r in analista] == [
        ("fallback_t5", True),
        ("fallback_t5", False),
    ]
    assert analista[0]["request_id"] == ID


def test_metricas_expoem_duracao_e_p95_por_etapa_e_agente_sem_dados_da_fatura(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    metricas = api_main.MetricasAnalise()
    monkeypatch.setattr(api_main, "metricas", metricas)
    orquestrador = Orquestrador(IndiceHibrido.do_corpus(embedder=EmbedderHash()), ClienteFalso())
    monkeypatch.setattr(fa_agentes, "obter_orquestrador", lambda: orquestrador)
    monkeypatch.setattr(api_main, "_extrair_fatura", lambda _: Fatura.model_validate(FATURA))
    cliente = TestClient(api_main.app)

    pdf = base64.b64encode(b"%PDF-1.4\n").decode()
    assert cliente.post("/extrair", json={"pdf_base64": pdf}).status_code == 200
    assert cliente.post("/analisar", json=FATURA).status_code == 200
    metricas.registrar_passo(MARCADOR_ITEM, 123.0)

    resposta = cliente.get("/metricas")
    assert resposta.status_code == 200
    resumo = resposta.json()
    assert resumo["requisicoes_analisadas"] == 1
    nomes = {
        "analisar", "perguntar", "extrair_pdf", "extrair_foto", "extracao", "motor", "rag",
        "agentes", "pesquisador", "analista", "auditor", "comunicador",
    }  # fmt: skip
    sufixos = ("p95_amostras", "p95_segundos", "duracao_ultima_segundos")
    assert resumo.keys() <= {
        "requisicoes_analisadas", "duracao_media_segundos",
        *(f"{nome}_{sufixo}" for nome in nomes for sufixo in sufixos),
    }  # fmt: skip
    for nome in nomes - {"perguntar", "extrair_foto"}:
        assert resumo[f"{nome}_p95_amostras"] > 0
        assert resumo[f"{nome}_p95_segundos"] >= 0
        assert resumo[f"{nome}_duracao_ultima_segundos"] >= 0
    assert MARCADOR_DISTRIBUIDORA not in resposta.text and MARCADOR_ITEM not in resposta.text
    assert all(campo not in resposta.text for campo in FATURA)


@pytest.mark.parametrize("falha", ["leitura", "vazio", "indice"])
def test_ready_responde_503_quando_corpus_indisponivel(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture, falha: str
) -> None:
    def indisponivel() -> None:
        raise FileNotFoundError(MARCADOR_ITEM)

    def indice_indisponivel() -> None:
        raise ErroPersistenciaIndice(MARCADOR_ITEM)

    monkeypatch.setattr(api_main, "LEITOR_IMAGEM", "tesseract")
    monkeypatch.setattr(api_main, "VISAO_OBRIGATORIA", False)
    if falha == "leitura":
        monkeypatch.setattr(api_main, "carregar_corpus", indisponivel)
    elif falha == "vazio":
        monkeypatch.setattr(api_main, "carregar_corpus", list)
    else:
        monkeypatch.setattr(api_main, "obter_orquestrador", indice_indisponivel)

    cliente = TestClient(api_main.app)
    resposta = cliente.get("/ready")
    assert resposta.status_code == 503
    assert resposta.json()["status"] == "indisponivel"
    assert resposta.json()["capacidades"]["corpus"] is False
    assert cliente.get("/saude").status_code == 200
    assert MARCADOR_ITEM not in resposta.text and MARCADOR_ITEM not in caplog.text


def test_ready_responde_200_quando_corpus_disponivel(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(api_main, "LEITOR_IMAGEM", "tesseract")
    monkeypatch.setattr(api_main, "VISAO_OBRIGATORIA", False)

    resposta = TestClient(api_main.app).get("/ready")

    assert resposta.status_code == 200
    assert resposta.json()["status"] == "ok"
    assert resposta.json()["capacidades"]["corpus"] is True


def test_ready_nao_depende_de_inicializacao_do_embedder_remoto(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def rede_indisponivel() -> None:
        raise RuntimeError("serviço remoto fora do ar")

    monkeypatch.setenv("FA_RAG_EMBEDDER", "ollama:bge-m3")
    monkeypatch.setattr(api_main, "obter_orquestrador", rede_indisponivel)
    monkeypatch.setattr(api_main, "LEITOR_IMAGEM", "tesseract")
    monkeypatch.setattr(api_main, "VISAO_OBRIGATORIA", False)

    resposta = TestClient(api_main.app).get("/ready")

    assert resposta.status_code == 200
    assert resposta.json()["capacidades"]["corpus"] is True
