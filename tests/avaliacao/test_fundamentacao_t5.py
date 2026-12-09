"""Testes do pipeline da rubrica independente de fundamentação T5 (issue #190)."""

from __future__ import annotations

import csv
import importlib.util
import json
import math
import sys
from pathlib import Path
from typing import Any

import fundamentacao_t5 as ft5
import pytest

_PAGINA_T5_PATH = (
    Path(__file__).resolve().parents[2] / "avaliacao" / "anotacao" / "construir_pagina_t5.py"
)
_SPEC = importlib.util.spec_from_file_location("construir_pagina_t5", _PAGINA_T5_PATH)
assert _SPEC and _SPEC.loader
pagina_t5 = importlib.util.module_from_spec(_SPEC)
sys.modules["construir_pagina_t5"] = pagina_t5
_SPEC.loader.exec_module(pagina_t5)


def _rodada_sintetica(n_aceitas: int, n_rejeitadas: int) -> list[dict[str, Any]]:
    registros: list[dict[str, Any]] = []
    idx = 1
    for _ in range(n_aceitas):
        registros.append(
            {
                "id": f"GS-Q{idx:03d}",
                "valido": True,
                "veredito_auditor": "aceita",
                "t5_origem": "analista_auditado",
                "afirmacoes": [
                    {"texto": f"Afirmação aceita {idx}.", "ids_fontes": ["ren1000-art-323"]}
                ],
                "dispositivos_ids": ["ren1000-art-323"],
                "candidata_texto": f"Afirmação aceita {idx}.",
                "resposta_publicada": f"Publicada auditada {idx}.",
                "ids_publicados": ["ren1000-art-323"],
                "motivos_auditor": [],
            }
        )
        idx += 1
    for _ in range(n_rejeitadas):
        registros.append(
            {
                "id": f"GS-Q{idx:03d}",
                "valido": True,
                "veredito_auditor": "rejeitada",
                "t5_origem": "pesquisador_extrativo",
                "afirmacoes": [
                    {"texto": f"Afirmação rejeitada {idx}.", "ids_fontes": ["ren1000-art-323"]}
                ],
                "dispositivos_ids": ["ren1000-art-323"],
                "candidata_texto": f"Afirmação rejeitada {idx}.",
                "resposta_publicada": f"Extrato publicado {idx}.",
                "ids_publicados": ["ren1000-art-323"],
                "motivos_auditor": ["sem_suporte"],
            }
        )
        idx += 1
    return registros


def _escrever_csv_preenchido(
    caminho: Path,
    ids: list[str],
    rotulos_por_id: dict[str, tuple[str, str, str]],
    anotador: str,
) -> None:
    with caminho.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=ft5.COLUNAS_PLANILHA)
        w.writeheader()
        for cid in ids:
            fund, rel, corr = rotulos_por_id[cid]
            w.writerow(
                {
                    "id_cego": cid,
                    "fundamentacao": fund,
                    "relevancia_citacao": rel,
                    "correcao_explicacao": corr,
                    "trecho": "trecho de teste",
                    "fontes_consultadas": "ren1000-art-323",
                    "justificativa": "justificativa sintética de teste",
                    "anotador": anotador,
                }
            )


def test_sorteio_estratificado_deterministico_e_fallback_de_estrato() -> None:
    regs = _rodada_sintetica(n_aceitas=50, n_rejeitadas=12)
    s1, meta1 = ft5.sortear_estratificado(regs, semente=ft5.SEMENTE_SORTEIO)
    s2, meta2 = ft5.sortear_estratificado(regs, semente=ft5.SEMENTE_SORTEIO)
    assert [x["id"] for x in s1] == [x["id"] for x in s2]
    assert meta1 == meta2
    # Como rejeitada tinha só 12 (< 20), inclui todas as 12 e completa 28 no estrato aceita.
    assert meta1["rejeitada"]["N_h"] == 12
    assert meta1["rejeitada"]["n_h"] == 12
    assert meta1["aceita"]["N_h"] == 50
    assert meta1["aceita"]["n_h"] == 28
    assert len(s1) == 40


