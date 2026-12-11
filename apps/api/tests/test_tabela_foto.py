"""Consumo no mesmo quadro da NF3e e confirmação independente no medidor."""

import pytest

from fa_api.tabela_foto import consumo_confirmado_na_tabela

type Caixa = tuple[str, int, int, int]


def _ler(
    *,
    tusd: str = "135,00/0,42367891",
    te: str = "135,00/0,29234237",
    medidor: str = "135,00",
    extras: tuple[Caixa, ...] = (),
    remover: str | None = None,
) -> str | None:
    palavras: list[Caixa] = [
        ("Consumo-TUSD", 30, 80, 85),
        ("Consumo-TE", 30, 98, 73),
        (tusd, 320, 81, 100),
        (te, 322, 99, 100),
        ("Postos", 150, 300, 43),
        ("Grandezas", 30, 301, 70),
        ("1,00000", 440, 323, 50),
        (medidor, 515, 324, 48),
        *extras,
    ]
    cabecalho = (
        "level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\t"
        "left\ttop\twidth\theight\tconf\ttext"
    )
    linhas = [cabecalho, "1\t1\t0\t0\t0\t0\t0\t0\t800\t1100\t-1\t"]
    for i, (texto, x, y, largura) in enumerate(palavras):
        if texto != remover:
            linhas.append(f"5\t1\t{i}\t1\t1\t1\t{x}\t{y}\t{largura}\t12\t85\t{texto}")
    return consumo_confirmado_na_tabela("\n".join(linhas))


def test_duas_cobrancas_e_medidor_confirmam_a_quantidade() -> None:
    assert _ler(tusd="135.00]0.42367891", medidor="135.00") == "135,00"


def test_uma_tarifa_fragmentada_exige_digitos_na_celula_seguinte() -> None:
    assert _ler(tusd="135.00/", extras=(("42367891]", 425, 81, 45),)) == "135,00"
    assert _ler(tusd="135.00/") is None
    assert _ler(tusd="135.00/", extras=(("42367891]", 445, 81, 45),)) is None


@pytest.mark.parametrize(
    "remover", ["Consumo-TUSD", "Consumo-TE", "Postos", "Grandezas", "1,00000", "135,00"]
)
def test_sem_rotulo_ou_confirmacao_abstem(remover: str) -> None:
    assert _ler(remover=remover) is None


@pytest.mark.parametrize(
    "extra",
    [
        ("Consumo-TUSD", 30, 176, 85),
        ("135,00/0,52354493", 525, 81, 110),
        ("135,00", 570, 323, 45),
        ("2,00000", 515, 323, 50),
    ],
)
def test_celulas_ambiguas_abstem(extra: Caixa) -> None:
    assert _ler(extras=(extra,)) is None


def test_historico_ou_bons_digitos_fora_da_linha_nao_resolvem_divergencia() -> None:
    assert _ler(tusd="136,00/0,42367891") is None
    assert _ler(medidor="136,00", extras=(("135,00", 540, 355, 45),)) is None
    assert _ler(tusd="135,00", te="135,00") is None
    assert consumo_confirmado_na_tabela("") is None
