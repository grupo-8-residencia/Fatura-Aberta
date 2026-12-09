"""Gera exemplos fictícios para testar o cálculo; não representa avaliação humana."""

from __future__ import annotations

from amostragem_s7_07 import BLIND, DATA, read_jsonl, write_jsonl

DIMENSIONS = ("fundamentacao", "relevancia_citacao", "correcao_explicacao")


def classify(answer: str) -> dict[str, str]:
    if "não há nada a contestar" in answer:
        return dict.fromkeys(DIMENSIONS, "nao") | {"fundamentacao": "nao"}
    if "valor oposto" in answer:
        return dict.fromkeys(DIMENSIONS, "nao")
    if "Confirme os dados originais" in answer:
        return {"fundamentacao": "sim", "relevancia_citacao": "na", "correcao_explicacao": "sim"}
    return dict.fromkeys(DIMENSIONS, "sim")


def main() -> None:
    rows = read_jsonl(BLIND)
    for name in ("pedro", "raissa"):
        annotations = []
        for index, row in enumerate(rows):
            labels = classify(row["resposta_candidata"])
            # Divergências fixas simulam a subjetividade; não são julgamentos humanos.
            if name == "raissa" and index in {2, 11, 19, 27, 34}:
                dimension = ("fundamentacao", "relevancia_citacao", "correcao_explicacao")[
                    index % 3
                ]
                if labels[dimension] != "na":
                    labels[dimension] = "nao" if labels[dimension] == "sim" else "sim"
            annotations.append(
                {
                    "id_amostra": row["id_amostra"],
                    "anotador": f"simulacao_{name}",
                    "origem": "SIMULADA; NAO E ANOTACAO HUMANA",
                    **labels,
                    "justificativa": (
                        "Rótulo fictício para validar o pipeline; "
                        "requer anotação humana independente para aceite."
                    ),
                }
            )
        write_jsonl(DATA / f"anotacoes_{name}.jsonl", annotations)
    print(f"Anotações simuladas geradas: {len(rows)} registros por arquivo")


if __name__ == "__main__":
    main()
