"""Exercita a associação espacial em uma página sintética com três colunas."""

import pytest

from fa_extracao.posicao_ocr import ler_tsv

_CABECALHO = [("REF:", 145, 200), ("TOTAL", 440, 200), ("VENCIMENTO", 745, 200)]
_VALORES = [("03/2026", 145, 224), ("83,40", 440, 224), ("20/03/2026", 745, 224)]


def _pagina(palavras: list[tuple[str, int, int]]) -> str:
    linhas = [
        "level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext",
        "1\t1\t0\t0\t0\t0\t0\t0\t960\t1500\t-1\t",
    ]
    # Segmentação esparsa: cada bloco devolve apenas uma palavra, fora da ordem visual.
    for i, (palavra, x, y) in enumerate(reversed(palavras), start=1):
        linhas.append(f"5\t1\t{i}\t1\t1\t1\t{x}\t{y}\t80\t18\t91\t{palavra}")
    return "\n".join(linhas)


def test_recupera_pelo_alinhamento_mes_e_total_em_blocos_fora_de_ordem() -> None:
    texto, campos = ler_tsv(_pagina([*_CABECALHO, *_VALORES]))
    assert texto.splitlines()[0] == "20/03/2026"
    assert campos == {"mes_referencia": "03/2026", "total": "83,40"}


@pytest.mark.parametrize(
    "valores",
    [
        [("20/03/2026", 145, 224), ("83,40", 440, 224), ("03/2026", 745, 224)],
        [("03/2026", 145, 224), ("83,40", 440, 300), ("20/03/2026", 745, 224)],
        [("03/2026", 145, 224), ("83,40", 440, 224), ("31/02/2026", 745, 224)],
        [*_VALORES, ("18,30", 456, 224)],
    ],
)
def test_abstem_quando_posicao_ou_valores_sao_ambiguos(
    valores: list[tuple[str, int, int]],
) -> None:
    _, campos = ler_tsv(_pagina([*_CABECALHO, *valores]))
    assert "total" not in campos


def test_valores_no_rodape_continuam_no_texto_sem_virar_cabecalho() -> None:
    palavras = [(p, x, y + 800) for p, x, y in [*_CABECALHO, *_VALORES]]
    texto, campos = ler_tsv(_pagina(palavras))
    assert "83,40" in texto
    assert campos == {}


def test_distribuidora_exige_nome_da_cidade_junto_da_marca() -> None:
    marca = ("Neoenergia", 70, 50)
    _, campos = ler_tsv(_pagina([marca, ("Brasília", 67, 74)]))
    assert campos == {"distribuidora": "Neoenergia Brasília"}
    _, campos = ler_tsv(_pagina([marca, ("Brasília", 70, 280)]))
    assert campos == {}
