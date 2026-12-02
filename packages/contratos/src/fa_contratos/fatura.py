"""Fatura de energia elétrica residencial (grupo B1) já extraída e estruturada.

PRIVACIDADE: este contrato **não** tem campos para nome, endereço nem número da instalação.
Dados pessoais são descartados na extração (F4) e nunca trafegam entre as frentes.
"""

import re
import unicodedata
from datetime import date
from decimal import Decimal

from pydantic import Field

from fa_contratos.base import ModeloBase


def distribuidora_brasilia(nome: str) -> bool:
    texto = "".join(c for c in unicodedata.normalize("NFKD", nome) if not unicodedata.combining(c))
    return (
        re.fullmatch(
            r"neoenergia(?:\s+distribuicao)?\s+(?:brasilia|df)(?:\s+s\.?/?a\.?)?(?:\s*-?\s*df)?",
            texto.strip(),
            re.IGNORECASE,
        )
        is not None
    )


class Medidor(ModeloBase):
    """Linha de energia ativa, sem número de instalação nem identificação do aparelho."""

    leitura_anterior: Decimal = Field(ge=0)
    leitura_atual: Decimal = Field(ge=0)
    constante: Decimal = Field(gt=0)


class ItemFatura(ModeloBase):
    """Uma linha cobrada na fatura."""

    descricao: str = Field(min_length=1)
    quantidade: Decimal | None = None
    unidade: str | None = None
    tarifa: Decimal | None = Field(
        default=None, description="Preço unitário de faturamento com tributos."
    )
    tarifa_sem_tributos: Decimal | None = Field(
        default=None, description="Tarifa unitária sem tributos para a comparação regulatória."
    )
    valor: Decimal


class Fatura(ModeloBase):
    """Dados mínimos de uma fatura para a checagem de nível A."""

    distribuidora: str = Field(min_length=1)
    grupo_tarifario: str = "B1"
    mes_referencia: date = Field(description="Primeiro dia do mês de referência.")
    leitura_anterior: Decimal | None = None
    leitura_atual: Decimal | None = None
    medidores: list[Medidor] = Field(default_factory=list)
    consumo_kwh: Decimal = Field(ge=0)
    bandeira: str | None = None
    aliquota_icms: Decimal | None = Field(
        default=None, ge=0, le=1, description="Alíquota impressa na fatura, em fração (0,20 = 20%)."
    )
    base_icms: Decimal | None = None
    valor_icms: Decimal | None = None
    itens: list[ItemFatura] = Field(default_factory=list)
    total: Decimal
