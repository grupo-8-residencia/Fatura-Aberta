"""Motor determinístico de evidência nível A.

As regras abaixo só comparam valores presentes na própria fatura. Elas não
consultam tarifa externa nem emitem conclusão jurídica.
"""

from decimal import ROUND_HALF_UP, Decimal

from fa_contratos import Achado, Categoria, Fatura, Medidor, Nivel
from fa_motor.gerador import (
    CAMINHO_PADRAO_SINTETICAS,
    PASTA_SINTETICAS,
    QUANTIDADE_PADRAO,
    SEMENTE_PADRAO,
    TIPOS_ERRO_NIVEL_A,
    RegistroSintetico,
    TipoErroNivelA,
    gerar_conjunto_sintetico_v0,
    gerar_fatura_sintetica_valida,
    gravar_conjunto_sintetico_v0,
    injetar_erro_nivel_a,
)
from fa_motor.nivel_b import (
    CAMINHO_PADRAO_PROVENIENCIA,
    PASTA_TARIFAS,
    VALORES_BANDEIRA_ANEEL_KWH,
    LinhaTarifaAneel,
    ProvenienciaTarifas,
    TabelaTarifasVersionada,
    analisar_nivel_b,
    analisar_nivel_b_api,
    carregar_tabela_tarifas_versionada,
    checar_bandeira,
    checar_tusd_te,
    construir_citacao_proveniencia,
    construir_citacao_tabela,
    obter_tarifa_aplicacao_b1,
)
from fa_motor.registro import anotar_nivel_a

__version__ = "0.1.0"
FRENTE = "F3"

CENTAVO = Decimal("0.01")

# LIMITE_PARCELA_ATE_80_KWH = 80 kWh:
# - Fonte normativa de referência: Lei Federal nº 12.212, de 20/01/2010, art. 1º, § 4º
#   (com redação dada pela Medida Provisória nº 1.300, de 21/05/2025, convertida na
#   Lei nº 15.235, de 08/10/2025), regulamentada pela REN ANEEL nº 1.147, de 14/10/2025,
#   e refletida nas subclasses "Residencial Tarifa Social – faixa 01" e
#   "Residencial Desconto Social – faixa 01" da planilha ANEEL versionada
#   (REH ANEEL nº 3.542, de 21/10/2025, e REH ANEEL nº 3.614, de 22/10/2026;
#   dados/tarifas/aneel_neoenergia_brasilia_b1_2026.xlsx, obtida em 2026-10-29).
# - Classificação no projeto: PARÂMETRO DO PROJETO no nível A (a transcrição literal da
#   Lei nº 12.212/2010 e da REN 1.147/2025 segue como "A verificar" em
#   dados/normas/README.md; o motor usa 80 kWh apenas para conferir a decomposição
#   aritmética entre a 1ª faixa e a faixa excedente quando discriminadas na fatura).
LIMITE_PARCELA_ATE_80_KWH = Decimal("80")

# ALIQUOTA_ICMS_MAXIMA_B1 = 0,25 (25%):
# - Referência histórica: Lei Distrital nº 1.254, de 08/11/1996, art. 18, inciso II
#   (alíquota seletiva histórica de até 25% para energia elétrica residencial no DF),
#   posteriormente limitada à alíquota modal interna pela Lei Complementar Federal
#   nº 194, de 23/06/2022, e pela Lei Distrital nº 7.326, de 20/10/2023 (20% a partir de
#   01/01/2024).
# - Classificação no projeto: PARÂMETRO DO PROJETO (não há norma tributária de ICMS
#   transcrita e conferida em dados/normas/corpus_b1.json; o valor 0,25 é mantido como
#   parâmetro heurístico do projeto para acomodar as faturas sintéticas do benchmark com
#   alíquotas de 12%, 20% e 25% e detectar anomalias sintéticas acima dessa faixa quando
#   a fatura informa apenas aliquota_icms sem linha discriminada do imposto).
ALIQUOTA_ICMS_MAXIMA_B1 = Decimal("0.25")

