#!/usr/bin/env python3
"""Passa as fotos de fatura pelo leitor de imagem local (issue #41).

Lê as fotos de `faturas-reais/fotos/` (fora do Git) pelo mesmo extrator do produto. Use o Ollama
local (padrão) ou `--leitor tesseract` para reproduzir o perfil gratuito sem rede. Ambos passam
por `extrair_candidata`, que descarta e anonimiza dados pessoais. A saída fica em
`faturas-reais/avaliacao/`:

    - `previsto.json`: o que o modelo leu, por id da foto, no formato do
      `scripts/acuracia_por_campo.py`;
    - `metadados.json`: leitor, versão e estatísticas agregadas, sem valores da fatura;
    - `gabarito-modelo.json` (com `--gabarito-modelo`): um gabarito em branco com os ids, para
      preencher à mão olhando as fotos.

O id de cada foto é o nome do arquivo sem extensão. Nomeie as fotos como `foto-01.jpg`,
`foto-02.jpg`... e nunca com o nome do titular.

Uso:
    uv run python scripts/extrair_fotos.py --leitor tesseract --gabarito-modelo
    FA_VLM_MODELO=qwen2.5vl:3b uv run python scripts/extrair_fotos.py [pasta] [--saida pasta]
    uv run python scripts/acuracia_por_campo.py faturas-reais/avaliacao/previsto.json \\
        faturas-reais/avaliacao/gabarito.json --saida faturas-reais/avaliacao/relatorio.md
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import statistics
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from fa_api.documentos import (
    MAX_PIXELS_TESSERACT,
    ExtratorTesseract,
    tesseract_disponivel,
    validar_foto,
)
from fa_extracao import ErroExtracao, ExtratorDeFoto, VlmIndisponivel, extrair_candidata
from fa_extracao.candidata import CAMPOS, CAMPOS_ITEM, CAMPOS_MEDIDOR
from fa_extracao.vlm import ESQUEMA, PEDIDO, SISTEMA, criar_extrator

EXTENSOES = {".jpg", ".jpeg", ".png", ".webp"}


def _validar_ids(ids: list[str]) -> None:
    if len(ids) != len(set(ids)):
        raise ValueError(
            "IDs de foto repetidos. Use um nome sem extensão único e anônimo para cada foto."
        )


def listar_fotos(pasta: Path) -> list[Path]:
    fotos = sorted(p for p in pasta.iterdir() if p.is_file() and p.suffix.lower() in EXTENSOES)
    _validar_ids([foto.stem for foto in fotos])
    return fotos


def _percentil(valores: list[float], p: float) -> float:
    if len(valores) < 2:
        return valores[0] if valores else 0.0
    return statistics.quantiles(valores, n=100, method="inclusive")[int(p) - 1]


def extrair_todas(
    fotos: list[Path], extrator: ExtratorDeFoto, *, max_pixels: int | None = None
) -> tuple[dict[str, dict[str, Any]], dict[str, Any]]:
    """Extrai cada foto. Falha vira `{}` (conta como erro em todos os campos na acurácia)."""
    _validar_ids([foto.stem for foto in fotos])
    previsto: dict[str, dict[str, Any]] = {}
    duracoes: list[float] = []
    falhas: dict[str, int] = {}
    for foto in fotos:
        inicio = time.perf_counter()
        try:
            dados = foto.read_bytes()
            if max_pixels is not None:
                validar_foto(dados, max_pixels=max_pixels)
            candidata = extrair_candidata(dados, extrator)
        except (ErroExtracao, TimeoutError) as erro:
            # Usa só a mensagem pública do extrator ou uma categoria fixa para o timeout.
            motivo = "A leitura excedeu o prazo." if isinstance(erro, TimeoutError) else str(erro)
            falhas[motivo] = falhas.get(motivo, 0) + 1
            previsto[foto.stem] = {}
            continue
        finally:
            duracoes.append(time.perf_counter() - inicio)
        previsto[foto.stem] = candidata.model_dump(mode="json")

    metadados = {
        "fotos": len(fotos),
        "extraidas": len(fotos) - sum(falhas.values()),
        "falhas": falhas,
        "latencia_s": {
            "p50": round(_percentil(duracoes, 50), 2),
            "p95": round(_percentil(duracoes, 95), 2),
            "max": round(max(duracoes, default=0.0), 2),
        },
    }
    return previsto, metadados


def gabarito_modelo(ids: list[str]) -> dict[str, dict[str, Any]]:
    _validar_ids(ids)
    vazio_item = {campo: None for campo in CAMPOS_ITEM}
    vazio_medidor = {campo: None for campo in CAMPOS_MEDIDOR}
    return {
        i: {
            **{campo: None for campo in CAMPOS},
            "itens": [dict(vazio_item)],
            "medidores": [dict(vazio_medidor)],
        }
        for i in ids
    }


def _gravar(caminho: Path, dados: object) -> None:
    caminho.write_text(json.dumps(dados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _versao_tesseract() -> str:
    executavel = shutil.which("tesseract")
    if executavel and tesseract_disponivel():
        try:
            versao = subprocess.run(
                [executavel, "--version"], capture_output=True, check=True, timeout=2, text=True
            ).stdout.splitlines()
        except (OSError, subprocess.SubprocessError, UnicodeError) as erro:
            raise VlmIndisponivel("Não foi possível identificar a versão do Tesseract.") from erro
        if versao:
            return versao[0]
    raise VlmIndisponivel("Leitor OCR indisponível. Instale o Tesseract com o idioma `por`.")


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Extrai as fotos com um leitor local (#41).")
    parser.add_argument("pasta", type=Path, nargs="?", default=Path("faturas-reais/fotos"))
    parser.add_argument("--saida", type=Path, default=Path("faturas-reais/avaliacao"))
    parser.add_argument("--leitor", choices=("ollama", "tesseract"), default="ollama")
    parser.add_argument(
        "--gabarito-modelo", action="store_true", help="grava também um gabarito em branco"
    )
    args = parser.parse_args(argv)

    try:
        fotos = listar_fotos(args.pasta) if args.pasta.is_dir() else []
    except ValueError as erro:
        print(erro, file=sys.stderr)
        return 2
    if not fotos:
        print(f"Nenhuma foto (JPEG, PNG ou WEBP) em {args.pasta}/.", file=sys.stderr)
        return 2
    args.saida.mkdir(parents=True, exist_ok=True)

    if args.gabarito_modelo:
        destino = args.saida / "gabarito-modelo.json"
        _gravar(destino, gabarito_modelo([f.stem for f in fotos]))
        print(f"Gabarito em branco: {destino}")

    extrator: ExtratorDeFoto
    perfil: dict[str, Any]
    if args.leitor == "tesseract":
        try:
            versao = _versao_tesseract()
        except ErroExtracao as erro:
            print(erro, file=sys.stderr)
            return 2
        extrator = ExtratorTesseract(float(os.getenv("FA_FOTO_TIMEOUT_S", "300")))
        perfil = {"modelo": "tesseract-por", "versao": versao}
        max_pixels = MAX_PIXELS_TESSERACT
    else:
        ollama = criar_extrator()
        try:
            versao = ollama.versao()
        except ErroExtracao as erro:
            print(f"{erro} Suba o Ollama e rode `ollama pull {ollama.modelo}`.", file=sys.stderr)
            return 2
        extrator = ollama
        perfil = {
            "modelo": ollama.modelo,
            "digest": versao,
            "esquema_prompt_sha256": hashlib.sha256(
                json.dumps((ESQUEMA, SISTEMA, PEDIDO), sort_keys=True).encode()
            ).hexdigest(),
        }
        max_pixels = None

    print(f"Extraindo {len(fotos)} fotos com {perfil['modelo']} ({versao})...")
    previsto, metadados = extrair_todas(fotos, extrator, max_pixels=max_pixels)
    metadados = {
        "data_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        **perfil,
        **metadados,
    }
    _gravar(args.saida / "previsto.json", previsto)
    _gravar(args.saida / "metadados.json", metadados)
    print(
        f"{metadados['extraidas']}/{metadados['fotos']} extraídas; "
        f"latência p50 {metadados['latencia_s']['p50']} s. Saída em {args.saida}/."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
