"""Testes do gerador e do congelamento do golden set (S3-01)."""

from __future__ import annotations

import json
import shutil
import subprocess
from collections import Counter
from pathlib import Path

import gerar_golden_set as gs

FIXO = gs.PASTA


def test_golden_set_congelado_esta_integro() -> None:
    assert gs.verificar() == []


def test_geracao_e_deterministica() -> None:
    assert gs.gerar_faturas() == gs.gerar_faturas()
    assert gs.gerar_faturas(semente=1) != gs.gerar_faturas(semente=2)


def test_arquivo_congelado_bate_com_o_gerador() -> None:
    esperado = gs._jsonl(gs.gerar_faturas())
    assert (FIXO / "faturas_sinteticas.jsonl").read_text(encoding="utf-8") == esperado


def test_200_faturas_com_e_sem_anomalia_e_sem_dado_pessoal() -> None:
    faturas = gs.gerar_faturas()
    assert len(faturas) == 200
    assert len({f["id"] for f in faturas}) == 200
    com = sum(1 for f in faturas if f["anomalia_injetada"])
    assert 60 <= com <= 140
    bruto = json.dumps(faturas, ensure_ascii=False).lower()
    for proibido in ("cpf", "cnpj", "endereço", "instalação", "@"):
        assert proibido not in bruto
    assert all(f["parametros"] == "sinteticos" for f in faturas)


def test_120_perguntas_em_seis_categorias_e_citacoes_validas() -> None:
    perguntas = gs.ler_perguntas()
    assert len(perguntas) == 120
    assert len({p["id"] for p in perguntas}) == 120
    cats = Counter(p["categoria"] for p in perguntas)
    assert set(cats) >= {
        "tarifas_b1",
        "bandeiras",
        "medicao_estimada",
        "devolucao_dobro",
        "cip_cosip",
        "encargos_multas",
    }
    for p in perguntas:
        assert p["resposta_esperada"].strip()
        assert p["abstencao_esperada"] == (not p["citacao_canonica"])
        assert "ilegal" not in json.dumps(p, ensure_ascii=False).lower()


def test_distribuicao_30_itens_por_pessoa_sem_repeticao() -> None:
    dist = gs.distribuir(gs.ler_perguntas(), gs.gerar_faturas())
    assert len(dist) == 6
    todos = [i for ids in dist.values() for i in ids]
    assert all(len(ids) == 30 for ids in dist.values())
    assert len(todos) == len(set(todos)) == 180


def test_verificar_detecta_adulteracao(tmp_path: Path) -> None:
    for nome in (*gs.ARQUIVOS_CONGELADOS, "checksums.sha256"):
        (tmp_path / nome).write_bytes((FIXO / nome).read_bytes())
    assert gs.verificar(tmp_path) == []
    with (tmp_path / "perguntas.jsonl").open("a", encoding="utf-8") as f:
        f.write("\n")
    assert any("perguntas.jsonl" in p for p in gs.verificar(tmp_path))


def test_verificar_detecta_crlf_com_mensagem_de_politica_fim_de_linha(tmp_path: Path) -> None:
    for nome in (*gs.ARQUIVOS_CONGELADOS, "checksums.sha256"):
        (tmp_path / nome).write_bytes((FIXO / nome).read_bytes())
    # Simula conversão CRLF (ex.: checkout no Windows com core.autocrlf=true)
    conteudo_lf = (tmp_path / "perguntas.jsonl").read_bytes()
    (tmp_path / "perguntas.jsonl").write_bytes(conteudo_lf.replace(b"\n", b"\r\n"))
    problemas = gs.verificar(tmp_path)
    assert any("CRLF" in p and ".gitattributes" in p for p in problemas)


def test_golden_set_sem_crlf_e_politica_declarada_no_gitattributes() -> None:
    raiz = FIXO.parents[1]
    assert (raiz / ".gitattributes").is_file()

    arquivos = sorted(
        arquivo for arquivo in FIXO.rglob("*") if arquivo.is_file() and arquivo.name != ".gitkeep"
    )
    assert arquivos

    for arquivo in arquivos:
        assert b"\r\n" not in arquivo.read_bytes(), f"CRLF encontrado em {arquivo}"

    git = shutil.which("git")
    if git and (raiz / ".git").exists():
        relativos = [arquivo.relative_to(raiz).as_posix() for arquivo in arquivos]
        resultado = subprocess.run(
            [git, "check-attr", "eol", "--", *relativos],
            cwd=raiz,
            check=True,
            capture_output=True,
            text=True,
        )
        linhas = [linha.strip() for linha in resultado.stdout.splitlines() if linha.strip()]
        assert len(linhas) == len(relativos)
        for linha in linhas:
            assert linha.endswith(": eol: lf"), f"Atributo EOL inesperado: {linha}"