FONTES_CONSTANTES_MOTOR: dict[str, dict[str, str]] = {
    "LIMITE_PARCELA_ATE_80_KWH": {
        "valor": "80",
        "classificacao": "parametro_do_projeto",
        "fonte": (
            "Lei Federal nº 12.212/2010, art. 1º, § 4º (redação da MP nº 1.300/2025, "
            "convertida na Lei nº 15.235/2025); REN ANEEL nº 1.147/2025; "
            "REH ANEEL nº 3.542/2025 e REH ANEEL nº 3.614/2026 "
            "(dados/tarifas/aneel_neoenergia_brasilia_b1_2026.xlsx)"
        ),
        "data_fonte": (
            "2025-10-08 (Lei 15.235/2025) / 2025-10-14 (REN 1.147/2025) / "
            "2026-10-29 (planilha ANEEL)"
        ),
        "observacao": (
            "Marcada como parâmetro do projeto no nível A porque a transcrição literal da "
            "Lei nº 12.212/2010 e da REN 1.147/2025 segue como 'A verificar' em "
            "dados/normas/README.md."
        ),
    },
    "ALIQUOTA_ICMS_MAXIMA_B1": {
        "valor": "0.25",
        "classificacao": "parametro_do_projeto",
        "fonte": (
            "Parâmetro do projeto para o benchmark sintético (referência histórica: "
            "Lei Distrital nº 1.254/1996, art. 18, II; alíquota modal interna do DF "
            "alterada para 20% pela Lei Distrital nº 7.326/2023 após a LC nº 194/2022)"
        ),
        "data_fonte": (
            "1996-11-08 (Lei Distrital 1.254/1996) / "
            "2023-10-20 (Lei Distrital 7.326/2023, vigência 2024-01-01)"
        ),
        "observacao": (
            "Marcada como parâmetro do projeto porque não há norma estadual/distrital de "
            "ICMS conferida em dados/normas/corpus_b1.json; preserva compatibilidade com "
            "faturas sintéticas (12%, 20% e 25%) quando não há linha de ICMS discriminada."
        ),
    },
    "VALORES_BANDEIRA_ANEEL_KWH": {
        "valor": "verde=0.00000, amarela=0.01885, vermelha_1=0.04463, vermelha_2=0.07877",
        "classificacao": "parametro_do_projeto",
        "fonte": (
            "Resolução Homologatória ANEEL nº 3.316, de 26 de março de 2024 "
            "(R$ 18,85/MWh, R$ 44,63/MWh e R$ 78,77/MWh, convertidos para R$/kWh)"
        ),
        "data_fonte": "2024-03-26 (vigência 2024-04-01)",
        "observacao": (
            "Marcada como parâmetro de referência do projeto porque a planilha exportada "
            "em dados/tarifas/aneel_neoenergia_brasilia_b1_2026.xlsx não traz coluna de "
            "bandeira tarifária (ver dados/tarifas/README.md) e a REH 3.316/2024 segue "
            "como 'A verificar' em dados/normas/README.md."
        ),
    },
}

_TERMOS_PARCELA_80 = (
    "80 kwh",
    "80kwh",
    "até 80",
    "ate 80",
    "faixa 01",
    "faixa 1",
    "1ª faixa",
    "primeira faixa",
    "tarifa social",
    "desconto social",
    "baixa renda",
)
_TERMOS_EXCEDENTE_80 = (
    "acima de 80",
    "excedente",
    "faixa 02",
    "faixa 2",
    "2ª faixa",
    "segunda faixa",
)
_TERMOS_NAO_TRIBUTAVEIS_ICMS = (
    "ilum",
    "cip",
    "cosip",
    "contribui",
    "multa",
    "juros",
    "correção",
    "correcao",
)


def _arredondar_moeda(valor: Decimal) -> Decimal:
    return valor.quantize(CENTAVO, rounding=ROUND_HALF_UP)


def _reais(valor: Decimal) -> str:
    return f"{valor:.2f}".replace(".", ",")


def _eh_item_icms(descricao: str) -> bool:
    texto = descricao.strip().lower()
    return texto == "icms" or texto.startswith("icms ") or " icms" in texto


def _eh_item_isento_icms(descricao: str) -> bool:
    texto = descricao.strip().lower()
    return any(termo in texto for termo in _TERMOS_NAO_TRIBUTAVEIS_ICMS)


def _eh_item_excedente_80(descricao: str) -> bool:
    texto = descricao.strip().lower()
    return any(termo in texto for termo in _TERMOS_EXCEDENTE_80)


def _eh_item_parcela_80(descricao: str) -> bool:
    texto = descricao.strip().lower()
    if _eh_item_excedente_80(texto):
        return False
    return any(termo in texto for termo in _TERMOS_PARCELA_80)


