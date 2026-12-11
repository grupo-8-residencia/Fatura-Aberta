"""Parser de PDF: PDF sintético válido gera `Fatura` e nenhum dado pessoal sai dele."""

import logging
from collections.abc import Callable
from datetime import date
from decimal import Decimal

import pytest

from fa_contratos import Fatura
from fa_extracao import ErroExtracao, parse_pdf, parse_texto

LinhasFatura = Callable[[str], list[str]]


def test_pdf_sintetico_gera_fatura_valida(pdf_fatura: bytes) -> None:
    fatura = parse_pdf(pdf_fatura)

    assert Fatura.model_validate(fatura.model_dump()) == fatura
    assert fatura.distribuidora == "Neoenergia Brasília"
    assert fatura.grupo_tarifario == "B1"
    assert fatura.mes_referencia == date(2026, 6, 1)
    assert fatura.consumo_kwh == Decimal("120.00")
    assert fatura.bandeira == "Amarela"
    assert fatura.aliquota_icms == Decimal("0.12")
    assert fatura.base_icms == Decimal("119.40")
    assert fatura.valor_icms == Decimal("14.33")
    assert fatura.total == Decimal("130.40")


def test_pdf_sintetico_com_historico_e_sem_dados_pessoais(
    linhas_fatura: LinhasFatura, gerar_pdf: Callable[[list[str]], bytes], pii: dict[str, str]
) -> None:
    linhas = linhas_fatura("06/2026") + [
        "HISTÓRICO DE CONSUMO (kWh)",
        "04/2026 99,5",
        "05/2026 110,0",
    ]
    fatura = parse_pdf(gerar_pdf(linhas))
    assert [(h.mes_referencia, h.consumo_kwh) for h in fatura.historico_consumo] == [
        (date(2026, 4, 1), Decimal("99.5")),
        (date(2026, 5, 1), Decimal("110.0")),
    ]
    assert fatura.historico_consumo_parcial is False
    assert all(dado not in fatura.model_dump_json() for dado in pii.values())


def test_historico_ausente_ou_parcial_nao_impede_analise(linhas_fatura: LinhasFatura) -> None:
    base = linhas_fatura("06/2026")
    sem = parse_texto("\n".join(base))
    parcial = parse_texto(
        "\n".join(
            base
            + [
                "HISTÓRICO DE CONSUMO (kWh)",
                "04/2026 99,5",
                "05/2026 ilegível",
            ]
        )
    )
    assert sem.historico_consumo == [] and sem.historico_consumo_parcial is False
    assert [(h.mes_referencia, h.consumo_kwh) for h in parcial.historico_consumo] == [
        (date(2026, 4, 1), Decimal("99.5")),
    ]
    assert parcial.historico_consumo_parcial is True


def test_cabecalho_de_historico_repetido_nao_marca_parcial(linhas_fatura: LinhasFatura) -> None:
    linhas = linhas_fatura("06/2026") + [
        "HISTÓRICO DE CONSUMO (kWh)",
        "04/2026 99,5",
        "HISTÓRICO DE CONSUMO (kWh)",
        "05/2026 110,0",
    ]
    fatura = parse_texto("\n".join(linhas))
    assert [item.mes_referencia for item in fatura.historico_consumo] == [
        date(2026, 4, 1),
        date(2026, 5, 1),
    ]
    assert fatura.historico_consumo_parcial is False


def test_historicos_repetidos_com_valores_conflitantes_marcam_parcial(
    linhas_fatura: LinhasFatura,
) -> None:
    linhas = linhas_fatura("06/2026") + [
        "HISTÓRICO DE CONSUMO (kWh)",
        "04/2026 99,5",
        "HISTÓRICO DE CONSUMO (kWh)",
        "04/2026 100,0",
        "05/2026 110,0",
    ]
    fatura = parse_texto("\n".join(linhas))
    assert [(item.mes_referencia, item.consumo_kwh) for item in fatura.historico_consumo] == [
        (date(2026, 5, 1), Decimal("110.0")),
    ]
    assert fatura.historico_consumo_parcial is True


def test_leituras_vem_da_tabela_do_medidor_e_nao_das_datas(pdf_fatura: bytes) -> None:
    fatura = parse_pdf(pdf_fatura)

    assert fatura.leitura_anterior == Decimal("1000.00")
    assert fatura.leitura_atual == Decimal("1120.00")


def test_itens_com_quantidade_tarifa_e_credito_negativo(pdf_fatura: bytes) -> None:
    fatura = parse_pdf(pdf_fatura)

    assert [(i.descricao, i.valor) for i in fatura.itens] == [
        ("Consumo-TUSD", Decimal("60.00")),
        ("Consumo-TE", Decimal("56.40")),
        ("Acrés. Band. AMARELA", Decimal("3.00")),
        ("Ilum. Púb. Distrital", Decimal("12.00")),
        ("CREDITO-TESTE-01/02", Decimal("-1.00")),
    ]
    tusd = fatura.itens[0]
    assert (tusd.quantidade, tusd.unidade, tusd.tarifa) == (
        Decimal("120.00"),
        "kWh",
        Decimal("0.50000000"),
    )
    assert tusd.tarifa_sem_tributos == Decimal("0.42000000")
    assert sum(i.valor for i in fatura.itens) == fatura.total


def test_tributos_e_medidores_nao_viram_itens(pdf_fatura: bytes) -> None:
    descricoes = {i.descricao.lower() for i in parse_pdf(pdf_fatura).itens}

    assert not descricoes & {"pis", "cofins", "icms", "total"}
    assert not any("energia ativa" in d for d in descricoes)


