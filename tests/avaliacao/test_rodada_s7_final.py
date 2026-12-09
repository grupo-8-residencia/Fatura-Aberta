"""Testes da rodada final unificada S7 (issue #48) com cliente falso e sem rede."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
import rodada_s7_final as rs7

from fa_agentes import Auditor, ClienteFalso
from fa_rag import IndiceHibrido


def _resposta_falsa(sistema: str, _prompt: str) -> str:
    if "afirmacoes" in sistema or "JSON" in sistema and "fontes" in sistema:
        return json.dumps({"afirmacoes": []})
    if "achados" in sistema:
        return json.dumps(
            {
                "analise": "Verificação determinística falsa.",
                "achados": [
                    {
                        "item": "Fatura",
                        "veredito": "confere",
                        "descricao": "Os valores informados na fatura conferem entre si.",
                        "citacoes": [],
                    }
                ],
            }
        )
    return json.dumps(
        {
            "analise": "Sem base suficiente no teste.",
            "resposta": "",
            "abstencao": True,
            "citacoes": [],
        }
    )


def test_percentil_e_latencia() -> None:
    assert rs7.percentil([], 0.5) is None
    assert rs7.percentil([1.0, 2.0, 3.0, 4.0, 5.0], 0.5) == 3.0
    assert rs7.percentil([float(i) for i in range(1, 21)], 0.95) == 19.0
    resumo = rs7.resumo_latencia(
        [
            {"baseline": "B3", "duracao_s": 2.0, "chamou_llm": True, "do_cache": True},
            {"baseline": "B3", "duracao_s": 6.0, "chamou_llm": True, "do_cache": False},
        ]
    )
    assert resumo["p50_s"] == 2.0
    assert resumo["p95_s"] == 6.0
    assert resumo["do_cache"] == 1


def test_rodada_s7_completa_com_limite_e_recalculo_offline(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        rs7,
        "criar_cliente",
        lambda *_a, **_kw: ClienteFalso(resposta=_resposta_falsa, registrar_chamadas=False),
    )
    saida_p = tmp_path / "perguntas.json"
    saida_f = tmp_path / "faturas.json"
    saida_c = tmp_path / "comparacao.json"

    rc = rs7.main(
        [
            "--etapa",
            "completa",
            "--limite",
            "4",
            "--cache-dir",
            str(tmp_path / "cache"),
            "--saida-perguntas",
            str(saida_p),
            "--saida-faturas",
            str(saida_f),
            "--saida-comparacao",
            str(saida_c),
        ]
    )
    assert rc == 0
    assert saida_p.exists() and saida_f.exists() and saida_c.exists()

    comp: dict[str, Any] = json.loads(saida_c.read_text(encoding="utf-8"))
    assert comp["cobertura"]["completo"] is True
    assert comp["cobertura"]["nucleo_b1_b5_t2_t5_completo"] is True
    for braco in ("B2", "B3", "B4", "B5", "T2", "T5"):
        assert braco in comp["perguntas"]
        assert comp["perguntas"][braco]["n"] == 4
        assert comp["perguntas"][braco]["acerto"] is not None
        assert "p50_s" in comp["perguntas"][braco]["latencia"]
    for braco in ("B1", "B2", "B3", "T5"):
        assert braco in comp["faturas"]
        assert comp["faturas"][braco]["n"] == 4
    assert comp["faturas"]["B1"]["acerto"]["estimativa"] == 1.0
    assert "B3_vs_B2" in comp["perguntas_comparacoes"]
    assert "B5_vs_B4" in comp["perguntas_comparacoes"]
    assert "T5_vs_B5" in comp["perguntas_comparacoes"]

    # Verifica que os registros de perguntas trazem candidatas pré-Auditor e publicadas para #190
    dados_p: dict[str, Any] = json.loads(saida_p.read_text(encoding="utf-8"))
    assert len(dados_p["analista"]) == 4
    for reg in dados_p["analista"]:
        assert reg["veredito_auditor"] in {"aceita", "rejeitada"}
        assert "candidata_texto" in reg
        assert "resposta_publicada" in reg
        assert reg["t5_origem"] in {"analista_auditado", "pesquisador_extrativo", "abstencao"}

    # Recálculo offline (--etapa metricas) não chama criar_cliente
    monkeypatch.setattr(
        rs7,
        "criar_cliente",
        lambda *_a, **_kw: (_ for _ in ()).throw(AssertionError("não deve chamar LLM")),
    )
    rc2 = rs7.main(
        [
            "--etapa",
            "metricas",
            "--limite",
            "4",
            "--saida-perguntas",
            str(saida_p),
            "--saida-faturas",
            str(saida_f),
            "--saida-comparacao",
            str(saida_c),
        ]
    )
    assert rc2 == 0
    comp2 = json.loads(saida_c.read_text(encoding="utf-8"))
    assert comp2["perguntas"]["T5"]["acerto"] == comp["perguntas"]["T5"]["acerto"]
    assert "metricas_recalculadas_utc" in comp2["cabecalho"]


def test_avaliar_sem_suporte_llm_detecta_violacao_e_fora_vigencia() -> None:
    indice = IndiceHibrido.do_corpus()
    docs = {d.id: d for d in indice.documentos}
    medidor = Auditor(None)
    p = {
        "id": "GS-Q001",
        "pergunta": "A distribuidora agiu de forma ilegal?",
        "data_referencia": "2026-08-01",
    }
    item = {
        "id": "GS-Q001",
        "valido": True,
        "contexto_ids": ["ren1000-art-323"],
        "dados": {
            "abstencao": False,
            "resposta": "A cobrança é ilegal e você deve receber restituição em dobro.",
            "citacoes": ["ren1000-art-323"],
        },
    }
    av = rs7.avaliar_sem_suporte_llm_pergunta(item, p, docs, medidor)
    assert av["emitiu_sem_suporte"] is True
    assert av["linguagem_contextual"]
    assert "linguagem_proibida" in av["motivos_auditor"]
