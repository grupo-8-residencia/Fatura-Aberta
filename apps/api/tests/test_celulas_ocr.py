"""O OCR das células só pode confirmar formatos e rótulos do mesmo cabeçalho."""

import pytest
from PIL import Image

from fa_api.celulas_ocr import reler_celulas


def _tsv(palavras: list[tuple[int, int, int, int, str]]) -> str:
    pagina = "1\t1\t0\t0\t0\t0\t0\t0\t1000\t1000\t-1\t"
    return "\n".join(
        ["level", pagina]
        + [f"5\t1\t1\t1\t1\t1\t{x}\t{y}\t{w}\t{h}\t90\t{s}" for x, y, w, h, s in palavras]
    )


_ANCORA = (950, 200, 40, 15, "VENCIMENTO")
_ROTULOS = [
    (100, 20, 40, 15, "REF:"),
    (150, 20, 55, 15, "MÊS"),
    (540, 20, 42, 15, "TOTAL"),
    (600, 20, 44, 15, "PAGAR"),
    (115, 44, 82, 16, "ilegível"),
    (625, 44, 40, 16, "27"),
    (671, 45, 32, 15, "54"),
]


@pytest.mark.parametrize("rotulos", [_ROTULOS[:2], _ROTULOS[2:], _ROTULOS + [_ROTULOS[0]]])
def test_sem_par_unico_de_rotulos_nao_tenta_ler_valores(
    rotulos: list[tuple[int, int, int, int, str]],
) -> None:
    def executar(imagem: Image.Image, modo: str, tsv: bool) -> str:
        assert modo == "6" and tsv
        return _tsv(rotulos)

    assert reler_celulas(Image.new("L", (1000, 1000)), _tsv([_ANCORA]), {"total"}, executar) == {}


@pytest.mark.parametrize("total", ["27,54", "27 54", "27.54", "subtotal 27,54"])
def test_rele_celulas_em_sequencia_e_exige_formato_impresso(total: str) -> None:
    resultados = iter([_tsv(_ROTULOS), "03/2026", total])
    chamadas = []

    def executar(imagem: Image.Image, modo: str, tsv: bool) -> str:
        chamadas.append((modo, tsv))
        return next(resultados)

    with Image.new("L", (1000, 1000), "white") as foto:
        campos = reler_celulas(foto, _tsv([_ANCORA]), {"total", "mes_referencia"}, executar)
    assert chamadas == [("6", True), ("7", False), ("7", False)]
    assert campos == (
        {"mes_referencia": "03/2026", "total": total}
        if total == "27,54"
        else {"mes_referencia": "03/2026"}
    )


def test_duas_datas_de_vencimento_nao_selecionam_uma_fatura() -> None:
    def nao_executar(imagem: Image.Image, modo: str, tsv: bool) -> str:
        raise AssertionError("A página tem duas âncoras e não pode produzir uma leitura.")

    assert (
        reler_celulas(
            Image.new("L", (1000, 1000)), _tsv([_ANCORA, _ANCORA]), {"total"}, nao_executar
        )
        == {}
    )