def checar_linhas(fatura: Fatura) -> list[Achado]:
    """Confere o produto ``quantidade × tarifa`` em cada linha e identifica duplicidades."""
    achados: list[Achado] = []
    vistos: set[tuple[str, Decimal | None, Decimal | None, Decimal]] = set()

    for item in fatura.itens:
        chave = (item.descricao.strip().lower(), item.quantidade, item.tarifa, item.valor)
        if chave in vistos:
            achados.append(
                Achado(
                    item=f"Linha duplicada: {item.descricao}",
                    nivel=Nivel.A,
                    descricao=(
                        f"A linha '{item.descricao}' aparece duplicada com o mesmo valor na fatura."
                    ),
                    valor_esperado=Decimal("0.00"),
                    valor_cobrado=item.valor,
                )
            )
            continue
        vistos.add(chave)

        if _eh_item_icms(item.descricao):
            continue

        if item.quantidade is not None and item.tarifa is not None:
            if item.quantidade < 0:
                achados.append(
                    Achado(
                        item=f"Linha: {item.descricao}",
                        nivel=Nivel.A,
                        descricao=(
                            f"A linha '{item.descricao}' apresenta quantidade negativa; "
                            "a conferência foi interrompida."
                        ),
                        abstencao=True,
                    )
                )
                continue

            calculado = _arredondar_moeda(item.quantidade * item.tarifa)
            cobrado = _arredondar_moeda(item.valor)
            confere = calculado == cobrado
            esperado = item.valor if confere else calculado
            achados.append(
                Achado(
                    item=f"Linha: {item.descricao}",
                    nivel=Nivel.A,
                    descricao=(
                        f"O valor da linha '{item.descricao}' confere com o produto "
                        "entre quantidade e tarifa."
                        if confere
                        else (
                            "Considerando exclusivamente o consumo faturado e a tarifa unitária "
                            "informados nesta linha, o resultado matemático é "
                            f"R$ {_reais(calculado)}. "
                            "Esse valor difere do total apresentado na linha, cuja composição pode "
                            "envolver outros componentes."
                        )
                    ),
                    valor_esperado=esperado,
                    valor_cobrado=item.valor,
                )
            )
        elif (item.quantidade is None) != (item.tarifa is None) and not _eh_item_parcela_80(
            item.descricao
        ):
            achados.append(
                Achado(
                    item=f"Linha: {item.descricao}",
                    nivel=Nivel.A,
                    descricao=(
                        f"A linha '{item.descricao}' não informa simultaneamente quantidade "
                        "e tarifa para conferência do valor."
                    ),
                    abstencao=True,
                )
            )

    return achados


def checar_icms(fatura: Fatura) -> list[Achado]:
    """Confere o ICMS impresso. A tabela de tributos não entra na soma dos itens."""
    aliquota = fatura.aliquota_icms
    base = fatura.base_icms
    valor = fatura.valor_icms
    if base is None and valor is None:
        # Faturas legadas podem representar o ICMS como uma linha de cobrança.
        itens_icms = [item for item in fatura.itens if _eh_item_icms(item.descricao)]
        if len(itens_icms) == 1:
            item = itens_icms[0]
            base, valor = item.quantidade, item.valor
            if aliquota is None and item.tarifa is not None:
                aliquota = item.tarifa / 100 if item.tarifa > 1 else item.tarifa

            if base is None:
                tributaveis = [
                    i.valor
                    for i in fatura.itens
                    if not _eh_item_icms(i.descricao)
                    and not _eh_item_isento_icms(i.descricao)
                    and i.valor > 0
                ]
                if tributaveis:
                    base = sum(tributaveis, start=Decimal(0))
        elif not itens_icms:
            if aliquota is None:
                return []
            if aliquota > ALIQUOTA_ICMS_MAXIMA_B1:
                return [
                    Achado(
                        item="ICMS",
                        nivel=Nivel.A,
                        descricao=(
                            "A alíquota impressa supera o parâmetro de verificação do "
                            "projeto. Confira a base de cálculo e o valor do imposto."
                        ),
                        valor_esperado=ALIQUOTA_ICMS_MAXIMA_B1,
                        valor_cobrado=aliquota,
                        categoria=Categoria.VERIFICACAO_NECESSARIA,
                    )
                ]

    if base is None or valor is None or aliquota is None or not 0 <= aliquota <= 1:
        return [
            Achado(
                item="ICMS",
                nivel=Nivel.A,
                descricao=(
                    "A base de cálculo, o valor e a alíquota impressos precisam estar "
                    "identificados para conferir o cálculo do ICMS."
                ),
                abstencao=True,
            )
        ]

    calculado = _arredondar_moeda(base * aliquota)
    confere = calculado == _arredondar_moeda(valor)
    return [
        Achado(
            item="ICMS",
            nivel=Nivel.A,
            descricao=(
                "O valor do ICMS confere com a aplicação da alíquota impressa "
                "sobre a base de cálculo."
                if confere
                else "O valor do ICMS difere do cálculo com a alíquota e a base impressas."
            ),
            valor_esperado=valor if confere else calculado,
            valor_cobrado=valor,
        )
    ]


