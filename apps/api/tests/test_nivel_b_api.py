"""Nível B na API (#178): TUSD+TE conferido, bandeira e 10/2026 abstêm, nível A preservado."""

from datetime import date
from decimal import Decimal
from typing import Any

import pytest
from fastapi.testclient import TestClient

import fa_api.main as api_main
from fa_agentes import verificar_linguagem
from fa_api.main import MSG_TABELA_INDISPONIVEL, app
from fa_contratos import Fatura, ItemFatura


def _fatura(mes: date, tusd: str, te: str, *, aliquota: str | None = "0.12") -> dict[str, Any]:
    qtd = Decimal("100")
    fatura = Fatura(
        distribuidora="Neoenergia Brasília",
        grupo_tarifario="B1",
        mes_referencia=mes,
        leitura_anterior=Decimal("1000"),
        leitura_atual=Decimal("1100"),
        consumo_kwh=qtd,
        aliquota_icms=Decimal(aliquota) if aliquota is not None else None,
        bandeira="Verde",
        itens=[
            ItemFatura(
                descricao="Consumo-TUSD",
                quantidade=qtd,
                unidade="kWh",
                tarifa=Decimal(tusd),
                tarifa_sem_tributos=Decimal(tusd),
                valor=(qtd * Decimal(tusd)).quantize(Decimal("0.01")),
            ),
            ItemFatura(
                descricao="Consumo-TE",
                quantidade=qtd,
                unidade="kWh",
                tarifa=Decimal(te),
                tarifa_sem_tributos=Decimal(te),
                valor=(qtd * Decimal(te)).quantize(Decimal("0.01")),
            ),
        ],
        total=(qtd * (Decimal(tusd) + Decimal(te))).quantize(Decimal("0.01")),
    )
    return fatura.model_dump(mode="json")


