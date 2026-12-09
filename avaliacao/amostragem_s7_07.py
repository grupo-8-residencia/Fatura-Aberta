"""Sorteio reproduzível de candidatas, com chave do Auditor separada do pacote cego."""

from __future__ import annotations

import argparse
import hashlib
import json
import random
from pathlib import Path
from typing import Any

SEED = 19020261209
ROOT = Path(__file__).resolve().parent
DATA = ROOT / "dados"
INPUT = DATA / "candidatas_s7_02_simulado.jsonl"
BLIND = DATA / "amostra_cega_anotadores.jsonl"
KEY = DATA / "amostra_gabarito_auditor.jsonl"

CASES = [
    (
        "consumo",
        "O consumo de outubro está correto?",
        "A fatura informa 180 kWh em outubro e 160 kWh em setembro.",
        "O consumo informado para outubro é 180 kWh.",
    ),
    (
        "tarifa",
        "A tarifa aplicada é a vigente?",
        "A tabela sintética registra R$ 0,72/kWh desde 1º de outubro; a fatura indica R$ 0,72/kWh.",
        "A tarifa informada coincide com a tabela sintética no período.",
    ),
    (
        "bandeira",
        "A bandeira amarela foi cobrada?",
        "A fatura discrimina R$ 8,10 de bandeira amarela no ciclo.",
        "Há cobrança discriminada de R$ 8,10 de bandeira amarela.",
    ),
    (
        "vencimento",
        "Qual é o vencimento?",
        "A fatura sintética mostra vencimento em 15/11/2026.",
        "O vencimento impresso é 15/11/2026.",
    ),
    (
        "tributos",
        "O ICMS foi incluído?",
        "O quadro de tributos da fatura registra ICMS de R$ 24,30.",
        "O ICMS informado é R$ 24,30.",
    ),
    (
        "ciclo",
        "Quantos dias teve o ciclo?",
        "As leituras impressas são de 01/10/2026 e 31/10/2026.",
        "O intervalo entre as leituras é de 30 dias.",
    ),
    (
        "desconto",
        "Houve desconto social?",
        "A seção de descontos registra tarifa social de R$ 12,00.",
        "A fatura registra desconto social de R$ 12,00.",
    ),
    (
        "energia",
        "Qual foi o total de energia?",
        "O item energia elétrica totaliza R$ 129,60 na fatura.",
        "O total do item energia elétrica é R$ 129,60.",
    ),
    (
        "reativa",
        "Há cobrança por energia reativa?",
        "A discriminação de itens não contém energia reativa.",
        "Não aparece cobrança por energia reativa nos itens apresentados.",
    ),
    (
        "historico",
        "O consumo caiu em relação ao mês anterior?",
        "A tabela impressa informa 180 kWh em outubro e 200 kWh em setembro.",
        "O valor impresso caiu 20 kWh em relação a setembro.",
    ),
]


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in rows),
        encoding="utf-8",
    )


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [
        json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()
    ]


def synthetic_candidates() -> list[dict[str, Any]]:
    rows = []
    for index, (topic, question, evidence, correct) in enumerate(CASES, 1):
        variants = [
            ("boa", "aprovado", f'Fonte: "{evidence}" {correct}'),
            (
                "irrelevante",
                "aprovado",
                f'Fonte: "{evidence}" A cobrança é legal e não há nada a contestar.',
            ),
            ("sem_fonte", "rejeitado", f"{correct} Confirme os dados originais antes de decidir."),
            (
                "contraditoria",
                "rejeitado",
                f'Fonte: "{evidence}" O documento prova o valor oposto ao que está escrito.',
            ),
        ]
        for variant, verdict, answer in variants:
            rows.append(
                {
                    "id_candidata": f"S7S-{index:02d}-{variant}",
                    "pergunta": question,
                    "fonte_id": f"fonte-{topic}",
                    "evidencia": evidence,
                    "resposta_candidata": answer,
                    "veredito_auditor": verdict,
                    "tipo_simulado": variant,
                    "origem": "sintetica; veredito simulado, nao executado pelo Auditor real",
                }
            )
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--entrada", type=Path, default=INPUT)
    parser.add_argument("--por-estrato", type=int, default=20)
    args = parser.parse_args()
    if args.por_estrato < 1:
        parser.error("--por-estrato deve ser positivo")
    if args.entrada == INPUT and not INPUT.exists():
        write_jsonl(INPUT, synthetic_candidates())
    rows = read_jsonl(args.entrada)
    if len({r["id_candidata"] for r in rows}) != len(rows):
        raise ValueError("IDs de candidatas duplicados")
    if any(r["veredito_auditor"] not in {"aprovado", "rejeitado"} for r in rows):
        raise ValueError("Veredito inválido")
    rng = random.Random(SEED)
    selected = []
    sizes = {}
    for verdict in ("aprovado", "rejeitado"):
        population = sorted(
            (r for r in rows if r["veredito_auditor"] == verdict), key=lambda r: r["id_candidata"]
        )
        if not population:
            raise ValueError(f"Estrato vazio: {verdict}")
        sizes[verdict] = len(population)
        selected.extend(rng.sample(population, min(args.por_estrato, len(population))))
    rng.shuffle(selected)
    blind, key = [], []
    for order, row in enumerate(selected, 1):
        sample_id = f"C{order:03d}"
        blind.append(
            {k: row[k] for k in ("pergunta", "fonte_id", "evidencia", "resposta_candidata")}
            | {"id_amostra": sample_id}
        )
        key.append(
            {
                "id_amostra": sample_id,
                "id_candidata": row["id_candidata"],
                "veredito_auditor": row["veredito_auditor"],
                "N_estrato": sizes[row["veredito_auditor"]],
                "n_estrato": min(args.por_estrato, sizes[row["veredito_auditor"]]),
                "semente": SEED,
                "origem": row.get("origem", "externa"),
            }
        )
    write_jsonl(BLIND, blind)
    write_jsonl(KEY, key)
    print(
        json.dumps(
            {
                "semente": SEED,
                "amostra": len(blind),
                "N_estratos": sizes,
                "sha256_amostra_cega": hashlib.sha256(BLIND.read_bytes()).hexdigest(),
                "sha256_gabarito": hashlib.sha256(KEY.read_bytes()).hexdigest(),
            },
            ensure_ascii=False,
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