def checar_parcela_ate_80_kwh(fatura: Fatura) -> list[Achado]:
    """Confere a parcela de consumo até 80 kWh conforme elegibilidade e limite da faixa."""
    itens_parcela = [item for item in fatura.itens if _eh_item_parcela_80(item.descricao)]
    itens_excedente = [item for item in fatura.itens if _eh_item_excedente_80(item.descricao)]

    if not itens_parcela and not itens_excedente:
        return []

    elegivel_b1 = fatura.grupo_tarifario.strip().upper() == "B1"
    if not elegivel_b1:
        item_ref = itens_parcela[0] if itens_parcela else itens_excedente[0]
        cobrado = item_ref.quantidade if item_ref.quantidade is not None else item_ref.valor
        return [
            Achado(
                item="Parcela até 80 kWh",
                nivel=Nivel.A,
                descricao=(
                    "A parcela até 80 kWh é aplicável apenas ao subgrupo residencial B1; "
                    "a fatura informa grupo tarifário não elegível."
                ),
                valor_esperado=Decimal("0"),
                valor_cobrado=cobrado,
            )
        ]

    if not itens_parcela:
        return [
            Achado(
                item="Parcela até 80 kWh",
                nivel=Nivel.A,
                descricao=(
                    "A fatura apresenta faixa excedente sem discriminar a parcela até 80 kWh."
                ),
                abstencao=True,
            )
        ]

    for item in itens_parcela:
        if item.quantidade is None:
            return [
                Achado(
                    item="Parcela até 80 kWh",
                    nivel=Nivel.A,
                    descricao=(
                        "A linha da parcela até 80 kWh não informa a quantidade em kWh "
                        "para conferência."
                    ),
                    abstencao=True,
                )
            ]

    esperado_parcela = min(fatura.consumo_kwh, LIMITE_PARCELA_ATE_80_KWH)
    for item in itens_parcela:
        assert item.quantidade is not None
        if item.quantidade != esperado_parcela:
            return [
                Achado(
                    item="Parcela até 80 kWh",
                    nivel=Nivel.A,
                    descricao=(
                        "A quantidade faturada na parcela até 80 kWh não confere com o "
                        "limite de até 80 kWh do consumo medido."
                    ),
                    valor_esperado=esperado_parcela,
                    valor_cobrado=item.quantidade,
                )
            ]

    if itens_excedente:
        esperado_excedente = max(fatura.consumo_kwh - LIMITE_PARCELA_ATE_80_KWH, Decimal("0"))
        for item_exc in itens_excedente:
            if item_exc.quantidade is None:
                return [
                    Achado(
                        item="Parcela até 80 kWh",
                        nivel=Nivel.A,
                        descricao=(
                            "A linha da faixa excedente a 80 kWh não informa a quantidade em kWh."
                        ),
                        abstencao=True,
                    )
                ]
            if item_exc.quantidade != esperado_excedente:
                return [
                    Achado(
                        item="Parcela até 80 kWh",
                        nivel=Nivel.A,
                        descricao=(
                            "A soma entre a parcela até 80 kWh e a faixa excedente não "
                            "confere com o consumo informado."
                        ),
                        valor_esperado=fatura.consumo_kwh,
                        valor_cobrado=esperado_parcela + item_exc.quantidade,
                    )
                ]

    quantidade_confirmada = itens_parcela[0].quantidade
    assert quantidade_confirmada is not None
    return [
        Achado(
            item="Parcela até 80 kWh",
            nivel=Nivel.A,
            descricao=(
                "A quantidade faturada na parcela até 80 kWh confere com o limite "
                "aplicável ao consumo informado."
            ),
            valor_esperado=quantidade_confirmada,
            valor_cobrado=quantidade_confirmada,
        )
    ]


def _enxugar_decimal(valor: Decimal, *, casas_referencia: int = 0) -> Decimal:
    """Remove zeros finais artificiais de multiplicações sem arredondar casas significativas."""
    normalizado = valor.normalize()
    exp_atual = normalizado.as_tuple().exponent
    if not isinstance(exp_atual, int):
        return valor
    casas_sig = max(0, -exp_atual)
    casas_alvo = max(casas_sig, casas_referencia)
    if casas_alvo == 0:
        return normalizado.quantize(Decimal("1"))
    return normalizado.quantize(Decimal(1).scaleb(-casas_alvo))


