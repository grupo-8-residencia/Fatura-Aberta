"""Registro auditável e categoria dos achados do motor (#169).

Cada achado recebe a regra que o gerou, a conta feita e as limitações. Achados de nível B trazem
também a data em que a tabela oficial foi obtida. A categoria segue as cinco classes da análise
jurídico-regulatória (§12): o padrão vem dos valores (ver ``fa_contratos.categoria_derivada``), e
só dois casos são marcados explicitamente: leituras × consumo (A2), que pede verificação pelo
parecer enquanto não há dados de multiplicador ou medição, e o escopo fora do B1 da Neoenergia.
"""

from datetime import date
from decimal import Decimal

from fa_contratos import Achado, Categoria, RegistroAuditavel

_REGRAS_NIVEL_A: tuple[tuple[str, str], ...] = (
    ("Linha duplicada:", "A: linha repetida na fatura"),
    ("Linha:", "A3: quantidade x tarifa contra o valor da linha"),
    ("ICMS", "A: alíquota de ICMS impressa aplicada à base"),
    ("Parcela até 80 kWh", "A: parcela de até 80 kWh (regra tarifária do B1)"),
    ("Consumo medido", "A2: soma das diferenças de leitura ajustadas pelas constantes"),
    ("Total da fatura", "A1: soma das linhas contra o total informado"),
)
_LIMITACOES_NIVEL_A = ["Checagem feita só com os valores impressos na fatura informada"]
_LIMITACOES_NIVEL_B = [
    "Tarifa provisória da REH 3.614/2026 segue na tabela",
]


def _formatar_decimal(valor: Decimal, *, casas_max_zeros: int = 2) -> str:
    """Remove zeros à direita redundantes além do piso esperado sem truncar dígitos úteis."""
    texto = f"{valor:f}"
    if "." not in texto:
        return texto
    inteiro, frac = texto.split(".", 1)
    if len(frac) <= casas_max_zeros:
        return texto
    enxuto = frac.rstrip("0")
    if len(enxuto) < casas_max_zeros:
        enxuto = frac[:casas_max_zeros]
    return f"{inteiro}.{enxuto}" if enxuto else inteiro


def _calculo(achado: Achado) -> str | None:
    if achado.valor_esperado is None or achado.valor_cobrado is None:
        return None
    casas = 5 if achado.item == "Tarifa TUSD+TE" else 2
    esperado = _formatar_decimal(achado.valor_esperado, casas_max_zeros=casas)
    cobrado = _formatar_decimal(achado.valor_cobrado, casas_max_zeros=casas)
    return f"calculado = {esperado}; informado = {cobrado}"


def _regra_nivel_a(item: str) -> str:
    for prefixo, regra in _REGRAS_NIVEL_A:
        if item.startswith(prefixo):
            return regra
    return "A: checagem determinística"


def _divergente(achado: Achado) -> bool:
    return (
        not achado.abstencao
        and achado.valor_esperado is not None
        and achado.valor_cobrado is not None
        and achado.valor_esperado != achado.valor_cobrado
    )


def anotar_nivel_a(achados: list[Achado]) -> list[Achado]:
    anotados: list[Achado] = []
    for achado in achados:
        atualizacao: dict[str, object] = {
            "registro": RegistroAuditavel(
                regra_aplicada=_regra_nivel_a(achado.item),
                calculo=_calculo(achado),
                limitacoes=list(_LIMITACOES_NIVEL_A),
            )
        }
        if achado.item == "Consumo medido" and _divergente(achado):
            atualizacao["categoria"] = Categoria.VERIFICACAO_NECESSARIA
        anotados.append(achado.model_copy(update=atualizacao))
    return anotados


def anotar_nivel_b(achados: list[Achado], *, data_tabela: date) -> list[Achado]:
    anotados: list[Achado] = []
    for achado in achados:
        if achado.item == "Tarifa TUSD+TE":
            regra = "B1: TUSD+TE contra a Tarifa de Aplicação da tabela ANEEL"
        else:
            regra = "B: preço unitário sem tributos contra o acionamento mensal da ANEEL"
        anotados.append(
            achado.model_copy(
                update={
                    "registro": RegistroAuditavel(
                        regra_aplicada=regra,
                        calculo=_calculo(achado),
                        data_consulta=data_tabela,
                        limitacoes=(
                            list(_LIMITACOES_NIVEL_B)
                            if achado.item == "Tarifa TUSD+TE"
                            else ["O preço unitário não verifica o total nem o rateio do ciclo."]
                        ),
                    )
                }
            )
        )
    return anotados
