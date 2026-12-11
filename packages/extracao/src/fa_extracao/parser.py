"""Parser de PDF de fatura para o contrato `Fatura`."""

import logging
import re
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

from pydantic import ValidationError

from fa_contratos import Fatura, ItemFatura, Medidor, distribuidora_brasilia
from fa_extracao.anonimizacao import MARCA, anonimizar
from fa_extracao.erros import ErroExtracao, ForaDoEscopo
from fa_extracao.historico import extrair_historico_texto
from fa_extracao.layouts import MES_REFERENCIA, Layout, escolher_layout
from fa_extracao.pdf import extrair_texto

log = logging.getLogger(__name__)

_NUMERO = r"\d[\d.]*,\d+-?"
# Linha de item: descrição, unidade opcional e só números depois (crédito termina em "-").
_LINHA_ITEM = re.compile(
    rf"(?im)^[ \t]*(?P<desc>[A-Za-zÀ-ÿ][^\n]*?)[ \t]+(?P<unid>kWh)?[ \t]*"
    rf"(?P<nums>(?:{_NUMERO}[ \t]*)+)$"
)
# Linhas que têm só números mas não são itens da fatura (tributos e totais).
_NAO_ITENS = {"pis", "cofins", "icms", "total", "total a pagar", "total da fatura"}


def _decimal(bruto: str) -> Decimal:
    """Converte número no formato brasileiro (1.234,56 ou 0,88-) em `Decimal`."""
    negativo = bruto.endswith("-")
    try:
        valor = Decimal(bruto.rstrip("-").replace(".", "").replace(",", "."))
    except InvalidOperation as erro:
        raise ErroExtracao("Número em formato inválido.") from erro
    return -valor if negativo else valor


def _mes_referencia(texto: str) -> date:
    achado = MES_REFERENCIA.search(texto)
    if achado is None:
        raise ErroExtracao("Mês de referência não encontrado.")
    try:
        return date(int(achado.group(2)), int(achado.group(1)), 1)
    except ValueError as erro:
        raise ErroExtracao("Mês de referência inválido.") from erro


def _obrigatorio(padrao: re.Pattern[str], nome: str, texto: str) -> str:
    achado = padrao.search(texto)
    if achado is None:
        raise ErroExtracao(f"Campo obrigatório não encontrado: {nome}.")
    return achado.group(1).strip()


def _itens(texto: str) -> list[ItemFatura]:
    itens = []
    for achado in _LINHA_ITEM.finditer(anonimizar(texto)):
        descricao = " ".join(achado["desc"].split())
        rotulo = re.sub(r"[ \t]*\(?r\$\)?[ \t]*:?[ \t]*$", "", descricao.casefold()).rstrip(": ")
        if rotulo in _NAO_ITENS or MARCA in descricao:
            continue
        numeros = re.findall(_NUMERO, achado["nums"])
        if achado["unid"] and len(numeros) >= 3:
            quantidade, tarifa, valor = (_decimal(n) for n in numeros[:3])
            itens.append(
                ItemFatura(
                    descricao=descricao,
                    quantidade=quantidade,
                    unidade="kWh",
                    tarifa=tarifa,
                    tarifa_sem_tributos=_decimal(numeros[7]) if len(numeros) == 8 else None,
                    valor=valor,
                )
            )
        elif not achado["unid"]:
            itens.append(ItemFatura(descricao=descricao, valor=_decimal(numeros[0])))
    return itens


def _cor_bandeira(cor: str) -> str:
    cor = " ".join(cor.lower().split())
    if cor.startswith("vermelha "):
        return f"Vermelha {cor[-1]}"
    if cor.startswith("escassez "):
        return "Escassez Hídrica"
    return cor.capitalize()


def _bandeira(layout: Layout, texto: str) -> str | None:
    # O texto informativo pode falar do período seguinte à cobrança. Havendo item de
    # acréscimo, só se preenche o campo se todos os itens indicarem a mesma bandeira.
    cobrancas = list(layout.bandeira_item.finditer(texto))
    indicios = cobrancas or list(layout.bandeira.finditer(texto))
    cores = {_cor_bandeira(m[1]) if m[1] else None for m in indicios}
    return cores.pop() if len(cores) == 1 else None


def parse_texto(texto: str) -> Fatura:
    """Converte o texto de uma fatura em `Fatura`, lendo só os campos do contrato."""
    mes = _mes_referencia(texto)
    layout = escolher_layout(mes)

    if not any(distribuidora_brasilia(linha) for linha in texto.splitlines()):
        raise ForaDoEscopo("Distribuidora fora do escopo (Neoenergia Brasília) ou não encontrada.")
    if _obrigatorio(layout.grupo, "grupo_tarifario", texto).upper() != "B1":
        raise ForaDoEscopo("Grupo tarifário fora do escopo (B1).")

    medidores = list(layout.medidor.finditer(texto))
    if not medidores:
        raise ErroExtracao("Campo obrigatório não encontrado: leituras do medidor.")
    icms = layout.icms.search(texto)
    historico, historico_parcial = extrair_historico_texto(texto, mes)

    try:
        fatura = Fatura(
            distribuidora="Neoenergia Brasília",
            grupo_tarifario="B1",
            mes_referencia=mes,
            leitura_anterior=_decimal(medidores[0].group(1)),
            leitura_atual=_decimal(medidores[0].group(2)),
            medidores=[
                Medidor(
                    leitura_anterior=_decimal(m[1]),
                    leitura_atual=_decimal(m[2]),
                    constante=_decimal(m[3]),
                )
                for m in medidores
            ],
            consumo_kwh=sum((_decimal(m.group(4)) for m in medidores), start=Decimal(0)),
            historico_consumo=historico,
            historico_consumo_parcial=historico_parcial,
            bandeira=_bandeira(layout, texto),
            base_icms=None if icms is None else _decimal(icms[1]),
            aliquota_icms=None if icms is None else _decimal(icms[2]) / 100,
            valor_icms=None if icms is None else _decimal(icms[3]),
            itens=_itens(texto),
            total=_decimal(_obrigatorio(layout.total, "total", texto)),
        )
    except ValidationError as erro:
        # Não propaga `erro`: a mensagem do Pydantic repete o valor recebido.
        campos = sorted({str(e["loc"][0]) for e in erro.errors() if e["loc"]})
        raise ErroExtracao(f"Campos inválidos para o contrato: {', '.join(campos)}.") from None

    log.info("Fatura extraída: layout=%s itens=%d", layout.nome, len(fatura.itens))
    return fatura


def parse_pdf(origem: Path | bytes) -> Fatura:
    """Extrai uma `Fatura` de um PDF. Dados pessoais nunca saem desta função."""
    return parse_texto(extrair_texto(origem))