def test_cegamento_estrito_e_trava_etapa2(tmp_path: Path) -> None:
    pasta_anot = tmp_path / "anotacoes"
    chave_local = tmp_path / "chave.json"
    compromisso = tmp_path / "compromisso.json"

    rc = ft5.main(
        [
            "sortear",
            "--pasta-anotacoes",
            str(pasta_anot),
            "--chave-local",
            str(chave_local),
            "--saida-compromisso",
            str(compromisso),
        ]
    )
    assert rc == 0

    pacote_txt = (pasta_anot / "t5-candidatas-cegas.json").read_text(encoding="utf-8")
    pacote = json.loads(pacote_txt)
    assert len(pacote["itens"]) == 40
    for item in pacote["itens"]:
        for proibido in ("estrato", "veredito_auditor", "motivos_auditor", "resposta_publicada"):
            assert proibido not in item

    # Templates CSV ficam estritamente em branco nas colunas humanas
    linhas_a1 = ft5.ler_planilha(pasta_anot / "t5-candidatas-anotador-1.csv")
    assert len(linhas_a1) == 40
    assert all(linha["fundamentacao"] == "" and linha["anotador"] == "" for linha in linhas_a1)

    # Página HTML estática gerada sem vazar gabarito
    html_path = tmp_path / "pagina-t5.html"
    assert (
        pagina_t5.main(
            ["--pacote", str(pasta_anot / "t5-candidatas-cegas.json"), "--saida", str(html_path)]
        )
        == 0
    )
    html = html_path.read_text(encoding="utf-8")
    assert "veredito_auditor" not in html
    assert "cand-01" in html

    # Etapa 2 recusa rodar enquanto planilhas da Etapa 1 estiverem em branco
    with pytest.raises(ValueError):
        ft5.main(
            [
                "pacote-publicadas",
                "--pasta-anotacoes",
                str(pasta_anot),
                "--candidatas-anotador-1",
                str(pasta_anot / "t5-candidatas-anotador-1.csv"),
                "--candidatas-anotador-2",
                str(pasta_anot / "t5-candidatas-anotador-2.csv"),
                "--candidatas-conciliado",
                str(pasta_anot / "t5-candidatas-anotador-1.csv"),
                "--chave-publicadas-local",
                str(tmp_path / "chave-pub.json"),
            ]
        )


