"""Adicional unitário de bandeira no mês de referência, sem presumir o rateio do ciclo."""

import csv
import hashlib
import io
import re
from calendar import monthrange
from datetime import date
from decimal import Decimal
from functools import lru_cache
from pathlib import Path

from pydantic import HttpUrl

from fa_contratos import Achado, Citacao, Fatura, Nivel

DATA_CONSULTA_BANDEIRAS = date(2026, 12, 10)
_PASTA = Path(__file__).resolve().parents[4] / "dados" / "tarifas"
_FONTE = HttpUrl(
    "https://dadosabertos.aneel.gov.br/dataset/bandeiras-tarifarias/resource/"
    "0591b8f6-fe54-437b-b72b-1aa2efd46e42"
)
_LINHA = re.compile(
    r"(?:adicional\s+bandeira|acr[eé]sc?\.?\s*band\.?|bandeira(?:\s+tarif[aá]ria)?)\s+"
    r"(verde|amarela|vermelha\s+(?:p(?:atamar)?\s*)?[12])",
    re.IGNORECASE,
)


@lru_cache(maxsize=1)
def _acionamentos() -> dict[date, tuple[str, Decimal, HttpUrl]]:
    meses: dict[date, tuple[str, Decimal, HttpUrl]] = {}
    for arquivo in ("bandeira-tarifaria-acionamento.csv", "bandeiras-comunicados.csv"):
        conteudo = (_PASTA / arquivo).read_bytes()
        if arquivo == "bandeira-tarifaria-acionamento.csv":
            sha256 = hashlib.sha256(conteudo).hexdigest()
            if sha256 != "af60b1a14ae28f01d1851407ee08ccf4cfd21117c5218a1f125d77497701bc39":
                raise ValueError("Integridade do histórico de acionamentos da ANEEL inválida.")
        for linha in csv.DictReader(io.StringIO(conteudo.decode("utf-8-sig")), delimiter=";"):
            mes = date.fromisoformat(linha["DatCompetencia"])
            cor = linha["NomBandeiraAcionada"].casefold()
            preco = Decimal(linha["VlrAdicionalBandeira"].replace(",", ".")) / 1000
            if mes in meses and meses[mes][:2] != (cor, preco):
                raise ValueError(f"Referências de bandeira conflitantes para {mes:%m/%Y}.")
            meses[mes] = (cor, preco, HttpUrl(linha["URL"]) if "URL" in linha else _FONTE)
    return meses


def _patamar(nome: str) -> str:
    return re.sub(r"vermelha\s+(?:p(?:atamar)?\s*)?([12])", r"vermelha p\1", nome.casefold())


def conferir_preco_bandeira(fatura: Fatura, *, tarifa_especial: bool) -> Achado:
    mes = fatura.mes_referencia.replace(day=1)
    data = mes.strftime("%m/%Y")
    referencia = _acionamentos().get(mes)
    if referencia is None:
        return Achado(
            item="Bandeira tarifária",
            nivel=Nivel.B,
            abstencao=True,
            descricao=f"O acionamento de {data} não consta nas referências consultadas. "
            "O preço por kWh e o total de bandeira ficam sem conclusão.",
        )

    cor, preco, fonte = referencia
    citacao = Citacao(
        ato="ANEEL — Acionamento das bandeiras tarifárias",
        dispositivo=(
            f"Bandeira e adicional de {data} (consulta em {DATA_CONSULTA_BANDEIRAS.isoformat()})"
        ),
        vigencia_inicio=mes,
        vigencia_fim=mes.replace(day=monthrange(mes.year, mes.month)[1]),
        url=fonte,
    )
    preco_br = format(preco, "f").replace(".", ",")
    contexto = (
        f"A ANEEL publicou a bandeira {cor} para {data}, "
        f"com adicional de R$ {preco_br}/kWh sem tributos. "
    )
    limite = (
        "O total e o rateio do ciclo dependem do consumo de cada período e ficam sem conclusão."
    )
    itens = [i for i in fatura.itens if "band" in i.descricao.casefold()]
    if len(itens) == 1 and not tarifa_especial:
        item = itens[0]
        linha = _LINHA.fullmatch(item.descricao.strip())
        if (
            linha
            and _patamar(linha[1]) == cor
            and (not fatura.bandeira or _patamar(fatura.bandeira.strip()) == cor)
            and (item.unidade or "").casefold() == "kwh"
            and item.tarifa_sem_tributos is not None
            and item.tarifa_sem_tributos >= 0
            and (
                item.tarifa_sem_tributos == preco
                or len(format(item.tarifa_sem_tributos, "f").partition(".")[2])
                >= len(format(preco.normalize(), "f").partition(".")[2])
            )
        ):
            coincide = item.tarifa_sem_tributos == preco
            comparacao = "coincide com" if coincide else "difere de"
            informado_br = format(item.tarifa_sem_tributos, "f").replace(".", ",")
            return Achado(
                item="Bandeira tarifária",
                nivel=Nivel.B,
                citacoes=[citacao],
                valor_esperado=preco,
                valor_cobrado=item.tarifa_sem_tributos,
                descricao=contexto + f"O preço unitário informado para esse patamar "
                f"(R$ {informado_br}/kWh) {comparacao} sua referência mensal. " + limite,
            )
    return Achado(
        item="Bandeira tarifária",
        nivel=Nivel.B,
        citacoes=[citacao],
        abstencao=True,
        descricao=contexto + "Para comparar o preço, identifique uma linha convencional em kWh com "
        "o patamar do mês e a tarifa sem tributos com a precisão da referência. " + limite,
    )
