"""Testes de contrato com exemplos 100% sintéticos (nenhum dado de fatura real)."""

from datetime import date
from decimal import Decimal

import pytest
from pydantic import ValidationError

from fa_contratos import (
    CONTRATO_VERSAO,
    Achado,
    Categoria,
    Citacao,
    ConsumoMensal,
    Fatura,
    ItemFatura,
    Nivel,
    RegistroAuditavel,
    __version__,
)


def citacao_sintetica() -> Citacao:
    return Citacao(
        ato="Ato sintético 1/2000",
        dispositivo="art. 1º, inciso I",
        vigencia_inicio=date(2000, 1, 1),
        url="https://exemplo.invalid/ato-1-2000",
    )


def fatura_sintetica() -> Fatura:
    return Fatura(
        distribuidora="Distribuidora Sintética",
        mes_referencia=date(2026, 3, 1),
        leitura_anterior=Decimal("1000"),
        leitura_atual=Decimal("1150"),
        consumo_kwh=Decimal("150"),
        bandeira="verde",
        aliquota_icms=Decimal("0.20"),
        itens=[
            ItemFatura(
                descricao="Consumo",
                quantidade=Decimal("150"),
                unidade="kWh",
                tarifa=Decimal("0.80"),
                valor=Decimal("120.00"),
            ),
        ],
        total=Decimal("120.00"),
    )


def test_nivel_tem_exatamente_a_b_c() -> None:
    assert [n.value for n in Nivel] == ["A", "B", "C"]


def test_fatura_ida_e_volta_em_json() -> None:
    original = fatura_sintetica()
    assert Fatura.model_validate_json(original.model_dump_json()) == original


def test_historico_opcional_retrocompativel_e_serializavel() -> None:
    antiga = fatura_sintetica().model_dump(mode="json")
    antiga.pop("historico_consumo")
    antiga.pop("historico_consumo_parcial")
    assert Fatura.model_validate(antiga).historico_consumo == []
    atual = fatura_sintetica().model_copy(
        update={
            "historico_consumo": [
                ConsumoMensal(mes_referencia=date(2026, 1, 1), consumo_kwh=Decimal("125.125")),
                ConsumoMensal(mes_referencia=date(2026, 2, 1), consumo_kwh=Decimal("130")),
            ],
            "historico_consumo_parcial": True,
        }
    )
    assert Fatura.model_validate_json(atual.model_dump_json()) == atual
    assert set(ConsumoMensal.model_fields) == {"mes_referencia", "consumo_kwh"}


@pytest.mark.parametrize(
    "meses",
    [
        ["2026-02-01", "2026-01-01"],
        ["2026-01-01", "2026-01-01"],
        ["2026-03-01"],
        ["2026-04-01"],
    ],
)
def test_historico_rejeita_ordem_duplicatas_e_mes_atual_ou_futuro(meses: list[str]) -> None:
    dados = fatura_sintetica().model_dump(mode="json")
    dados["historico_consumo"] = [{"mes_referencia": mes, "consumo_kwh": "10"} for mes in meses]
    with pytest.raises(ValidationError):
        Fatura.model_validate(dados)


@pytest.mark.parametrize("valor", ["-1", "1000000.001", "10.1234"])
def test_historico_rejeita_consumo_fora_dos_limites(valor: str) -> None:
    dados = fatura_sintetica().model_dump(mode="json")
    dados["historico_consumo"] = [{"mes_referencia": "2026-02-01", "consumo_kwh": valor}]
    with pytest.raises(ValidationError):
        Fatura.model_validate(dados)


def test_historico_limita_tamanho_e_rejeita_identificadores() -> None:
    dados = fatura_sintetica().model_dump(mode="json")
    dados["mes_referencia"] = "2026-12-01"
    dados["historico_consumo"] = [
        {"mes_referencia": f"{ano}-{mes:02d}-01", "consumo_kwh": "10"}
        for ano, mes in [(2025, m) for m in range(11, 13)] + [(2026, m) for m in range(1, 12)]
    ]
    assert len(Fatura.model_validate(dados).historico_consumo) == 13
    dados["historico_consumo"].append({"mes_referencia": "2025-10-01", "consumo_kwh": "10"})
    with pytest.raises(ValidationError):
        Fatura.model_validate(dados)
    dados["historico_consumo"] = [
        {"mes_referencia": "2026-11-01", "consumo_kwh": "10", "nome": "FICTÍCIO"}
    ]
    with pytest.raises(ValidationError):
        Fatura.model_validate(dados)


def test_fatura_nao_tem_campos_de_dados_pessoais() -> None:
    campos = set(Fatura.model_fields)
    assert not campos & {"nome", "endereco", "instalacao", "numero_instalacao", "cpf"}


def test_fatura_rejeita_campo_desconhecido() -> None:
    dados = fatura_sintetica().model_dump(mode="json")
    dados["nome"] = "Fulano"
    with pytest.raises(ValidationError):
        Fatura.model_validate(dados)


def test_fatura_rejeita_consumo_negativo() -> None:
    dados = fatura_sintetica().model_dump(mode="json")
    dados["consumo_kwh"] = "-1"
    with pytest.raises(ValidationError):
        Fatura.model_validate(dados)


def test_achado_nivel_a_ida_e_volta_em_json() -> None:
    achado = Achado(
        item="Consumo",
        nivel=Nivel.A,
        descricao="Total do item não confere com quantidade x tarifa.",
        valor_esperado=Decimal("120.00"),
        valor_cobrado=Decimal("125.00"),
    )
    assert Achado.model_validate_json(achado.model_dump_json()) == achado
    assert achado.abstencao is False
    assert achado.citacoes == []


