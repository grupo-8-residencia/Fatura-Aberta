"""Métricas de rótulos independentes; o veredito só define os estratos."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any

from amostragem_s7_07 import DATA, read_jsonl

JUIZ_LLM_ATIVO = False
DIMENSIONS = ("fundamentacao", "relevancia_citacao", "correcao_explicacao")
LABELS = {"sim", "nao", "na"}


def cohen_kappa(pairs: list[tuple[str, str]]) -> dict[str, Any]:
    n = len(pairs)
    if n == 0:
        return {"n": 0, "concordancia": None, "kappa": None}
    first = Counter(a for a, _ in pairs)
    second = Counter(b for _, b in pairs)
    observed = sum(a == b for a, b in pairs) / n
    expected = sum(first[label] * second[label] for label in LABELS) / (n * n)
    kappa = None if expected == 1 else (observed - expected) / (1 - expected)
    return {
        "n": n,
        "concordancia": round(observed, 6),
        "kappa": None if kappa is None else round(kappa, 6),
    }


def indexed(path: Path) -> dict[str, dict[str, Any]]:
    rows = read_jsonl(path)
    result = {row["id_amostra"]: row for row in rows}
    if len(result) != len(rows):
        raise ValueError(f"IDs duplicados em {path}")
    return result


def main() -> None:
    assert JUIZ_LLM_ATIVO is False, "O juiz LLM deve permanecer desligado"
    pedro = indexed(DATA / "anotacoes_pedro.jsonl")
    raissa = indexed(DATA / "anotacoes_raissa.jsonl")
    key = indexed(DATA / "amostra_gabarito_auditor.jsonl")
    if not pedro or pedro.keys() != raissa.keys() or pedro.keys() != key.keys():
        raise ValueError("Anotações e gabarito devem conter os mesmos IDs")
    for row in (*pedro.values(), *raissa.values()):
        if any(row.get(dim) not in LABELS for dim in DIMENSIONS):
            raise ValueError("Rótulo inválido")

    ids = sorted(key)
    agreement = {}
    pooled = []
    for dim in DIMENSIONS:
        pairs = [(pedro[id_][dim], raissa[id_][dim]) for id_ in ids]
        agreement[dim] = cohen_kappa(pairs)
        pooled.extend(pairs)
    agreement["global_micro"] = cohen_kappa(pooled)

    quality = {}
    for verdict in ("aprovado", "rejeitado"):
        group = [id_ for id_ in ids if key[id_]["veredito_auditor"] == verdict]
        if not group:
            raise ValueError(f"Estrato vazio: {verdict}")
        scores = {}
        for name, labels_by_id in (("pedro", pedro), ("raissa", raissa)):
            good = sum(
                labels_by_id[id_]["fundamentacao"] == "sim"
                and labels_by_id[id_]["correcao_explicacao"] == "sim"
                for id_ in group
            )
            scores[name] = {"boas": good, "total": len(group), "taxa": round(good / len(group), 6)}
        quality[verdict] = scores
    # O veredito não entra na fórmula da qualidade; apenas particiona a apresentação.
    overall = {}
    for name, labels_by_id in (("pedro", pedro), ("raissa", raissa)):
        good = sum(
            labels_by_id[id_]["fundamentacao"] == "sim"
            and labels_by_id[id_]["correcao_explicacao"] == "sim"
            for id_ in ids
        )
        overall[name] = {"boas": good, "total": len(ids), "taxa": round(good / len(ids), 6)}

    weighted = {}
    for name in ("pedro", "raissa"):
        numerator = 0.0
        denominator = 0
        for verdict in ("aprovado", "rejeitado"):
            group = [id_ for id_ in ids if key[id_]["veredito_auditor"] == verdict]
            population_sizes = {key[id_]["N_estrato"] for id_ in group}
            if len(population_sizes) != 1:
                raise ValueError("N_estrato inconsistente")
            population_size = population_sizes.pop()
            numerator += quality[verdict][name]["boas"] * population_size / len(group)
            denominator += population_size
        weighted[name] = round(numerator / denominator, 6)

    simulated = all(
        "SIMULADA" in row.get("origem", "") for row in (*pedro.values(), *raissa.values())
    )
    result = {
        "juiz_llm_ativo": JUIZ_LLM_ATIVO,
        "origem_anotacoes": "simulada" if simulated else "verificar_proveniencia_humana",
        "n": len(ids),
        "concordancia": agreement,
        "qualidade_factual_e_explicativa": {
            "por_estrato": quality,
            "global_amostral": overall,
            "global_ponderada_por_N_estrato": weighted,
        },
        "aviso": "Resultados simulados demonstram o método; "
        "não validam a T5 nem encerram a issue #190."
        if simulated
        else "Confirmar autoria, cegamento e conciliação humana antes "
        "de publicar como resultado final.",
    }
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