def _checar_consumo(fatura: Fatura) -> Achado:
    medidores = fatura.medidores
    if not medidores:
        if fatura.leitura_anterior is None or fatura.leitura_atual is None:
            return Achado(
                item="Consumo medido",
                nivel=Nivel.A,
                descricao="Confira as duas leituras na fatura para recompor o consumo.",
                abstencao=True,
            )
        # O contrato legado conserva o caso de uma leitura manual sem multiplicador.
        if min(fatura.leitura_anterior, fatura.leitura_atual) < 0:
            return Achado(
                item="Consumo medido",
                nivel=Nivel.A,
                descricao="Confira as leituras informadas antes de recompor o consumo.",
                abstencao=True,
            )
        medidores = [
            Medidor(
                leitura_anterior=fatura.leitura_anterior,
                leitura_atual=fatura.leitura_atual,
                constante=Decimal(1),
            )
        ]

    if any(m.leitura_atual < m.leitura_anterior for m in medidores):
        return Achado(
            item="Consumo medido",
            nivel=Nivel.A,
            descricao=(
                "Ao menos um medidor tem leituras em ordem decrescente. "
                "Pode ser necessário verificar troca ou virada do medidor."
            ),
            abstencao=True,
        )

    calculado_bruto = sum(
        ((m.leitura_atual - m.leitura_anterior) * m.constante for m in medidores),
        start=Decimal(0),
    )
    exp_ref = fatura.consumo_kwh.as_tuple().exponent
    casas_ref = min(max(0, -exp_ref), 2) if isinstance(exp_ref, int) else 0
    calculado = _enxugar_decimal(calculado_bruto, casas_referencia=casas_ref)
    return Achado(
        item="Consumo medido",
        nivel=Nivel.A,
        descricao=(
            "As diferenças de leitura, ajustadas pelas constantes dos medidores, "
            "conferem com o consumo informado."
            if calculado == fatura.consumo_kwh
            else "O consumo calculado pelas leituras e constantes difere do valor informado. "
            "Confira se o documento informa troca de medidor ou outro critério de faturamento."
        ),
        valor_esperado=calculado,
        valor_cobrado=fatura.consumo_kwh,
    )


def analisar_nivel_a(fatura: Fatura) -> list[Achado]:
    """Produz achados reproduzíveis a partir de uma ``Fatura`` estruturada."""
    achados = [_checar_consumo(fatura)]
    if fatura.itens:
        soma_itens = sum((item.valor for item in fatura.itens), start=Decimal("0"))
        achados.append(
            Achado(
                item="Total da fatura",
                nivel=Nivel.A,
                descricao=(
                    "A soma dos itens listados confere com o total informado."
                    if soma_itens == fatura.total
                    else (
                        "A soma dos itens listados difere do total informado; podem existir "
                        "componentes não identificados no documento."
                    )
                ),
                valor_esperado=soma_itens,
                valor_cobrado=fatura.total,
            )
        )
        achados.extend(checar_linhas(fatura))
    achados.extend(checar_icms(fatura))
    achados.extend(checar_parcela_ate_80_kwh(fatura))
    return anotar_nivel_a(achados)


__all__ = [
    "ALIQUOTA_ICMS_MAXIMA_B1",
    "CAMINHO_PADRAO_PROVENIENCIA",
    "CAMINHO_PADRAO_SINTETICAS",
    "FONTES_CONSTANTES_MOTOR",
    "FRENTE",
    "LIMITE_PARCELA_ATE_80_KWH",
    "LinhaTarifaAneel",
    "PASTA_SINTETICAS",
    "PASTA_TARIFAS",
    "ProvenienciaTarifas",
    "QUANTIDADE_PADRAO",
    "RegistroSintetico",
    "SEMENTE_PADRAO",
    "TIPOS_ERRO_NIVEL_A",
    "TabelaTarifasVersionada",
    "TipoErroNivelA",
    "VALORES_BANDEIRA_ANEEL_KWH",
    "analisar_nivel_a",
    "analisar_nivel_b",
    "analisar_nivel_b_api",
    "carregar_tabela_tarifas_versionada",
    "checar_bandeira",
    "checar_icms",
    "checar_linhas",
    "checar_parcela_ate_80_kwh",
    "checar_tusd_te",
    "construir_citacao_proveniencia",
    "construir_citacao_tabela",
    "gerar_conjunto_sintetico_v0",
    "gerar_fatura_sintetica_valida",
    "gravar_conjunto_sintetico_v0",
    "injetar_erro_nivel_a",
    "obter_tarifa_aplicacao_b1",
]
