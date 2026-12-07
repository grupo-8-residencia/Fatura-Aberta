"""Confere percentis, correlação e prazos do relatório de benchmark."""

import json
from typing import Any

from medir_latencia_agentes import Requisicao, _percentis, _resumo


def test_percentis_por_posto_e_amostra_vazia() -> None:
    pares = [(float(n), n == 20) for n in range(1, 21)]
    assert _percentis(pares) == {
        "amostras": 20,
        "p50_ms": 10.0,
        "p95_ms": 19.0,
        "timeouts": 1,
        "taxa_timeout": 0.05,
    }
    assert _percentis([])["p95_ms"] is None
    assert _percentis([])["taxa_timeout"] is None


def test_timeout_conta_uma_vez_por_requisicao_e_ignora_o_aquecimento() -> None:
    requisicoes = [
        Requisicao("lenta", 500, 200, "concluido"),
        Requisicao("fila", 250, 200, "tempo_esgotado"),
        Requisicao("saudavel", 120, 200, "concluido"),
    ]
    agente: dict[str, Any] = {
        "evento": "agente",
        "agente": "Analista",
        "origem": "fallback_t5",
        "duracao_ms": 450,
        "timeout": True,
        "request_id": "lenta",
    }
    eventos = [
        agente,
        {**agente, "agente": "Pesquisador", "duracao_ms": 10},
        {**agente, "request_id": "aquecimento"},
        {
            **agente,
            "request_id": "saudavel",
            "origem": "llm",
            "duracao_ms": 95,
            "timeout": False,
            "texto_da_fatura": "IGNORADO",
        },  # fmt: skip
    ]
    log = "\n".join(f"INFO: {json.dumps(evento)}" for evento in eventos)
    resumo = _resumo(requisicoes, log)
    assert resumo["analise"] == {
        "amostras": 3,
        "p50_ms": 250,
        "p95_ms": 500,
        "timeouts": 2,
        "taxa_timeout": 2 / 3,
    }
    assert resumo["agentes"] == {
        "Pesquisador": {**_percentis([(10, True)]), "origens": {"fallback_t5": 1}},
        "Analista": {
            **_percentis([(450, True), (95, False)]),
            "origens": {"fallback_t5": 1, "llm": 1},
        },
        "Auditor": {**_percentis([]), "origens": {}},
        "Comunicador": {**_percentis([]), "origens": {}},
    }
    serializado = json.dumps(resumo)
    assert "IGNORADO" not in serializado
    assert "request_id" not in serializado
