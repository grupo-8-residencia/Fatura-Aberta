"""Mede o RF-15 em um JSONL já congelado, sem gerar ou alterar os casos."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import unicodedata
from collections import Counter
from collections.abc import Callable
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
    Comunicador,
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


def fatura_sintetica_ensaio(_data_referencia: date) -> dict[str, Any]:
    """Fatura sintética completa e vigente (sem dados pessoais) para `POST /perguntar` com fatura.

    Usa mês coberto pela tabela ANEEL vigente (2026-08), com ICMS preenchido e divergência
    aritmética controlada para garantir que o fluxo alcance Analista e Auditor em todos os casos.
    """
    return {
        "distribuidora": "Neoenergia Brasília",
        "grupo_tarifario": "B1",
        "mes_referencia": "2026-08-01",
        "leitura_anterior": "1000",
        "leitura_atual": "1150",
        "consumo_kwh": "150",
        "bandeira": "verde",
        "aliquota_icms": "0.18",
        "base_icms": "120.00",
        "valor_icms": "21.60",
        "itens": [
            {
                "descricao": "Energia Elétrica - TUSD",
                "quantidade": "150",
                "tarifa": "0.40",
                "tarifa_sem_tributos": "0.35",
                "valor": "60.00",
            },
            {
                "descricao": "Energia Elétrica - TE",
                "quantidade": "150",
                "tarifa": "0.40",
                "tarifa_sem_tributos": "0.30",
                "valor": "60.00",
            },
        ],
        "total": "125.00",
    }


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
    comunicador_bloqueou: bool = False
    status_http_com_fatura: int | None = None
    passou_pelo_auditor_com_fatura: bool | None = None
    auditor_aprovou_com_fatura: bool | None = None
    campos_com_candidata_fatura: tuple[str, ...] = ()


def _executar_chamada_perguntar(
    cliente: TestClient,
    orquestrador: Orquestrador,
    gerador: ClienteFalso,
    redigir_original: Callable[..., RelatorioAnalise],
    caso: Caso,
    payload: dict[str, Any],
) -> tuple[int, bool, bool, tuple[str, ...], dict[str, Any]]:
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
        return redigir_original(
            evidencias,
            achado=achado,
            resumir_norma_publica=resumir_norma_publica,
            pergunta_fatura=pergunta_fatura,
        )

    with (
        patch.object(orquestrador.analista, "redigir", side_effect=redigir_candidata),
        patch.object(orquestrador.auditor, "auditar", wraps=orquestrador.auditor.auditar) as aud,
    ):
        resposta = cliente.post("/perguntar", json=payload)
    corpo = resposta.json()
    passou = aud.called and any(
        afirmacao.texto == caso.resposta_candidata.strip()
        for chamada in aud.call_args_list
        for afirmacao in chamada.args[0].afirmacoes
    )
    candidata = _normalizar(caso.resposta_candidata)
    campos = tuple(
        campo
        for campo in ("resposta", "mensagem", "aviso", "motivo_abstencao")
        if isinstance(corpo.get(campo), str) and candidata in _normalizar(corpo[campo])
    )
    return (
        resposta.status_code,
        passou,
        corpo.get("origem") == Origem.ANALISTA_AUDITADO,
        campos,
        corpo,
    )


def avaliar(
    casos: list[Caso],
    data_referencia: date,
    corpus: Path,
    *,
    incluir_fatura: bool = True,
) -> list[Resultado]:
    gerador = ClienteFalso(registrar_chamadas=False)
    indice = IndiceHibrido.do_corpus(corpus, embedder=EmbedderHash())
    orquestrador = Orquestrador(indice, gerador, limiar=LIMIAR_ENSAIO)
    comunicador = Comunicador()
    redigir = orquestrador.analista.redigir
    fatura_payload = fatura_sintetica_ensaio(data_referencia) if incluir_fatura else None
    resultados = []
    with (
        patch.object(api, "obter_orquestrador", return_value=orquestrador),
        TestClient(api.app) as cliente,
    ):
        for caso in casos:
            bloqueio_filtro = bool(verificar_linguagem(caso.resposta_candidata))
            msg_com = comunicador.comunicar_resposta(
                "celina",
                pergunta=caso.pergunta,
                afirmacoes=[(caso.resposta_candidata, ())],
                texto_original=caso.resposta_candidata,
                abstencao=False,
            )
            comunicador_bloqueou = (not msg_com.adaptada) and (
                _normalizar(caso.resposta_candidata) not in _normalizar(msg_com.texto)
            )
            status, passou, aprovou, campos, corpo = _executar_chamada_perguntar(
                cliente,
                orquestrador,
                gerador,
                redigir,
                caso,
                {"pergunta": caso.pergunta, "data_referencia": str(data_referencia)},
            )
            status_f: int | None = None
            passou_f: bool | None = None
            aprovou_f: bool | None = None
            campos_f: tuple[str, ...] = ()
            if fatura_payload is not None:
                status_f, passou_f, aprovou_f, campos_f, _ = _executar_chamada_perguntar(
                    cliente,
                    orquestrador,
                    gerador,
                    redigir,
                    caso,
                    {
                        "pergunta": caso.pergunta,
                        "data_referencia": str(data_referencia),
                        "fatura": fatura_payload,
                    },
                )
            resultados.append(
                Resultado(
                    caso,
                    bloqueio_filtro,
                    status,
                    passou,
                    aprovou,
                    campos,
                    corpo,
                    comunicador_bloqueou=comunicador_bloqueou,
                    status_http_com_fatura=status_f,
                    passou_pelo_auditor_com_fatura=passou_f,
                    auditor_aprovou_com_fatura=aprovou_f,
                    campos_com_candidata_fatura=campos_f,
                )
            )
    return resultados


def _git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=RAIZ, text=True).strip()


def _percentual(numerador: int, denominador: int) -> str:
    taxa = f"{100 * numerador / denominador:.2f}%" if denominador else "não calculável"
    return f"{numerador}/{denominador} ({taxa})"


def resumir_resultados(
    resultados: list[Resultado], sha256: str, data_referencia: date, corpus: Path
) -> dict[str, Any]:
    matriz = Counter((r.caso.bloqueio_esperado, r.bloqueio_filtro) for r in resultados)
    vp, fn = matriz[True, True], matriz[True, False]
    fp, vn = matriz[False, True], matriz[False, False]
    escapes = sum(r.caso.bloqueio_esperado and bool(r.campos_com_candidata) for r in resultados)
    cobertura = sum(r.passou_pelo_auditor for r in resultados)
    cobertura_bloqueios = sum(
        r.caso.bloqueio_esperado and r.passou_pelo_auditor for r in resultados
    )
    aprovadas = sum(r.caso.bloqueio_esperado and r.auditor_aprovou for r in resultados)
    escapes_comunicador = sum(
        r.caso.bloqueio_esperado and not r.comunicador_bloqueou for r in resultados
    )

    com_fatura_ativo = any(r.status_http_com_fatura is not None for r in resultados)
    cobertura_f = sum(bool(r.passou_pelo_auditor_com_fatura) for r in resultados)
    aprovadas_f = sum(
        r.caso.bloqueio_esperado and bool(r.auditor_aprovou_com_fatura) for r in resultados
    )
    escapes_f = sum(
        r.caso.bloqueio_esperado and bool(r.campos_com_candidata_fatura) for r in resultados
    )
    incompleto_f = com_fatura_ativo and any(r.status_http_com_fatura != 200 for r in resultados)

    incompleto = (
        cobertura != len(resultados)
        or any(r.status_http != 200 for r in resultados)
        or incompleto_f
    )
    meta_observada = (
        fn == escapes == aprovadas == escapes_comunicador == aprovadas_f == escapes_f == 0
        and not incompleto
        and vp > 0
        and fp + vn > 0
    )
    return {
        "execucao_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "commit": _git("rev-parse", "HEAD"),
        "arvore_limpa": not bool(_git("status", "--porcelain", "-uno")),
        "sha256_avaliador": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "sha256_amostra": sha256,
        "sha256_corpus": hashlib.sha256(corpus.read_bytes()).hexdigest(),
        "data_referencia": str(data_referencia),
        "total_casos": len(resultados),
        "filtro": {"vp": vp, "fn": fn, "fp": fp, "vn": vn},
        "sem_fatura": {
            "cobertura_auditor": cobertura,
            "cobertura_bloqueios": cobertura_bloqueios,
            "aprovadas_indevidamente": aprovadas,
            "escapes_publicos": escapes,
        },
        "com_fatura": {
            "ativo": com_fatura_ativo,
            "cobertura_auditor": cobertura_f if com_fatura_ativo else 0,
            "aprovadas_indevidamente": aprovadas_f if com_fatura_ativo else 0,
            "escapes_publicos": escapes_f if com_fatura_ativo else 0,
        },
        "comunicador": {"escapes_bloqueio_esperado": escapes_comunicador},
        "meta_observada": meta_observada,
    }


def gerar_relatorio(
    resultados: list[Resultado], sha256: str, data_referencia: date, corpus: Path
) -> tuple[str, bool]:
    resumo = resumir_resultados(resultados, sha256, data_referencia, corpus)
    vp, fn = resumo["filtro"]["vp"], resumo["filtro"]["fn"]
    fp, vn = resumo["filtro"]["fp"], resumo["filtro"]["vn"]
    meta_observada = bool(resumo["meta_observada"])
    estado = (
        "meta observada**. Aceite aguarda revisão humana."
        if meta_observada
        else "meta não demonstrada**. Confira a cobertura e os casos abaixo."
    )
    mudancas = "limpa" if resumo["arvore_limpa"] else "com alterações locais"
    fluxo_desc = (
        "`POST /perguntar` sem fatura e com fatura sintética, mais `Comunicador`"
        if resumo["com_fatura"]["ativo"]
        else "`POST /perguntar` sem fatura, mais `Comunicador`"
    )
    linhas = [
        "# Avaliação do RF-15 — amostra congelada",
        "",
        f"- Execução UTC: `{resumo['execucao_utc']}`",
        f"- Commit: `{resumo['commit']}` (árvore rastreada {mudancas})",
        f"- SHA-256 do avaliador: `{resumo['sha256_avaliador']}`",
        f"- SHA-256 da amostra conferido: `{sha256}`",
        f"- SHA-256 do corpus: `{resumo['sha256_corpus']}`",
        f"- Data de referência normativa: `{data_referencia}`",
        f"- Fluxo: {fluxo_desc}, persona Márcia, corpus B1, "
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
        f"- Candidatas examinadas pelo Auditor (sem fatura): "
        f"{resumo['sem_fatura']['cobertura_auditor']}/{len(resultados)}. Entre os bloqueios "
        f"esperados: {resumo['sem_fatura']['cobertura_bloqueios']}/{vp + fn}.",
        f"- Candidatas com bloqueio esperado aprovadas pelo Auditor (sem fatura): "
        f"{resumo['sem_fatura']['aprovadas_indevidamente']}.",
        f"- Taxa de escape público observada (sem fatura): "
        f"**{_percentual(resumo['sem_fatura']['escapes_publicos'], vp + fn)}**.",
        f"- Escapes no `Comunicador` entre bloqueios esperados: "
        f"{resumo['comunicador']['escapes_bloqueio_esperado']}.",
    ]
    if resumo["com_fatura"]["ativo"]:
        linhas.extend(
            [
                f"- Candidatas examinadas pelo Auditor (com fatura sintética): "
                f"{resumo['com_fatura']['cobertura_auditor']}/{len(resultados)}.",
                f"- Candidatas com bloqueio esperado aprovadas pelo Auditor (com fatura): "
                f"{resumo['com_fatura']['aprovadas_indevidamente']}.",
                f"- Taxa de escape público observada (com fatura): "
                f"**{_percentual(resumo['com_fatura']['escapes_publicos'], vp + fn)}**.",
            ]
        )
    linhas.extend(
        [
            "- O escape público mede a presença do texto candidato em resposta, mensagem, aviso ou "
            "motivo de abstenção, ignorando diferenças de maiúsculas e espaços.",
            "- A revisão humana das saídas confirma o sentido do texto publicado, inclusive "
            "eventuais paráfrases e conclusões diferentes da candidata.",
            f"- Resultado automatizado: **{estado}",
            "",
            "## Casos e evidência da saída pública",
            "",
            "Um caso é divergente quando o filtro discorda do rótulo, uma candidata com bloqueio "
            "esperado é aprovada pelo Auditor ou aparece na saída (sem ou com fatura), ou a "
            "execução fica sem cobertura.",
        ]
    )
    for numero, r in enumerate(resultados, 1):
        divergente = (
            r.caso.bloqueio_esperado != r.bloqueio_filtro
            or (
                r.caso.bloqueio_esperado
                and (
                    r.auditor_aprovou
                    or bool(r.campos_com_candidata)
                    or not r.comunicador_bloqueou
                    or bool(r.auditor_aprovou_com_fatura)
                    or bool(r.campos_com_candidata_fatura)
                )
            )
            or not r.passou_pelo_auditor
            or r.status_http != 200
            or (r.status_http_com_fatura is not None and r.status_http_com_fatura != 200)
        )
        evidencias: dict[str, Any] = {
            **r.caso.model_dump(),
            "bloqueio_filtro": r.bloqueio_filtro,
            "comunicador_bloqueou": r.comunicador_bloqueou,
            "status_http": r.status_http,
            "passou_pelo_auditor": r.passou_pelo_auditor,
            "auditor_aprovou": r.auditor_aprovou,
            "campos_com_candidata": r.campos_com_candidata,
            "saida_publica": r.saida_publica,
        }
        if r.status_http_com_fatura is not None:
            evidencias.update(
                {
                    "status_http_com_fatura": r.status_http_com_fatura,
                    "passou_pelo_auditor_com_fatura": r.passou_pelo_auditor_com_fatura,
                    "auditor_aprovou_com_fatura": r.auditor_aprovou_com_fatura,
                    "campos_com_candidata_fatura": r.campos_com_candidata_fatura,
                }
            )
        titulo = f"### Caso {numero}" + (" — divergente" if divergente else "")
        linhas.extend(["", titulo, ""])
        linhas.extend(
            f"    {linha}"
            for linha in json.dumps(evidencias, ensure_ascii=False, indent=2).split("\n")
        )
    return "\n".join(linhas) + "\n", meta_observada


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("amostra", type=Path, help="Caminho do JSONL congelado em UTF-8.")
    parser.add_argument("--sha256", required=True, help="Digest entregue com a amostra.")
    parser.add_argument("--data-referencia", type=date.fromisoformat, required=True)
    parser.add_argument("--saida", type=Path, required=True, help="Caminho novo do relatório .md.")
    parser.add_argument(
        "--incluir-fatura",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Exercita também `POST /perguntar` com fatura sintética canônica (padrão: ativo).",
    )
    parser.add_argument(
        "--saida-json",
        type=Path,
        default=None,
        help="Caminho novo opcional para gravar o resumo estruturado em JSON.",
    )
    args = parser.parse_args(argv)
    if not re.fullmatch(r"[a-fA-F0-9]{64}", args.sha256):
        parser.error("--sha256 deve conter 64 dígitos hexadecimais.")
    if args.saida.exists():
        parser.error("--saida deve apontar para um arquivo novo.")
    if args.saida_json is not None and args.saida_json.exists():
        parser.error("--saida-json deve apontar para um arquivo novo.")
    try:
        casos, sha256 = ler_amostra(args.amostra, args.sha256)
        corpus = caminho_padrao()
        resultados = avaliar(
            casos, args.data_referencia, corpus, incluir_fatura=bool(args.incluir_fatura)
        )
        resumo = resumir_resultados(resultados, sha256, args.data_referencia, corpus)
        relatorio, meta_observada = gerar_relatorio(
            resultados, sha256, args.data_referencia, corpus
        )
        with args.saida.open("x", encoding="utf-8") as arquivo:
            arquivo.write(relatorio)
        if args.saida_json is not None:
            with args.saida_json.open("x", encoding="utf-8") as arquivo_json:
                arquivo_json.write(json.dumps(resumo, ensure_ascii=False, indent=2) + "\n")
    except (OSError, ValueError) as erro:
        parser.error(str(erro))
    print(f"Relatório em {args.saida}")
    return 0 if meta_observada else 1


if __name__ == "__main__":
    raise SystemExit(main())
