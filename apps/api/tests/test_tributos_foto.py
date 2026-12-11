"""A releitura de tributos exige duas linhas alinhadas e três números impressos."""

from collections.abc import Callable

import pytest
from PIL import Image

from fa_api.tributos_foto import reler_tributos

_TSVDESC = (
    "level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext"
)
_CAMPOS = {"base_icms": "100,00", "aliquota_icms": "15,00", "valor_icms": "15,00"}


def _tsv(linhas: list[tuple[int, int, int, str]]) -> str:
    return "\n".join(
        [_TSVDESC, "1\t1\t0\t0\t0\t0\t0\t0\t900\t900\t-1\t"]
        + [
            f"5\t1\t1\t1\t{linha}\t{n}\t{x}\t{y}\t32\t12\t91\t{texto}"
            for n, (linha, x, y, texto) in enumerate(linhas, 1)
        ]
    )


def _linhas() -> list[tuple[int, int, int, str]]:
    return [
        (1, 35, 35, "COFINS"),
        (1, 105, 34, "60,00"),
        (1, 180, 32, "3,00"),
        (1, 255, 30, "1,80"),
        (2, 35, 53, "ICMS"),
        (2, 105, 52, "100,00"),
        (2, 180, 50, "15.00"),
        (2, 255, 48, "15,00"),
    ]


@pytest.mark.parametrize("posicao_porc", [142, 214, 290])
@pytest.mark.parametrize("linha_marcada", [1, 2])
def test_porcentagem_separada_valida_apenas_apos_aliquota(
    posicao_porc: int, linha_marcada: int
) -> None:
    linhas = _linhas()
    y = 34 if linha_marcada == 1 else 52
    linhas.append((linha_marcada, posicao_porc, y, "%"))
    assert _ler(lambda _: _tsv(linhas)) == (_CAMPOS if posicao_porc == 214 else {})


def _ler(
    callback: Callable[[Image.Image], str],
    *,
    campos: dict[str, object] | None = None,
    pagina: str | None = None,
) -> dict[str, str]:
    return reler_tributos(
        Image.new("L", (600, 600)),
        pagina if pagina is not None else _tsv([(1, 340, 420, "COFINS")]),
        callback,
        campos or {},
    )


def test_le_somente_tres_celulas_alinhadas_e_reconciliadas() -> None:
    assert _ler(lambda _: _tsv(_linhas())) == _CAMPOS
    assert _ler(lambda _: _tsv(_linhas()), campos={"aliquota_icms": "15"}) == {
        "base_icms": "100,00",
        "valor_icms": "15,00",
    }


@pytest.mark.parametrize(
    "caso",
    [
        "sem_cofins",
        "linha_dobrada",
        "troca_de_coluna",
        "fora_da_linha",
        "numero_ambiguo",
        "sem_decimal",
        "conflito_centavos",
        "fora_da_faixa",
        "outra_coluna",
        "numero_extra",
    ],
)
def test_recusa_celulas_ambiguas_ou_inconsistentes(caso: str) -> None:
    linhas = _linhas()
    alteracoes = {
        "sem_cofins": (0, (1, 35, 35, "PIS")),
        "troca_de_coluna": (6, (2, 210, 50, "15.00")),
        "fora_da_linha": (6, (3, 180, 50, "15.00")),
        "numero_ambiguo": (5, (2, 105, 52, "100,0O")),
        "sem_decimal": (5, (2, 105, 52, "100")),
        "conflito_centavos": (7, (2, 255, 48, "15,02")),
        "fora_da_faixa": (6, (2, 180, 50, "110,00")),
        "outra_coluna": (0, (1, 88, 35, "COFINS")),
    }
    if caso == "linha_dobrada":
        linhas.append((3, 35, 68, "ICMS"))
    elif caso == "numero_extra":
        linhas.append((2, 340, 49, "19,99"))
    else:
        idx, linha = alteracoes[caso]
        linhas[idx] = linha
    assert _ler(lambda _: _tsv(linhas)) == {}


def test_sem_rotulo_ou_com_as_tres_colunas_nao_chama_ocr() -> None:
    def falhar(_: Image.Image) -> str:
        raise AssertionError("chamada indevida")

    assert _ler(falhar, pagina=_tsv([(1, 30, 30, "ICMS")])) == {}
    assert _ler(falhar, campos=dict(_CAMPOS)) == {}


def test_tabela_posterior_limita_leitor_a_duas_chamadas() -> None:
    pagina = _tsv([(1, 340, 420, "ICMS"), (2, 370, 650, "Base")])
    recortes = []

    def callback(im: Image.Image) -> str:
        recortes.append(im.size)
        return _tsv(_linhas()) if len(recortes) == 2 else ""

    assert _ler(callback, pagina=pagina) == _CAMPOS
    assert len(recortes) == 2
    assert recortes[0] != recortes[1]


def test_nao_complementa_se_houver_conflito_com_campo_existente() -> None:
    for base in ("98,00", "incerto"):
        assert _ler(lambda _: _tsv(_linhas()), campos={"base_icms": base}) == {}


def test_prazo_do_chamador_e_preservado() -> None:
    def expirar(_: Image.Image) -> str:
        raise TimeoutError

    with pytest.raises(TimeoutError):
        _ler(expirar)


@pytest.mark.parametrize("coluna", [0, 1, 2])
def test_porcentagem_so_e_valida_na_coluna_de_aliquota(coluna: int) -> None:
    linhas = _linhas()
    idx = 5 + coluna
    numero_linha, x, y, valor = linhas[idx]
    linhas[idx] = (numero_linha, x, y, valor + "%")
    assert _ler(lambda _: _tsv(linhas)) == (_CAMPOS if coluna == 1 else {})


@pytest.mark.parametrize("invertido", [False, True])
def test_ordem_do_cabecalho_prevalece_sobre_multiplicacao(invertido: bool) -> None:
    linhas = _linhas()
    linhas[5] = (2, 105, 52, "15,00" if invertido else "80,00")
    linhas[6] = (2, 180, 50, "80,00" if invertido else "15,00")
    linhas[7] = (2, 255, 48, "12,00")
    cabecalhos = ["Alíquota", "Base", "Valor"] if invertido else ["Base", "Alíquota", "Valor"]
    linhas += [(0, x, 10, nome) for x, nome in zip([105, 180, 255], cabecalhos, strict=True)]
    assert _ler(lambda _: _tsv(linhas)) == (
        {} if invertido else {"base_icms": "80,00", "aliquota_icms": "15,00", "valor_icms": "12,00"}
    )