def _b(achados: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [a for a in achados if a["nivel"] == "B"]


def test_tusd_te_divergente_gera_nivel_b_com_citacao() -> None:
    corpo = (
        TestClient(app)
        .post("/analisar", json=_fatura(date(2026, 6, 1), "0.50000", "0.40000"))
        .json()
    )
    tusd = next(a for a in _b(corpo["achados"]) if a["item"] == "Tarifa TUSD+TE")
    assert tusd["abstencao"] is False
    assert "que conseguimos obter" not in tusd["descricao"].lower()
    assert "difere do valor constante na tabela tarifária oficial consultada" in tusd["descricao"]
    assert tusd["citacoes"], "nível B sem abstenção exige citação da tabela"


def test_sem_linha_de_bandeira_informa_referencia_mensal_e_abstem() -> None:
    corpo = (
        TestClient(app)
        .post("/analisar", json=_fatura(date(2026, 6, 1), "0.42392", "0.40280"))
        .json()
    )
    bandeira = next(a for a in _b(corpo["achados"]) if a["item"] == "Bandeira tarifária")
    assert bandeira["abstencao"] is True
    assert "amarela para 06/2026" in bandeira["descricao"]
    assert "rateio do ciclo" in bandeira["descricao"]


def test_outubro_de_2026_abstem_no_tusd() -> None:
    corpo = (
        TestClient(app)
        .post("/analisar", json=_fatura(date(2026, 10, 1), "0.50000", "0.40000"))
        .json()
    )
    tusd = next(a for a in _b(corpo["achados"]) if a["item"] == "Tarifa TUSD+TE")
    assert tusd["abstencao"] is True
    assert "regra do mês de reajuste" in tusd["descricao"]
    assert (
        "não foi possível confirmar sua compatibilidade nem identificar divergência"
        in tusd["descricao"]
    )


def test_textos_do_nivel_b_passam_no_rf15() -> None:
    corpo = (
        TestClient(app)
        .post("/analisar", json=_fatura(date(2026, 6, 1), "0.50000", "0.40000"))
        .json()
    )
    for achado in _b(corpo["achados"]):
        assert verificar_linguagem(achado["descricao"]) == [], achado["descricao"]


def test_nivel_a_segue_quando_a_tabela_falha(monkeypatch: pytest.MonkeyPatch) -> None:
    def tabela_quebrada(_: Fatura) -> None:
        raise OSError("tabela ausente")

    monkeypatch.setattr(api_main, "analisar_nivel_b_api", tabela_quebrada)
    corpo = (
        TestClient(app)
        .post("/analisar", json=_fatura(date(2026, 6, 1), "0.42392", "0.40280"))
        .json()
    )
    assert corpo["aviso"] == MSG_TABELA_INDISPONIVEL
    assert corpo["achados"], "o nível A continua disponível"
    assert any(a["nivel"] == "A" for a in corpo["achados"])
    assert not _b(corpo["achados"]), "sem tabela, nenhum achado de nível B"


def test_perguntar_com_fatura_devolve_o_nivel_b_em_achados_motor() -> None:
    resposta = TestClient(app).post(
        "/perguntar",
        json={
            "pergunta": "O consumo informado confere com as leituras do medidor?",
            "data_referencia": "2026-06-01",
            "fatura": _fatura(date(2026, 6, 1), "0.42392", "0.40280"),
        },
    )
    assert resposta.status_code == 200, resposta.text
    itens = {a["item"] for a in _b(resposta.json()["achados_motor"])}
    assert {"Tarifa TUSD+TE", "Bandeira tarifária"} <= itens


@pytest.mark.parametrize(
    ("pergunta", "item", "trecho", "abstencao"),
    [
        ("O valor da TUSD e TE confere?", "Tarifa TUSD+TE", "difere do valor", False),
        (
            "Qual o valor da tarifa de bandeira?",
            "Bandeira tarifária",
            "amarela para 06/2026",
            True,
        ),
    ],
)
def test_pergunta_tarifaria_responde_com_o_achado_e_a_fonte_da_tabela(
    pergunta: str, item: str, trecho: str, abstencao: bool
) -> None:
    fatura = _fatura(date(2026, 6, 1), "0.50000", "0.40000")
    cliente = TestClient(app)
    cartao = cliente.post("/analisar", json=fatura).json()
    resposta = cliente.post("/perguntar", json={"pergunta": pergunta, "fatura": fatura})
    assert resposta.status_code == 200
    corpo = resposta.json()
    achado = next(a for a in cartao["achados"] if a["item"] == item and a["nivel"] == "B")
    assert corpo["abstencao"] is abstencao
    assert trecho in corpo["resposta"] and achado["descricao"] in corpo["resposta"]
    assert achado["citacoes"][0] in corpo["citacoes"]
    assert _b(corpo["achados_motor"]) == _b(cartao["achados"])
    assert next(p["detalhe"] for p in corpo["rastro"] if p["acao"] == "selecionar") == item
    if abstencao:
        assert corpo["motivo_abstencao"] == "conferencia_tarifaria_inconclusiva"


def test_pergunta_tarifaria_sem_tabela_preserva_nivel_a_e_explicita_a_falha(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def indisponivel(_: Fatura) -> None:
        raise OSError("tabela ausente")

    monkeypatch.setattr(api_main, "analisar_nivel_b_api", indisponivel)
    fatura = _fatura(date(2026, 6, 1), "0.50000", "0.40000")
    resposta = TestClient(app).post(
        "/perguntar", json={"pergunta": "A tarifa confere?", "fatura": fatura}
    )
    assert resposta.status_code == 200
    corpo = resposta.json()
    assert corpo["abstencao"] and corpo["aviso"] == MSG_TABELA_INDISPONIVEL
    assert "Não há conferência tarifária disponível" in corpo["resposta"]
    assert corpo["achados_motor"] and all(a["nivel"] == "A" for a in corpo["achados_motor"])
    assert not corpo["citacoes"]


def test_analisar_devolve_categoria_e_registro_nos_achados() -> None:
    corpo = (
        TestClient(app)
        .post("/analisar", json=_fatura(date(2026, 6, 1), "0.50000", "0.40000"))
        .json()
    )
    categorias = {a["categoria"] for a in corpo["achados"]}
    assert {"compativel", "divergencia_identificada", "verificacao_necessaria"} & categorias
    tusd = next(a for a in _b(corpo["achados"]) if a["item"] == "Tarifa TUSD+TE")
    assert tusd["registro"]["regra_aplicada"].startswith("B1")
    assert tusd["registro"]["data_consulta"] is not None


@pytest.mark.parametrize(
    ("rota", "distribuidora", "grupo"),
    [
        (rota, nome, grupo)
        for rota in ["/analisar", "/perguntar"]
        for nome, grupo in [("Neoenergia Pernambuco", "B1"), ("Neoenergia Brasília", "B3")]
    ],
)
def test_api_recusa_fatura_fora_da_area_suportada(
    rota: str, distribuidora: str, grupo: str
) -> None:
    dados = _fatura(date(2026, 6, 1), "0.42", "0.40")
    dados.update(distribuidora=distribuidora, grupo_tarifario=grupo)
    pedido = dados if rota == "/analisar" else {"pergunta": "A tarifa confere?", "fatura": dados}
    r = TestClient(app).post(rota, json=pedido)
    assert r.status_code == 422 and "Neoenergia Brasília do grupo B1" in r.json()["detail"]


@pytest.mark.parametrize(
    ("preco", "categoria"), [("0.01885", "compativel"), ("0.02885", "divergencia_identificada")]
)
def test_bandeira_com_patamar_impresso_so_confere_preco_unitario(
    preco: str, categoria: str
) -> None:
    dados = _fatura(date(2026, 6, 1), "0.42392", "0.40280")
    dados["bandeira"] = "Amarela"
    dados["itens"].append(
        {
            "descricao": "Adicional Bandeira Amarela",
            "unidade": "kWh",
            "tarifa": "0.04",
            "tarifa_sem_tributos": preco,
            "valor": "4.00",
        }
    )
    corpo = TestClient(app).post("/analisar", json=dados).json()
    achado = next(a for a in _b(corpo["achados"]) if a["item"] == "Bandeira tarifária")
    assert achado["categoria"] == categoria and not achado["abstencao"]
    assert achado["valor_esperado"] == "0.01885"
    assert achado["registro"]["data_consulta"] == "2026-12-10"
    assert achado["citacoes"][0]["vigencia_fim"] == "2026-06-30"
    assert "total e o rateio do ciclo" in achado["descricao"]


@pytest.mark.parametrize(
    ("mes", "descricao", "preco", "especial"),
    [
        ("2026-06-01", "Adicional Bandeira Amarela", None, False),
        ("2026-06-01", "Adicional Bandeira Amarela", "0.02", False),
        ("2026-06-01", "Adicional Bandeira Vermelha P1", "0.04463", False),
        ("2026-06-01", "Adicional Bandeira Amarela", "0.01885", True),
        ("2027-01-01", "Adicional Bandeira Verde", "0", False),
    ],
)
def test_bandeira_com_dados_insuficientes_abstem(
    mes: str, descricao: str, preco: str | None, especial: bool
) -> None:
    dados = _fatura(date.fromisoformat(mes), "0.42392", "0.40280")
    dados["bandeira"] = None
    dados["itens"].append(
        {"descricao": descricao, "unidade": "kWh", "tarifa_sem_tributos": preco, "valor": "3.00"}
    )
    if especial:
        dados["itens"].append({"descricao": "Desconto Tarifa Social", "valor": "-1.00"})
    corpo = TestClient(app).post("/analisar", json=dados).json()
    achado = next(a for a in _b(corpo["achados"]) if a["item"] == "Bandeira tarifária")
    assert achado["abstencao"] and achado["valor_esperado"] is None


def test_fim_de_vigencia_sem_tabela_seguinte_nao_aplica_tarifa_ao_mes_inteiro() -> None:
    dados = _fatura(date(2027, 10, 1), "0.45347", "0.38082")
    corpo = TestClient(app).post("/analisar", json=dados).json()
    tarifa = next(a for a in _b(corpo["achados"]) if a["item"] == "Tarifa TUSD+TE")
    assert tarifa["abstencao"] and tarifa["citacoes"][0]["vigencia_fim"] == "2027-10-21"


def test_bandeira_do_comunicado_de_dezembro_traz_fonte_propria() -> None:
    dados = _fatura(date(2026, 12, 1), "0.45347", "0.38082")
    dados["itens"].append(
        {"descricao": "Bandeira verde", "unidade": "kWh", "tarifa_sem_tributos": "0", "valor": "0"}
    )
    corpo = TestClient(app).post("/analisar", json=dados).json()
    bandeira = next(a for a in _b(corpo["achados"]) if a["item"] == "Bandeira tarifária")
    assert bandeira["categoria"] == "compativel"
    assert "dezembro-tera-bandeira" in bandeira["citacoes"][0]["url"]


def test_cabecalho_e_linha_com_bandeiras_distintas_preservam_abstencao() -> None:
    dados = _fatura(date(2026, 6, 1), "0.42392", "0.40280")
    dados["bandeira"] = "Vermelha P1"
    dados["itens"].append(
        {
            "descricao": "Adicional Bandeira Amarela",
            "unidade": "kWh",
            "tarifa_sem_tributos": "0.01885",
            "valor": "2",
        }
    )
    corpo = TestClient(app).post("/analisar", json=dados).json()
    bandeira = next(a for a in _b(corpo["achados"]) if a["item"] == "Bandeira tarifária")
    assert bandeira["abstencao"] and bandeira["valor_cobrado"] is None
