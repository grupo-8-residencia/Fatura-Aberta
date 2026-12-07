"""Cinco cenários ponta a ponta: consumo, total, ICMS, parcela de 80 kWh e nível B (#45)."""

from typing import Any

import pytest
from fastapi.testclient import TestClient

from fa_agentes import NivelRF15, classificar_linguagem
from fa_api.main import app
from fa_contratos import Citacao
from fa_rag import carregar_corpus, chunkar_dispositivo


def _cenario(
    *,
    anterior: str,
    atual: str,
    consumo: str,
    itens: list[dict[str, Any]],
    total: str,
    aliquota_icms: str | None = None,
    base_icms: str | None = None,
    valor_icms: str | None = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "distribuidora": "Neoenergia Brasília",
        "grupo_tarifario": "B1",
        "mes_referencia": "2026-06-01",
        "leitura_anterior": anterior,
        "leitura_atual": atual,
        "consumo_kwh": consumo,
        "itens": itens,
        "total": total,
    }
    if aliquota_icms is not None:
        payload["aliquota_icms"] = aliquota_icms
    if base_icms is not None:
        payload["base_icms"] = base_icms
    if valor_icms is not None:
        payload["valor_icms"] = valor_icms
    return payload


@pytest.mark.parametrize(
    (
        "fatura",
        "consumo_confere",
        "total_confere",
        "icms_confere",
        "parcela_80_confere",
        "nivel_b_confere",
    ),
    [
        # 1. Consumo, total e tarifa TUSD+TE (Nível B) compatíveis com a tabela ANEEL vigente
        (
            _cenario(
                anterior="100",
                atual="150",
                consumo="50",
                itens=[
                    {
                        "descricao": "Consumo-TUSD",
                        "quantidade": "50",
                        "unidade": "kWh",
                        "tarifa": "0.52990",
                        "tarifa_sem_tributos": "0.42392",
                        "valor": "26.50",
                    },
                    {
                        "descricao": "Consumo-TE",
                        "quantidade": "50",
                        "unidade": "kWh",
                        "tarifa": "0.50350",
                        "tarifa_sem_tributos": "0.40280",
                        "valor": "25.18",
                    },
                ],
                total="51.68",
            ),
            True,
            True,
            None,
            None,
            True,
        ),
        # 2. Parcela até 80 kWh compatível no subgrupo B1
        (
            _cenario(
                anterior="0",
                atual="80",
                consumo="80",
                itens=[
                    {
                        "descricao": "Consumo até 80 kWh (Tarifa Social)",
                        "quantidade": "80",
                        "unidade": "kWh",
                        "valor": "40.00",
                    }
                ],
                total="40.00",
            ),
            True,
            True,
            None,
            True,
            None,
        ),
        # 3. Divergência de consumo medido e da parcela até 80 kWh
        (
            _cenario(
                anterior="200",
                atual="210",
                consumo="100",
                itens=[
                    {
                        "descricao": "Consumo até 80 kWh",
                        "quantidade": "90",
                        "unidade": "kWh",
                        "valor": "45.00",
                    },
                    {
                        "descricao": "Consumo excedente acima de 80 kWh",
                        "quantidade": "10",
                        "unidade": "kWh",
                        "valor": "10.00",
                    },
                ],
                total="55.00",
            ),
            False,
            True,
            None,
            False,
            None,
        ),
        # 4. ICMS compatível e divergência no total da fatura
        (
            _cenario(
                anterior="100",
                atual="200",
                consumo="100",
                aliquota_icms="0.20",
                base_icms="100.00",
                valor_icms="20.00",
                itens=[{"descricao": "Energia elétrica", "valor": "100.00"}],
                total="101.00",
            ),
            True,
            False,
            True,
            None,
            None,
        ),
        # 5. ICMS divergente (Nível A) e tarifa TUSD+TE divergente da tabela ANEEL (Nível B)
        (
            _cenario(
                anterior="300",
                atual="400",
                consumo="100",
                aliquota_icms="0.20",
                base_icms="100.00",
                valor_icms="25.00",
                itens=[
                    {
                        "descricao": "Consumo-TUSD",
                        "quantidade": "100",
                        "unidade": "kWh",
                        "tarifa": "0.60000",
                        "tarifa_sem_tributos": "0.50000",
                        "valor": "60.00",
                    },
                    {
                        "descricao": "Consumo-TE",
                        "quantidade": "100",
                        "unidade": "kWh",
                        "tarifa": "0.55000",
                        "tarifa_sem_tributos": "0.45000",
                        "valor": "55.00",
                    },
                ],
                total="115.00",
            ),
            True,
            True,
            False,
            None,
            False,
        ),
    ],
    ids=[
        "consumo-total-e-nivel-b-compativeis",
        "parcela-ate-80-kwh-compativel",
        "divergencia-consumo-e-parcela-80-kwh",
        "icms-compativel-e-divergencia-total",
        "divergencia-icms-e-nivel-b",
    ],
)
def test_cinco_cenarios_ponta_a_ponta(
    fatura: dict[str, Any],
    consumo_confere: bool,
    total_confere: bool,
    icms_confere: bool | None,
    parcela_80_confere: bool | None,
    nivel_b_confere: bool | None,
) -> None:
    resposta = TestClient(app).post("/analisar", json=fatura)
    assert resposta.status_code == 200
    todos = resposta.json()["achados"]

    corpus = [c for d in carregar_corpus() for c in chunkar_dispositivo(d)]
    for achado in todos:
        citacoes = [Citacao.model_validate(c) for c in achado["citacoes"]]
        fontes = [d for d in corpus if d.citacao in citacoes]
        resultado = classificar_linguagem(achado["descricao"], fontes=fontes)
        assert resultado.nivel is NivelRF15.PERMITIDO, achado["descricao"]

    # Os agentes acrescentam explicações (nível B ou C) com o mesmo nome de item; o veredito é o A.
    achados_a = {item["item"]: item for item in todos if item["nivel"] == "A"}
    achados_b = {item["item"]: item for item in todos if item["nivel"] == "B"}
    explicados = {item["item"] for item in todos if item["nivel"] in ("B", "C")}

    divergentes_a = {
        nome
        for nome, ok in (
            ("Consumo medido", consumo_confere),
            ("Total da fatura", total_confere),
        )
        if not ok
    }
    assert divergentes_a <= explicados

    consumo_medido = achados_a["Consumo medido"]
    total_fatura = achados_a["Total da fatura"]
    assert (consumo_medido["valor_esperado"] == consumo_medido["valor_cobrado"]) is consumo_confere
    assert (total_fatura["valor_esperado"] == total_fatura["valor_cobrado"]) is total_confere

    if icms_confere is not None:
        icms = achados_a["ICMS"]
        assert icms["abstencao"] is False
        assert (icms["valor_esperado"] == icms["valor_cobrado"]) is icms_confere

    if parcela_80_confere is not None:
        parcela = achados_a["Parcela até 80 kWh"]
        assert parcela["abstencao"] is False
        assert (parcela["valor_esperado"] == parcela["valor_cobrado"]) is parcela_80_confere

    if nivel_b_confere is not None:
        tarifa_b = achados_b["Tarifa TUSD+TE"]
        assert tarifa_b["abstencao"] is False
        assert tarifa_b["citacoes"], "achado de nível B sem abstenção exige citação oficial"
        assert (tarifa_b["valor_esperado"] == tarifa_b["valor_cobrado"]) is nivel_b_confere
        if not nivel_b_confere:
            assert (
                "difere do valor constante na tabela tarifária oficial consultada"
                in tarifa_b["descricao"]
            )