@pytest.mark.parametrize(
    ("cobrancas", "esperada"),
    [
        (["Acrés. Band. AMARELA 3,00"], "Amarela"),
        (["Acrés. Band. VERMELHA PATAMAR 2 3,00"], "Vermelha 2"),
        (["Acrés. Band. VERMELHA 1,00 3,00"], "Vermelha"),
        (["Acrés. Band. ESCASSEZ HÍDRICA 3,00"], "Escassez Hídrica"),
        (["Acrés. Band. VERMELHA P1 3,00", "Acrés. Band. VERMELHA 1 4,00"], "Vermelha 1"),
        (["Acrés. Band. VERMELHA P1 3,00", "Acrés. Band. AMARELA 4,00"], None),
        (["Acrés. Band. 3,00", "Acrés. Band. AMARELA 4,00"], None),
        (["Acrés. Band. 3,00"], None),
        ([], "Verde"),
    ],
)
def test_bandeira_prefere_cobranca_explicita_ao_aviso_vigente(
    linhas_fatura: LinhasFatura, cobrancas: list[str], esperada: str | None
) -> None:
    linhas = [
        linha
        for linha in linhas_fatura("06/2026")
        if not linha.startswith("Acrés.") and "bandeira em vigor" not in linha
    ]
    linhas += cobrancas + ["Na data da leitura a bandeira em vigor é a Verde."]

    assert parse_texto("\n".join(linhas)).bandeira == esperada


def test_consumo_soma_as_linhas_do_medidor(linhas_fatura: LinhasFatura) -> None:
    linhas = [
        "1234567890 Energia Ativa Único 1.000,00 1.050,00 1,00000 50,00"
        if linha.endswith("1.120,00 1,00000 120,00")
        else linha
        for linha in linhas_fatura("06/2026")
    ]

    assert parse_texto("\n".join(linhas)).consumo_kwh == Decimal("50.00")


def test_nenhum_dado_pessoal_sai_do_parser(
    pdf_fatura: bytes, pii: dict[str, str], caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.DEBUG):
        fatura = parse_pdf(pdf_fatura)

    saida = fatura.model_dump_json() + caplog.text
    for dado in pii.values():
        assert dado not in saida


def test_erros_nao_vazam_dados_pessoais(pii: dict[str, str], linhas_fatura: LinhasFatura) -> None:
    linhas = [linha for linha in linhas_fatura("06/2026") if "Energia Ativa" not in linha]

    with pytest.raises(ErroExtracao) as erro:
        parse_texto("\n".join(linhas))

    for dado in pii.values():
        assert dado not in str(erro.value)


def test_campo_obrigatorio_ausente(linhas_fatura: LinhasFatura) -> None:
    linhas = [linha for linha in linhas_fatura("06/2026") if "TOTAL A PAGAR" not in linha]

    with pytest.raises(ErroExtracao, match="total"):
        parse_texto("\n".join(linhas))


def test_mes_de_referencia_ausente(linhas_fatura: LinhasFatura) -> None:
    linhas = [linha for linha in linhas_fatura("06/2026") if "REF:" not in linha]

    with pytest.raises(ErroExtracao, match="referência"):
        parse_texto("\n".join(linhas))


def test_distribuidora_fora_do_escopo(linhas_fatura: LinhasFatura) -> None:
    linhas = [
        "EQUATORIAL GOIÁS DISTRIBUIDORA DE ENERGIA S.A" if "NEOENERGIA" in linha else linha
        for linha in linhas_fatura("06/2026")
    ]

    with pytest.raises(ErroExtracao, match="fora do escopo"):
        parse_texto("\n".join(linhas))


def test_grupo_tarifario_fora_do_b1(linhas_fatura: LinhasFatura) -> None:
    linhas = [
        "CLASSIFICAÇÃO: B3 DEMAIS CLASSES" if "CLASSIFICAÇÃO" in linha else linha
        for linha in linhas_fatura("06/2026")
    ]

    with pytest.raises(ErroExtracao, match="B1"):
        parse_texto("\n".join(linhas))


def test_valor_invalido_no_contrato_nao_repete_o_valor(linhas_fatura: LinhasFatura) -> None:
    linhas = [
        "ICMS 119,40 250,00 14,33" if linha.startswith("ICMS") else linha
        for linha in linhas_fatura("06/2026")
    ]

    with pytest.raises(ErroExtracao, match="aliquota_icms") as erro:
        parse_texto("\n".join(linhas))

    assert "250" not in str(erro.value)


def test_pdf_corrompido() -> None:
    with pytest.raises(ErroExtracao, match="ilegível"):
        parse_pdf(b"isto nao e um pdf")


def test_endereco_com_numero_decimal_nao_vira_linha(linhas_fatura: LinhasFatura) -> None:
    linhas = [
        "QUADRA 99 CONJUNTO Z CASA 7,00" if linha.startswith("QUADRA") else linha
        for linha in linhas_fatura("06/2026")
    ]
    fatura = parse_texto("\n".join(linhas))
    assert all("QUADRA" not in i.descricao for i in fatura.itens)
    assert sum(i.valor for i in fatura.itens) == Decimal("130.40")


@pytest.mark.parametrize(
    "rotulo", ["TOTAL A PAGAR (R$)", "TOTAL A PAGAR R$:", "TOTAL DA FATURA (R$)"]
)
def test_total_impresso_com_unidade_nao_duplica_cobrancas(
    linhas_fatura: LinhasFatura, rotulo: str
) -> None:
    linhas = linhas_fatura("06/2026")
    linhas.append(f"{rotulo} 130,40")
    itens = parse_texto("\n".join(linhas)).itens
    assert sum(item.valor for item in itens) == Decimal("130.40")
    assert all(not item.descricao.lower().startswith("total") for item in itens)
