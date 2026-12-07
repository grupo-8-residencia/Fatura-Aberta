"""Falhas dos agentes em /analisar e /perguntar (#189).

Nenhuma exceção dos agentes vira HTTP 500; a resposta distingue falha de ausência de achados; o log
traz tipo, request-id e a pilha, mas nunca a mensagem da exceção (que pode repetir dados da fatura).
"""

import asyncio
import json
import logging
import time
from typing import Any
from uuid import UUID

import pytest
from fastapi.testclient import TestClient

import fa_api.main as api_main
from fa_agentes import ClienteFalso, Orquestrador
from fa_agentes.llm import OllamaIndisponivel
from fa_api.main import app
from fa_contratos import Achado, Fatura
from fa_rag import EmbedderHash, ErroPersistenciaIndice, IndiceHibrido

# Dado pessoal fictício posto na mensagem da exceção: não pode chegar ao log nem à resposta.
PII = "CPF 123.456.789-00 de Maria Fictícia"
ID_VALIDO = "55b2898f-0748-48db-8531-42aa2f6bb7fd"

FATURA = {
    "distribuidora": "Distribuidora Sintética",
    "mes_referencia": "2026-03-01",
    "leitura_anterior": "100",
    "leitura_atual": "150",
    "consumo_kwh": "50",
    "itens": [{"descricao": "Energia", "valor": "50"}],
    "total": "50",
}


def _cliente() -> TestClient:
    return TestClient(app, raise_server_exceptions=False)


def _log_sem_pii(caplog: pytest.LogCaptureFixture) -> str:
    texto = "\n".join(r.getMessage() for r in caplog.records if r.name == "fa_api")
    assert PII not in texto
    assert "123.456.789-00" not in texto
    return texto


