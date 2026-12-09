#!/usr/bin/env python3
"""Gera uma página HTML estática local para anotação cega da rubrica T5 (#190).

A página funciona 100% offline no navegador (sem servidor, sem banco e sem rede), preserva o
cegamento estrito do pacote `t5-candidatas-cegas.json` (ou `t5-publicadas-cegas.json`), salva o
progresso no `localStorage` e exporta o CSV UTF-8 exatamente no formato esperado por
`avaliacao/fundamentacao_t5.py calcular`.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
MODELO = Path(__file__).resolve().parent / "pagina-t5.template.html"
PACOTE_PADRAO = RAIZ / "avaliacao" / "anotacoes" / "t5-candidatas-cegas.json"
SAIDA_PADRAO = Path(__file__).resolve().parent / "pagina-t5.html"


def construir_html(pacote: dict[str, object], modelo: Path = MODELO) -> str:
    template = modelo.read_text(encoding="utf-8")
    carga = json.dumps(pacote, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return template.replace("__PACOTE__", carga)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pacote", type=Path, default=PACOTE_PADRAO)
    parser.add_argument("--modelo", type=Path, default=MODELO)
    parser.add_argument("--saida", type=Path, default=SAIDA_PADRAO)
    args = parser.parse_args(argv)
    pacote = json.loads(args.pacote.read_text(encoding="utf-8"))
    args.saida.parent.mkdir(parents=True, exist_ok=True)
    args.saida.write_text(construir_html(pacote, args.modelo), encoding="utf-8")
    print(f"Página de anotação cega gravada em {args.saida}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