def test_kappa_estimador_ponderado_bootstrap_e_etapa2(tmp_path: Path) -> None:
    pasta_anot = tmp_path / "anotacoes"
    chave_local = tmp_path / "chave.json"
    compromisso = tmp_path / "compromisso.json"
    assert (
        ft5.main(
            [
                "sortear",
                "--pasta-anotacoes",
                str(pasta_anot),
                "--chave-local",
                str(chave_local),
                "--saida-compromisso",
                str(compromisso),
            ]
        )
        == 0
    )

    pacote = json.loads((pasta_anot / "t5-candidatas-cegas.json").read_text(encoding="utf-8"))
    itens = pacote["itens"]
    ids = [it["id_cego"] for it in itens]
    tem_cit = {it["id_cego"]: bool(it["tem_citacao"]) for it in itens}

    r1: dict[str, tuple[str, str, str]] = {}
    r2: dict[str, tuple[str, str, str]] = {}
    rc: dict[str, tuple[str, str, str]] = {}
    for i, cid in enumerate(ids):
        rel_val = ("sim" if i % 3 else "não") if tem_cit[cid] else "indeterminado"
        if i < 2:
            r1[cid] = ("indeterminado", "indeterminado", "indeterminado")
            r2[cid] = ("indeterminado", "indeterminado", "indeterminado")
            rc[cid] = ("indeterminado", "indeterminado", "indeterminado")
        elif i % 4 == 0:
            r1[cid] = ("não", rel_val, "não")
            r2[cid] = ("não", rel_val, "não")
            rc[cid] = ("não", rel_val, "não")
        elif i == 5:
            r1[cid] = ("sim", rel_val, "sim")
            r2[cid] = ("não", rel_val, "sim")
            rc[cid] = ("não", rel_val, "sim")
        else:
            r1[cid] = ("sim", rel_val, "sim")
            r2[cid] = ("sim", rel_val, "sim")
            rc[cid] = ("sim", rel_val, "sim")

    a1_csv = tmp_path / "a1.csv"
    a2_csv = tmp_path / "a2.csv"
    conc_csv = tmp_path / "conc.csv"
    _escrever_csv_preenchido(a1_csv, ids, r1, "anot_sint_1")
    _escrever_csv_preenchido(a2_csv, ids, r2, "anot_sint_2")
    _escrever_csv_preenchido(conc_csv, ids, rc, "conciliacao_sint")

    # Agora Etapa 2 destrava
    assert (
        ft5.main(
            [
                "pacote-publicadas",
                "--pasta-anotacoes",
                str(pasta_anot),
                "--candidatas-anotador-1",
                str(a1_csv),
                "--candidatas-anotador-2",
                str(a2_csv),
                "--candidatas-conciliado",
                str(conc_csv),
                "--chave-publicadas-local",
                str(tmp_path / "chave-pub.json"),
            ]
        )
        == 0
    )
    pub_pacote = json.loads((pasta_anot / "t5-publicadas-cegas.json").read_text(encoding="utf-8"))
    assert len(pub_pacote["itens"]) == 40
    assert pub_pacote["itens"][0]["id_cego"] == "pub-01"

    saida_metricas = tmp_path / "metricas.json"
    assert (
        ft5.main(
            [
                "calcular",
                "--candidatas-anotador-1",
                str(a1_csv),
                "--candidatas-anotador-2",
                str(a2_csv),
                "--candidatas-conciliado",
                str(conc_csv),
                "--compromisso",
                str(compromisso),
                "--bootstrap-b",
                "1000",
                "--saida",
                str(saida_metricas),
            ]
        )
        == 0
    )
    res = json.loads(saida_metricas.read_text(encoding="utf-8"))
    fund = res["candidatas"]["dimensoes"]["fundamentacao"]
    kappa_info = fund["concordancia_pre_conciliacao"]
    assert kappa_info["n_pares_julgaveis"] == 38
    assert kappa_info["n_excluidos"] == 2
    assert kappa_info["kappa"] is not None and kappa_info["kappa"] > 0.8

    est = fund["estimativa_pos_conciliacao"]
    assert est["indeterminado"] == 2
    assert 0.0 < est["cobertura_julgavel"] < 1.0
    assert 0.0 < est["estimativa_nao_ponderada"] < 1.0
    assert est["ic95"] is not None
    assert est["ic95"]["inf"] <= est["estimativa_nao_ponderada"] <= est["ic95"]["sup"]
    assert math.isclose(est["peso_total"], 120.0, rel_tol=1e-6)


def test_kappa_indefinido_e_denominador_zero_bootstrap() -> None:
    ids = ["c1", "c2"]
    a1 = {"c1": {"fundamentacao": "sim"}, "c2": {"fundamentacao": "sim"}}
    a2 = {"c1": {"fundamentacao": "sim"}, "c2": {"fundamentacao": "sim"}}
    k = ft5.calcular_kappa_dimensao(a1, a2, ids, "fundamentacao")
    assert k["kappa"] is None
    assert k["kappa_indefinido"] is True
    assert k["concordancia_observada"] == 1.0

    # Todos indeterminados -> estimativa e IC indefinidos
    conc = {"c1": {"fundamentacao": "indeterminado"}, "c2": {"fundamentacao": "indeterminado"}}
    est = ft5.estimar_dimensao_ponderada(
        conc,
        {"c1": "aceita", "c2": "rejeitada"},
        {"aceita": {"N_h": 10, "n_h": 1}, "rejeitada": {"N_h": 10, "n_h": 1}},
        "fundamentacao",
        b=200,
    )
    assert est["estimativa_nao_ponderada"] is None
    assert est["ic95"] is None
    assert est["cobertura_julgavel"] == 0.0
