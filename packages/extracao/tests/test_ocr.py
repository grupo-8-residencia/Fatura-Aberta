"""Regressões de leitura parcial do leiaute NF3e com textos sintéticos."""

import pytest

from fa_extracao.ocr import campos_lidos_por_ocr

_CONSUMO_TUSD = "Consumo-TUSD kWh 18,00 0,50000000 9,00 0,30 9,00 12,00 1,08 0,42000000"
_CONSUMO_TE = "Consumo-TE kWh 18,00 0,40000000 7,20 0,20 7,20 12,00 0,86 0,30000000"


def test_linhas_nf3e_legiveis_sem_tabela_do_medidor() -> None:
    campos = campos_lidos_por_ocr(
        "\n".join(
            (
                "CLASSIFICAÇÃO: B1 RESIDENCIAL",
                _CONSUMO_TUSD,
                _CONSUMO_TE,
                "Leitura anterior 70,00",
                "Consumo histórico 35,00",
                "ICMS 16,20 12,00 1,94",
                "TOTAL A PAGAR (R$) 16,20",
            )
        )
    )
    assert [
        (i["descricao"], i["quantidade"], i["valor"], i["tarifa_sem_tributos"])
        for i in campos["itens"]
    ] == [
        ("Consumo-TUSD", "18,00", "9,00", "0,42000000"),
        ("Consumo-TE", "18,00", "7,20", "0,30000000"),
    ]
    assert "medidores" not in campos and "leitura_anterior" not in campos
    assert campos["consumo_kwh"] == "18,00"


@pytest.mark.parametrize(
    "linha",
    [
        _CONSUMO_TUSD.replace("Consumo-TUSD", "Consumo histórico"),
        _CONSUMO_TUSD.replace(" kWh ", " "),
        _CONSUMO_TUSD.rsplit(" ", 1)[0],
        "Consumo-TUSD 9,00",
    ],
)
def test_linha_nf3e_ambigua_nao_vira_item_sem_medidor(linha: str) -> None:
    campos = campos_lidos_por_ocr(f"CLASSIFICAÇÃO: B1 RESIDENCIAL\n{linha}")
    assert "itens" not in campos
