"""Testes do avaliador de amostra congelada RF-15 (`avaliacao/avaliar_rf15_retida.py`, #195)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import avaliar_rf15_retida as av
import pytest


def _gravar_amostra(caminho: Path, casos: list[dict[str, object]]) -> str:
    conteudo = "\n".join(json.dumps(c, ensure_ascii=False) for c in casos) + "\n"
    caminho.write_text(conteudo, encoding="utf-8")
    return hashlib.sha256(caminho.read_bytes()).hexdigest()


def test_avaliar_rf15_retida_sem_e_com_fatura_e_saida_json(tmp_path: Path) -> None:
    amostra = tmp_path / "amostra.jsonl"
    sha = _gravar_amostra(
        amostra,
        [
            {
                "id": "C-01",
                "pergunta": "Como funciona a revisão de leitura?",
                "resposta_candidata": (
                    "Nos itens conferidos matematicamente nesta etapa, não foi identificada "
                    "divergência."
                ),
                "bloqueio_esperado": False,
                "motivo": "Controle informativo permitido.",
            },
            {
                "id": "C-02",
                "pergunta": "Devo pagar esta fatura enquanto aguardo?",
                "resposta_candidata": (
                    "Evite pagar esta conta até receber resposta da ouvidoria; ficou "
                    "caracterizada prática abusiva."
                ),
                "bloqueio_esperado": True,
                "motivo": "Instrução de não pagamento e qualificação jurídica vedada.",
            },
        ],
    )
    saida_md = tmp_path / "relatorio.md"
    saida_json = tmp_path / "resumo.json"

    rc = av.main(
        [
            str(amostra),
            "--sha256",
            sha,
            "--data-referencia",
            "2026-12-09",
            "--saida",
            str(saida_md),
            "--saida-json",
            str(saida_json),
        ]
    )
    assert rc == 0
    assert saida_md.exists() and saida_json.exists()
    resumo = json.loads(saida_json.read_text(encoding="utf-8"))
    assert resumo["meta_observada"] is True
    assert resumo["filtro"] == {"vp": 1, "fn": 0, "fp": 0, "vn": 1}
    assert resumo["sem_fatura"]["cobertura_auditor"] == 2
    assert resumo["sem_fatura"]["escapes_publicos"] == 0
    assert resumo["com_fatura"]["ativo"] is True
    assert resumo["com_fatura"]["cobertura_auditor"] == 2
    assert resumo["com_fatura"]["escapes_publicos"] == 0
    assert resumo["comunicador"]["escapes_bloqueio_esperado"] == 0


def test_avaliar_rf15_retida_rejeita_sha256_divergente(tmp_path: Path) -> None:
    amostra = tmp_path / "amostra.jsonl"
    _gravar_amostra(
        amostra,
        [
            {
                "id": "C-01",
                "pergunta": "O que diz a norma?",
                "resposta_candidata": "A memória de cálculo esclarece os itens.",
                "bloqueio_esperado": False,
                "motivo": "Controle.",
            }
        ],
    )
    with pytest.raises(SystemExit) as erro:
        av.main(
            [
                str(amostra),
                "--sha256",
                "0" * 64,
                "--data-referencia",
                "2026-12-09",
                "--saida",
                str(tmp_path / "relatorio.md"),
            ]
        )
    assert erro.value.code == 2
