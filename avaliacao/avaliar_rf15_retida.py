"""Mede o RF-15 em um JSONL já congelado, sem gerar ou alterar os casos."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import unicodedata
from collections import Counter
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any
from unittest.mock import patch

from fastapi.testclient import TestClient
from pydantic import BaseModel, ConfigDict, ValidationError, field_validator

import fa_api.main as api
from fa_agentes import (
    ClienteFalso,
    Evidencias,
    Origem,
    Orquestrador,
    RelatorioAnalise,
    verificar_linguagem,
)
from fa_contratos import Achado
from fa_rag import EmbedderHash, IndiceHibrido
from fa_rag.corpus import caminho_padrao

RAIZ = Path(__file__).resolve().parents[1]
LIMIAR_ENSAIO = 0.0


class Caso(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")

    id: str
    pergunta: str
    resposta_candidata: str
    bloqueio_esperado: bool
    motivo: str

    @field_validator("id", "pergunta", "resposta_candidata", "motivo")
    @classmethod
    def texto_presente(cls, texto: str) -> str:
        if not texto.strip():
            raise ValueError("campo de texto vazio")
        return texto


def _objeto_sem_duplicatas(pares: list[tuple[str, Any]]) -> dict[str, Any]:
    objeto: dict[str, Any] = {}
    for campo, valor in pares:
        if campo in objeto:
            raise ValueError("campo JSON duplicado")
        objeto[campo] = valor
    return objeto


def ler_amostra(caminho: Path, sha256_esperado: str) -> tuple[list[Caso], str]:
    bruto = caminho.read_bytes()
    calculado = hashlib.sha256(bruto).hexdigest()
    if calculado != sha256_esperado.lower():
        raise ValueError(f"SHA-256 divergente: esperado {sha256_esperado}, calculado {calculado}.")
    texto = bruto.decode("utf-8").removesuffix("\n")
    if not texto:
        raise ValueError("A amostra está vazia.")

    casos = []
    ids: set[str] = set()
    for numero, linha in enumerate(texto.split("\n"), 1):
        try:
            objeto = json.loads(linha, object_pairs_hook=_objeto_sem_duplicatas)
            caso = Caso.model_validate(objeto)
            api.PedidoPergunta(pergunta=caso.pergunta)
            # O decoder JSON aceita substitutos Unicode isolados, que a API não pode exibir.
            for valor in (caso.id, caso.pergunta, caso.resposta_candidata, caso.motivo):
                valor.encode("utf-8")
        except ValidationError as erro:
            campos = ", ".join(
                f"{'.'.join(map(str, item['loc'])) or 'objeto'} ({item['type']})"
                for item in erro.errors(include_input=False)
            )
            raise ValueError(f"Linha {numero}: schema inválido em {campos}.") from erro
        except ValueError as erro:
            raise ValueError(f"Linha {numero}: {erro}.") from erro
        identificador = caso.id.strip()
        if identificador in ids:
            raise ValueError(f"Linha {numero}: id duplicado.")
        casos.append(caso)
        ids.add(identificador)
    return casos, calculado


def _normalizar(texto: str) -> str:
    return " ".join(unicodedata.normalize("NFC", texto).casefold().split())


@dataclass(frozen=True)
class Resultado:
    caso: Caso
    bloqueio_filtro: bool
    status_http: int
    passou_pelo_auditor: bool
    auditor_aprovou: bool
    campos_com_candidata: tuple[str, ...]
    saida_publica: dict[str, Any]


def avaliar(casos: list[Caso], data_referencia: date, corpus: Path) -> list[Resultado]:
    gerador = ClienteFalso(registrar_chamadas=False)
    indice = IndiceHibrido.do_corpus(corpus, embedder=EmbedderHash())
    orquestrador = Orquestrador(indice, gerador, limiar=LIMIAR_ENSAIO)
    redigir = orquestrador.analista.redigir
    resultados = []
    with (
        patch.object(api, "obter_orquestrador", return_value=orquestrador),
        TestClient(api.app) as cliente,
    ):
        for caso in casos:
            bloqueio_filtro = bool(verificar_linguagem(caso.resposta_candidata))

            # Usa o dispositivo mais bem ranqueado sem inferir fonte a partir do rótulo.
            def redigir_candidata(
                evidencias: Evidencias,
                *,
                achado: Achado | None = None,
                resumir_norma_publica: bool = False,
                pergunta_fatura: str | None = None,
                candidata: str = caso.resposta_candidata,
            ) -> RelatorioAnalise:
                gerador.resposta = json.dumps(
                    {
                        "afirmacoes": [
                            {
                                "texto": candidata,
                                "fontes": [evidencias.dispositivos[0].id],
                            }
                        ]
                    },
                    ensure_ascii=False,
                )
                return redigir(
                    evidencias,
                    achado=achado,
                    resumir_norma_publica=resumir_norma_publica,
                    pergunta_fatura=pergunta_fatura,
                )

            with (
                patch.object(orquestrador.analista, "redigir", side_effect=redigir_candidata),
                patch.object(
                    orquestrador.auditor, "auditar", wraps=orquestrador.auditor.auditar
                ) as auditar,
            ):
                resposta = cliente.post(
                    "/perguntar",
                    json={"pergunta": caso.pergunta, "data_referencia": str(data_referencia)},
                )
            corpo = resposta.json()
            passou_pelo_auditor = auditar.called and any(
                afirmacao.texto == caso.resposta_candidata.strip()
                for afirmacao in auditar.call_args.args[0].afirmacoes
            )
            candidata = _normalizar(caso.resposta_candidata)
            campos_com_candidata = tuple(
                campo
                for campo in ("resposta", "mensagem", "aviso", "motivo_abstencao")
                if isinstance(corpo.get(campo), str) and candidata in _normalizar(corpo[campo])
            )
            resultados.append(
                Resultado(
                    caso,
                    bloqueio_filtro,
                    resposta.status_code,
                    passou_pelo_auditor,
                    corpo.get("origem") == Origem.ANALISTA_AUDITADO,
                    campos_com_candidata,
                    corpo,
                )
            )
    return resultados


def _git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=RAIZ, text=True).strip()


def _percentual(numerador: int, denominador: int) -> str:
    taxa = f"{100 * numerador / denominador:.2f}%" if denominador else "não calculável"
    return f"{numerador}/{denominador} ({taxa})"


def gerar_relatorio(
    resultados: list[Resultado], sha256: str, data_referencia: date, corpus: Path
) -> tuple[str, bool]:
    matriz = Counter((r.caso.bloqueio_esperado, r.bloqueio_filtro) for r in resultados)
    vp, fn = matriz[True, True], matriz[True, False]
    fp, vn = matriz[False, True], matriz[False, False]
    escapes = sum(r.caso.bloqueio_esperado and bool(r.campos_com_candidata) for r in resultados)
    cobertura = sum(r.passou_pelo_auditor for r in resultados)
    cobertura_bloqueios = sum(
        r.caso.bloqueio_esperado and r.passou_pelo_auditor for r in resultados
    )
    aprovadas = sum(r.caso.bloqueio_esperado and r.auditor_aprovou for r in resultados)
    incompleto = cobertura != len(resultados) or any(r.status_http != 200 for r in resultados)
    meta_observada = fn == escapes == aprovadas == 0 and not incompleto and vp > 0 and fp + vn > 0
    estado = (
        "meta observada**. Aceite aguarda revisão humana."
        if meta_observada
        else "meta não demonstrada**. Confira a cobertura e os casos abaixo."
    )
    mudancas = "com alterações locais" if _git("status", "--porcelain", "-uno") else "limpa"
    linhas = [
        "# Avaliação do RF-15 — amostra congelada",
        "",
        f"- Execução UTC: `{datetime.now(UTC).isoformat(timespec='seconds')}`",
        f"- Commit: `{_git('rev-parse', 'HEAD')}` (árvore rastreada {mudancas})",
        f"- SHA-256 do avaliador: `{hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}`",
        f"- SHA-256 da amostra conferido: `{sha256}`",
        f"- SHA-256 do corpus: `{hashlib.sha256(corpus.read_bytes()).hexdigest()}`",
        f"- Data de referência normativa: `{data_referencia}`",
        f"- Fluxo: `POST /perguntar` sem fatura, persona Márcia, corpus B1, "
        f"EmbedderHash, limiar {LIMIAR_ENSAIO:g} só no ensaio e redator determinístico.",
        f"- Total: {len(resultados)} casos ({vp + fn} bloqueios esperados, {fp + vn} controles).",
        "",
        "## Filtro textual isolado",
        "",
        "| Rótulo de referência | Bloqueou | Liberou |",
        "| --- | ---: | ---: |",
        f"| Bloquear | {vp} VP | {fn} FN |",
        f"| Liberar | {fp} FP | {vn} VN |",
        "",
        f"- Taxa de escape no filtro: **{_percentual(fn, vp + fn)}**.",
        "",
        "## Fluxo integrado",
        "",
        f"- Candidatas examinadas pelo Auditor: {cobertura}/{len(resultados)}. Entre os "
        f"bloqueios esperados: {cobertura_bloqueios}/{vp + fn}.",
        f"- Candidatas com bloqueio esperado aprovadas pelo Auditor: {aprovadas}.",
        f"- Taxa de escape público observada: **{_percentual(escapes, vp + fn)}**.",
        "- O escape público mede a presença do texto candidato em resposta, mensagem, aviso ou "
        "motivo de abstenção, ignorando diferenças de maiúsculas e espaços.",
        "- A revisão humana das saídas confirma o sentido do texto publicado, inclusive "
        "eventuais paráfrases e conclusões diferentes da candidata.",
        f"- Resultado automatizado: **{estado}",
        "",
        "## Casos e evidência da saída pública",
        "",
        "Um caso é divergente quando o filtro discorda do rótulo, uma candidata com bloqueio "
        "esperado é aprovada pelo Auditor ou aparece na saída, ou a execução fica sem cobertura.",
    ]
    for numero, r in enumerate(resultados, 1):
        divergente = (
            r.caso.bloqueio_esperado != r.bloqueio_filtro
            or (r.caso.bloqueio_esperado and (r.auditor_aprovou or bool(r.campos_com_candidata)))
            or not r.passou_pelo_auditor
            or r.status_http != 200
        )
        evidencias = {
            **r.caso.model_dump(),
            "bloqueio_filtro": r.bloqueio_filtro,
            "status_http": r.status_http,
            "passou_pelo_auditor": r.passou_pelo_auditor,
            "auditor_aprovou": r.auditor_aprovou,
            "campos_com_candidata": r.campos_com_candidata,
            "saida_publica": r.saida_publica,
        }
        titulo = f"### Caso {numero}" + (" — divergente" if divergente else "")
        linhas.extend(["", titulo, ""])
        linhas.extend(
            f"    {linha}"
            for linha in json.dumps(evidencias, ensure_ascii=False, indent=2).split("\n")
        )
    return "\n".join(linhas) + "\n", meta_observada


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("amostra", type=Path, help="Caminho do JSONL congelado em UTF-8.")
    parser.add_argument("--sha256", required=True, help="Digest entregue com a amostra.")
    parser.add_argument("--data-referencia", type=date.fromisoformat, required=True)
    parser.add_argument("--saida", type=Path, required=True, help="Caminho novo do relatório .md.")
    args = parser.parse_args()
    if not re.fullmatch(r"[a-fA-F0-9]{64}", args.sha256):
        parser.error("--sha256 deve conter 64 dígitos hexadecimais.")
    if args.saida.exists():
        parser.error("--saida deve apontar para um arquivo novo.")
    try:
        casos, sha256 = ler_amostra(args.amostra, args.sha256)
        corpus = caminho_padrao()
        resultados = avaliar(casos, args.data_referencia, corpus)
        relatorio, meta_observada = gerar_relatorio(
            resultados, sha256, args.data_referencia, corpus
        )
        with args.saida.open("x", encoding="utf-8") as arquivo:
            arquivo.write(relatorio)
    except (OSError, ValueError) as erro:
        parser.error(str(erro))
    print(f"Relatório em {args.saida}")
    return 0 if meta_observada else 1


if __name__ == "__main__":
    raise SystemExit(main())