def test_achado_com_citacao_e_abstencao() -> None:
    achado = Achado(
        item="Bandeira",
        nivel=Nivel.C,
        descricao="Indício não confirmável; pedir esclarecimento.",
        citacoes=[citacao_sintetica()],
        abstencao=True,
    )
    assert achado.citacoes[0].dispositivo == "art. 1º, inciso I"
    assert achado.abstencao is True


def test_achado_rejeita_nivel_invalido() -> None:
    with pytest.raises(ValidationError):
        Achado.model_validate({"item": "x", "nivel": "D", "descricao": "y"})


def test_citacao_rejeita_vigencia_invertida() -> None:
    with pytest.raises(ValidationError):
        Citacao(
            ato="Ato",
            dispositivo="art. 1º",
            vigencia_inicio=date(2026, 5, 1),
            vigencia_fim=date(2026, 4, 30),
            url="https://exemplo.invalid/ato",
        )


@pytest.mark.parametrize(
    ("dia", "esperado"),
    [
        (date(1999, 12, 31), False),
        (date(2000, 1, 1), True),
        (date(2030, 6, 15), True),
    ],
)
def test_citacao_vigente_em(dia: date, esperado: bool) -> None:
    assert citacao_sintetica().vigente_em(dia) is esperado


def test_citacao_vigencia_com_fim_e_inclusiva() -> None:
    c = Citacao(
        ato="Ato",
        dispositivo="art. 2º",
        vigencia_inicio=date(2024, 1, 1),
        vigencia_fim=date(2024, 12, 31),
        url="https://exemplo.invalid/ato",
    )
    assert c.vigente_em(date(2024, 12, 31)) is True
    assert c.vigente_em(date(2025, 1, 1)) is False


def test_modelos_sao_imutaveis() -> None:
    achado = Achado(item="x", nivel=Nivel.A, descricao="y")
    with pytest.raises(ValidationError):
        achado.item = "z"  # type: ignore[misc]


def test_versao_congelada_contratos_v1() -> None:
    assert __version__ == "1.1.0"
    assert CONTRATO_VERSAO == "contratos-v1"


def test_achado_nivel_b_exige_citacao_da_tabela_oficial() -> None:
    with pytest.raises(ValidationError):
        Achado(
            item="Tarifa TE",
            nivel=Nivel.B,
            descricao="Tarifa impressa diverge da tabela oficial da ANEEL.",
            valor_esperado=Decimal("0.32"),
            valor_cobrado=Decimal("0.39"),
        )


def test_achado_nivel_b_aceita_citacao_ou_abstencao() -> None:
    com_citacao = Achado(
        item="Tarifa TE",
        nivel=Nivel.B,
        descricao="Tarifa impressa diverge da tabela oficial da ANEEL obtida.",
        valor_esperado=Decimal("0.32"),
        valor_cobrado=Decimal("0.39"),
        citacoes=[citacao_sintetica()],
    )
    assert len(com_citacao.citacoes) == 1

    com_abstencao = Achado(
        item="Tarifa TE",
        nivel=Nivel.B,
        descricao="Tabela oficial da ANEEL indisponível para a vigência.",
        abstencao=True,
    )
    assert com_abstencao.abstencao is True


def _achado(**campos: object) -> Achado:
    base = {"item": "Consumo medido", "nivel": Nivel.A, "descricao": "Texto sintético."}
    return Achado(**{**base, **campos})


def test_categoria_derivada_por_valores_e_abstencao() -> None:
    assert _achado(valor_esperado=Decimal("10"), valor_cobrado=Decimal("10")).categoria == (
        Categoria.COMPATIVEL
    )
    assert _achado(valor_esperado=Decimal("10"), valor_cobrado=Decimal("11")).categoria == (
        Categoria.DIVERGENCIA_IDENTIFICADA
    )
    assert _achado().categoria == Categoria.VERIFICACAO_NECESSARIA
    assert _achado(nivel=Nivel.C, abstencao=True).categoria == Categoria.DADOS_INSUFICIENTES


def test_categoria_explicita_prevalece_sobre_a_derivada() -> None:
    achado = _achado(
        valor_esperado=Decimal("10"),
        valor_cobrado=Decimal("11"),
        categoria=Categoria.VERIFICACAO_NECESSARIA,
    )
    assert achado.categoria == Categoria.VERIFICACAO_NECESSARIA


def test_registro_auditavel_ida_e_volta_e_opcional() -> None:
    sem_registro = _achado()
    assert sem_registro.registro is None
    registro = RegistroAuditavel(
        regra_aplicada="A2: leituras x consumo",
        calculo="leitura atual - leitura anterior = 130",
        data_consulta=date(2026, 11, 27),
        limitacoes=["não cobre multiplicador"],
    )
    achado = _achado(registro=registro)
    volta = Achado.model_validate_json(achado.model_dump_json())
    assert volta.registro == registro
    assert volta.categoria == achado.categoria


def test_registro_rejeita_campo_desconhecido() -> None:
    with pytest.raises(ValidationError):
        RegistroAuditavel.model_validate({"regra_aplicada": "x", "fonte_extra": "y"})


def test_schema_do_achado_continua_fechado() -> None:
    schema = Achado.model_json_schema()
    assert schema.get("additionalProperties") is False
    assert {"categoria", "registro"} <= set(schema["properties"])