def test_eventos_da_pergunta_correlacionam_fatura_rag_agentes_e_provedor(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    indice = IndiceHibrido.do_corpus(embedder=EmbedderHash())
    orquestrador = Orquestrador(indice, ClienteFalso())
    monkeypatch.setattr(api_main, "obter_orquestrador", lambda: orquestrador)
    pergunta = "O consumo informado confere com as leituras do medidor?"
    with caplog.at_level(logging.INFO, logger="uvicorn.error.fluxo"):
        resposta = _cliente().post(
            "/perguntar",
            json={"pergunta": pergunta, "fatura": FATURA},
            headers={"X-Request-ID": ID_VALIDO},
        )
    eventos = [
        json.loads(r.getMessage()) for r in caplog.records if r.name == "uvicorn.error.fluxo"
    ]
    assert resposta.status_code == 200
    assert {e["request_id"] for e in eventos} == {resposta.headers["X-Request-ID"]} == {ID_VALIDO}
    assert any(e["evento"] == "rag" and e["ids_fontes"] for e in eventos)
    assert any(e["evento"] == "llm" and e["provedor"] == "falso" for e in eventos)
    assert {e["agente"] for e in eventos if e["evento"] == "agente"} >= {
        "Pesquisador",
        "Analista",
        "Auditor",
        "Comunicador",
    }
    assert any(
        e["evento"] == "resposta" and e["origem"] == "pesquisador_extrativo" for e in eventos
    )
    assert eventos[-1]["evento"] == "requisicao" and eventos[-1]["status_http"] == 200
    assert pergunta not in caplog.text and "Distribuidora Sintética" not in caplog.text


@pytest.mark.parametrize(
    ("erro", "origem"),
    [
        (ErroPersistenciaIndice(PII), "indice_indisponivel"),
        (OllamaIndisponivel(PII), "llm_indisponivel"),
    ],
)
def test_perguntar_com_servico_indisponivel_preserva_calculos(
    monkeypatch: pytest.MonkeyPatch,
    erro: Exception,
    origem: str,
) -> None:
    def falhar() -> None:
        raise erro

    monkeypatch.setattr(api_main, "obter_orquestrador", falhar)
    resposta = _cliente().post(
        "/perguntar", json={"pergunta": "O consumo confere?", "fatura": FATURA}
    )
    assert resposta.status_code == 200
    assert resposta.json()["origem"] == origem
    assert resposta.json()["abstencao"] and resposta.json()["achados_motor"]
    assert PII not in resposta.text


def test_analisar_com_agentes_falhando_devolve_nivel_a_e_status_indisponivel(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    async def falhar(_: Fatura, __: Any = None) -> list[Achado]:
        raise RuntimeError(PII)

    monkeypatch.setattr(api_main, "analisar_com_agentes", falhar)
    with caplog.at_level(logging.WARNING, logger="fa_api"):
        resposta = _cliente().post(
            "/analisar", json=FATURA, headers={"X-Request-ID": "123.456.789-00"}
        )

    assert resposta.status_code == 200
    corpo = resposta.json()
    assert corpo["agentes"] == "indisponivel"
    assert corpo["aviso"] == api_main.MSG_ANALISE_INDISPONIVEL
    assert any(a["nivel"] == "A" for a in corpo["achados"])
    assert PII not in resposta.text
    log = _log_sem_pii(caplog)
    assert "RuntimeError" in log
    rid = resposta.headers["X-Request-ID"]
    assert UUID(rid).version == 4
    assert f"request_id={rid}" in log
    assert "falhar" in log  # a pilha mostra onde a falha aconteceu


def test_analisar_com_agentes_sem_achados_e_concluido_e_nao_falha(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def nada(_: Fatura, __: Any = None) -> list[Achado]:
        return []

    monkeypatch.setattr(api_main, "analisar_com_agentes", nada)
    corpo = _cliente().post("/analisar", json=FATURA).json()

    assert corpo["agentes"] == "concluido"
    assert corpo["aviso"] is None


def test_analisar_com_agentes_lentos_tem_status_tempo_esgotado(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    async def demorar(_: Fatura, __: Any = None) -> list[Achado]:
        await asyncio.sleep(0.2)
        return []

    monkeypatch.setattr(api_main, "analisar_com_agentes", demorar)
    monkeypatch.setattr(api_main, "TEMPO_MAXIMO_AGENTES_SEGUNDOS", 0.01)
    corpo = _cliente().post("/analisar", json=FATURA).json()

    assert corpo["agentes"] == "tempo_esgotado"
    assert corpo["aviso"] == api_main.MSG_ANALISE_TEMPO_ESGOTADO
    log = _log_sem_pii(caplog)
    assert "TimeoutError" in log and "_com_vaga" in log


class _OrquestradorQuebrado:
    def responder_pergunta(self, *_: Any, **__: Any) -> Any:
        raise ValueError(PII)


class _OrquestradorLento:
    def responder_pergunta(self, *_: Any, **__: Any) -> Any:
        time.sleep(0.2)
        raise AssertionError("não deveria ser lido: o tempo já tinha esgotado")


def test_falha_ao_inicializar_orquestrador_devolve_a_vaga(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def indisponivel() -> None:
        raise RuntimeError("índice indisponível")

    monkeypatch.setattr(api_main, "obter_orquestrador", indisponivel)
    monkeypatch.setattr(api_main, "_VAGAS_AGENTES", asyncio.Semaphore(1))
    monkeypatch.setattr(api_main, "TEMPO_MAXIMO_AGENTES_SEGUNDOS", 1.0)
    with _cliente() as cliente:
        for _ in range(2):
            resposta = cliente.post("/perguntar", json={"pergunta": "Como funciona a bandeira?"})
            assert resposta.status_code == 200
            assert resposta.json()["origem"] == "agentes_indisponiveis"


def test_perguntar_sem_fatura_com_agentes_falhando_abstem_sem_500(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.setattr(api_main, "obter_orquestrador", _OrquestradorQuebrado)
    with caplog.at_level(logging.WARNING, logger="fa_api"):
        resposta = _cliente().post("/perguntar", json={"pergunta": "Como funciona a bandeira?"})

    assert resposta.status_code == 200
    corpo = resposta.json()
    assert corpo["abstencao"] is True
    assert corpo["origem"] == "agentes_indisponiveis"
    assert corpo["aviso"] == api_main.MSG_AGENTES_INDISPONIVEIS
    assert PII not in resposta.text
    log = _log_sem_pii(caplog)
    assert "ValueError" in log
    assert "responder_pergunta" in log


def test_perguntar_sem_fatura_com_agentes_lentos_abstem_com_tempo_esgotado(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(api_main, "obter_orquestrador", _OrquestradorLento)
    monkeypatch.setattr(api_main, "TEMPO_MAXIMO_AGENTES_SEGUNDOS", 0.01)
    resposta = _cliente().post("/perguntar", json={"pergunta": "Como funciona a bandeira?"})

    assert resposta.status_code == 200
    corpo = resposta.json()
    assert corpo["abstencao"] is True
    assert corpo["origem"] == "agentes_tempo_esgotado"
    assert corpo["aviso"] == api_main.MSG_AGENTES_TEMPO_ESGOTADO


def test_perguntar_com_fatura_e_agentes_falhando_preserva_o_motor(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    def falhar(*_: Any, **__: Any) -> Any:
        raise KeyError(PII)

    monkeypatch.setattr(api_main, "_resposta_da_fatura", falhar)
    with caplog.at_level(logging.WARNING, logger="fa_api"):
        resposta = _cliente().post(
            "/perguntar", json={"pergunta": "O consumo confere?", "fatura": FATURA}
        )

    assert resposta.status_code == 200
    corpo = resposta.json()
    assert corpo["abstencao"] is True
    assert corpo["origem"] == "agentes_indisponiveis"
    assert any(a["nivel"] == "A" for a in corpo["achados_motor"])
    assert PII not in resposta.text
    assert "KeyError" in _log_sem_pii(caplog)


def test_perguntar_com_fatura_e_sem_vaga_abstem_por_tempo_e_preserva_o_motor(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.setattr(api_main, "_VAGAS_AGENTES", asyncio.Semaphore(0))
    monkeypatch.setattr(api_main, "TEMPO_MAXIMO_FILA_AGENTES_SEGUNDOS", 0.01)
    resposta = _cliente().post(
        "/perguntar", json={"pergunta": "O consumo confere?", "fatura": FATURA}
    )
    corpo = resposta.json()
    assert resposta.status_code == 200 and corpo["abstencao"]
    assert corpo["origem"] == corpo["motivo_abstencao"] == "agentes_tempo_esgotado"
    assert any(a["nivel"] == "A" for a in corpo["achados_motor"])
    log = _log_sem_pii(caplog)
    assert "TimeoutError" in log and "_com_vaga" in log


def test_erro_inesperado_vira_500_com_corpo_e_request_id(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    def quebrar(_: Fatura) -> list[Achado]:
        raise ZeroDivisionError(PII)

    monkeypatch.setattr(api_main, "analisar_nivel_a", quebrar)
    with caplog.at_level(logging.WARNING, logger="fa_api"):
        resposta = _cliente().post("/analisar", json=FATURA)

    assert resposta.status_code == 500
    corpo = resposta.json()
    assert corpo["detail"] == api_main.MSG_ERRO_INTERNO
    assert corpo["request_id"] == resposta.headers["X-Request-ID"]
    assert PII not in resposta.text
    assert "ZeroDivisionError" in _log_sem_pii(caplog)


def test_erro_inesperado_em_perguntar_nao_expoe_dados(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    def quebrar(_: Fatura) -> list[Achado]:
        raise ZeroDivisionError(PII)

    monkeypatch.setattr(api_main, "analisar_nivel_a", quebrar)
    with caplog.at_level(logging.WARNING, logger="fa_api"):
        resposta = _cliente().post(
            "/perguntar", json={"pergunta": "O consumo confere?", "fatura": FATURA}
        )

    assert resposta.status_code == 500
    assert resposta.json() == {
        "detail": api_main.MSG_ERRO_INTERNO,
        "request_id": resposta.headers["X-Request-ID"],
    }
    assert PII not in resposta.text
    assert "ZeroDivisionError" in _log_sem_pii(caplog)


@pytest.mark.parametrize(
    ("recebido", "ecoa"),
    [(ID_VALIDO, True), ("123.456.789-00", False), ("tem espaco", False), ("x" * 65, False)],
)
def test_request_id_so_e_aceito_quando_seguro(recebido: str, ecoa: bool) -> None:
    resposta = _cliente().get("/saude", headers={"X-Request-ID": recebido})

    devolvido = resposta.headers["X-Request-ID"]
    assert (devolvido == recebido) is ecoa
    assert UUID(devolvido).version == 4


def test_erro_inesperado_com_origem_permitida_tem_cabecalhos_de_cors(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """O 500 da última barreira passa pelo CORS: o front em outra origem lê o corpo e o id."""

    def quebrar(_: Fatura) -> list[Achado]:
        raise ZeroDivisionError(PII)

    monkeypatch.setattr(api_main, "analisar_nivel_a", quebrar)
    origem = "http://localhost:3000"
    resposta = _cliente().post(
        "/analisar", json=FATURA, headers={"Origin": origem, "X-Request-ID": ID_VALIDO}
    )

    assert resposta.status_code == 500
    assert resposta.headers["access-control-allow-origin"] == origem
    assert "x-request-id" in resposta.headers["access-control-expose-headers"].lower()
    assert resposta.headers["X-Request-ID"] == ID_VALIDO
    assert resposta.json()["request_id"] == ID_VALIDO


def test_resposta_normal_com_origem_permitida_expoe_o_request_id() -> None:
    origem = "http://localhost:3000"
    resposta = _cliente().get("/saude", headers={"Origin": origem})

    assert resposta.headers["access-control-allow-origin"] == origem
    assert "x-request-id" in resposta.headers["access-control-expose-headers"].lower()
    assert resposta.headers["X-Request-ID"]
