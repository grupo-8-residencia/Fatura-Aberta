"""A célula de classificação e as quantidades usam só evidência impressa."""

import pytest
from PIL import Image

from fa_api.regioes_ocr import consumo_em_colunas, reler_classificacao


def _tsv(palavras: list[tuple[int, int, str]]) -> str:
    return "\n".join(
        [
            "level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext",
            "1\t1\t0\t0\t0\t0\t0\t0\t500\t700\t-1\t",
            *(
                f"5\t1\t1\t1\t1\t{i}\t{x}\t{y}\t50\t10\t93\t{t}"
                for i, (x, y, t) in enumerate(palavras, 1)
            ),
        ]
    )


@pytest.mark.parametrize(
    ("cabecalho", "classe", "texto", "grupo", "chamadas"),
    [
        ("CLASSIFICAÇÃO", "RESIDENCIAL", "B1 RESIDENCIAL", "B1", 1),
        ("CLASSIFICAÇÃO", "COMERCIAL", "B3 COMERCIAL", "B3", 1),
        ("CLASSIFICAÇÃO", "RESIDENCIAL", "BI RESIDENCIAL", None, 1),
        ("CLASSIFICAÇÃO", "RESIDENCIAL", "B1 RESIDENCIAL B3 RESIDENCIAL", None, 1),
        ("CLASSIFICAÇÃO", "RESIDENCIAL", "B1 COMERCIAL", None, 1),
        ("Endereço", "RESIDENCIAL", "B1 RESIDENCIAL", None, 0),
    ],
)
def test_grupo_exige_codigo_impresso_na_classe_identificada(
    cabecalho: str, classe: str, texto: str, grupo: str | None, chamadas: int
) -> None:
    tsv = _tsv([(30, 30, cabecalho), (34, 45, classe)])
    modos = []

    def ler(faixa: Image.Image, modo: str) -> str:
        modos.append(modo)
        assert faixa.height == 84
        return texto

    assert reler_classificacao(Image.new("L", (1000, 1400)), tsv, ler) == grupo
    assert modos == ["7"] * chamadas


@pytest.mark.parametrize(
    ("rotulo_te", "unidade", "qtd_te", "y_te", "esperado"),
    [
        ("Consumo-TE", "KWH", "181,00/0.45000000", 220, "181,00"),
        ("Consumo-TE", "KWH", "182,00/0.45000000", 220, None),
        ("Consumo-TE", "KWH", "18100/0.45000000", 220, None),
        ("Consumo-TE", "KWH", "181,00/0.45", 220, None),
        ("Consumo-TE", "R$", "181,00/0.45000000", 220, None),
        ("Consumo-TUSD", "KWH", "181,00/0.45000000", 220, None),
        ("Consumo-TE", "KWH", "181,00/0.45000000", 275, None),
    ],
)
def test_duas_linhas_distintas_com_quantidade_e_tarifa_na_mesma_caixa(
    rotulo_te: str, unidade: str, qtd_te: str, y_te: int, esperado: str | None
) -> None:
    primeira = [(10, 200, "Consumo-TUSD"), (90, 202, "KWH"), (140, 203, "181,00/0,55000000")]
    segunda = [(10, y_te, rotulo_te), (90, y_te + 2, unidade), (140, y_te + 3, qtd_te)]
    assert consumo_em_colunas(_tsv(primeira + segunda)) == esperado
    assert consumo_em_colunas(_tsv(primeira)) is None
