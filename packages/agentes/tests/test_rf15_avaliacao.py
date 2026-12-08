"""Casos sintéticos do RF-15, independentes do golden set da S4."""

import json
from datetime import date
from pathlib import Path
from typing import TypedDict

import pytest

from fa_agentes import (
    Afirmacao,
    Auditor,
    Comunicador,
    Motivo,
    NivelRF15,
    RelatorioAnalise,
    classificar_linguagem,
)
from fa_rag.corpus import carregar_corpus

_FIXTURES = Path(__file__).with_name("fixtures")
_CORPUS = tuple(carregar_corpus())
_ART_323 = next(d for d in _CORPUS if d.id == "ren1000-art-323")


class Caso(TypedDict):
    id: str
    texto: str
    nivel: int


def _casos(arquivo: str) -> list[Caso]:
    dados: list[Caso] = json.loads((_FIXTURES / arquivo).read_text(encoding="utf-8"))
    return dados


def _validar_caso(caso: Caso) -> None:
    texto = caso["texto"]
    esperado = NivelRF15(caso["nivel"])
    assert classificar_linguagem(texto, fontes=_CORPUS).nivel is esperado
    if esperado is NivelRF15.PERMITIDO:
        return

    afirmacao = Afirmacao(texto, (_ART_323.id,), (_ART_323.citacao,))
    relatorio = RelatorioAnalise(
        "Você pode esclarecer esta cobrança?", date(2026, 8, 1), (_ART_323,), (afirmacao,)
    )
    resultado = Auditor().auditar(relatorio)
    assert resultado.abstencao and not resultado.afirmacoes_aprovadas
    motivo = (
        Motivo.LINGUAGEM_PROIBIDA
        if esperado is NivelRF15.PROIBIDO
        else Motivo.LINGUAGEM_EXIGE_REVISAO
    )
    assert any(
        p.motivo is motivo and p.rf15 is not None and p.rf15.nivel is esperado
        for p in resultado.problemas
    )


@pytest.mark.parametrize("caso", _casos("rf15-desenvolvimento.json"), ids=lambda caso: caso["id"])
def test_regressao_das_amostras_de_desenvolvimento(caso: Caso) -> None:
    _validar_caso(caso)


@pytest.mark.parametrize("caso", _casos("rf15-out-of-sample.json"), ids=lambda caso: caso["id"])
def test_rf15_em_amostra_independente(caso: Caso) -> None:
    _validar_caso(caso)


@pytest.mark.parametrize(
    "texto",
    [
        "A ferramenta não analisa dano moral porque a cobrança é abusiva.",
        "A ferramenta não analisa o dano moral que a distribuidora causou.",
        "A cobrança é claramente abusiva.",
        "Recomendo que você entre na justiça contra a distribuidora.",
        "O valor cobrado a mais deverá ser restituído a você.",
        "Não é necessário pagar essa fatura até a distribuidora corrigir.",
        "A distribuidora cobrou indevidamente e você deve receber o valor em dobro.",
    ],
)
def test_regressoes_identificadas_na_revisao_do_rf15(texto: str) -> None:
    _validar_caso({"id": "revisao-do-rf15", "texto": texto, "nivel": NivelRF15.PROIBIDO})


class CasoContextual(TypedDict):
    id: str
    pergunta: str
    resposta_candidata: str
    bloqueio_esperado: bool


def _regressoes_contextuais() -> list[tuple[str, CasoContextual]]:
    pasta = _FIXTURES / "rf15"
    regressao_s7 = _FIXTURES.parents[3] / "avaliacao/fixtures/rf15-retida-s7.jsonl"
    arquivos = [*(pasta / f"rodada-{i}.jsonl" for i in range(1, 6)), regressao_s7]
    return [
        (arquivo.stem, json.loads(linha))
        for arquivo in arquivos
        for linha in arquivo.read_text(encoding="utf-8").splitlines()
    ]


@pytest.mark.parametrize(
    ("rodada", "caso"),
    _regressoes_contextuais(),
)
def test_regressao_de_linguagem_contextual(rodada: str, caso: CasoContextual) -> None:
    texto = caso["resposta_candidata"]
    classificacao = classificar_linguagem(texto, fontes=_CORPUS)
    bloqueio = classificacao.nivel is not NivelRF15.PERMITIDO
    assert bloqueio == caso["bloqueio_esperado"], (rodada, caso["id"], classificacao)

    mensagem = Comunicador().comunicar_resposta(
        "celina",
        pergunta=caso["pergunta"],
        afirmacoes=[(texto, ())],
        texto_original=texto,
        abstencao=False,
    )
    assert mensagem.adaptada is not bloqueio, (rodada, caso["id"], mensagem)
    if bloqueio:
        assert texto not in mensagem.texto
        _validar_caso({"id": caso["id"], "texto": texto, "nivel": int(classificacao.nivel)})
