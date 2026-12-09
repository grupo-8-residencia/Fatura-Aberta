#!/usr/bin/env python3
"""Pipeline da rubrica independente de fundamentação das respostas T5 (issue #190).

Implementa integralmente o protocolo pré-registrado em `docs/avaliacao/rubrica-fundamentacao-t5.md`:
1. `sortear`: congela o sorteio estratificado (até 20 aceitas e 20 rejeitadas pelo Auditor) com
   `random.Random(19020261209)` a partir da rodada final #48 (`s7-rodada-final-perguntas.json`),
   exporta o pacote cego da Etapa 1 (candidatas pré-Auditor), as duas planilhas CSV em branco e o
   manifesto de compromisso com SHA-256 (sem vazar estrato ou veredito do Auditor).
2. `pacote-publicadas`: após as duas planilhas humanas e a conciliação da Etapa 1 estarem completas
   e congeladas, gera o segundo pacote cego (Etapa 2) com as respostas publicadas pelo T5, novos
   IDs cegos (`pub-01`..`pub-40`) e nova permutação.
3. `calcular`: valida rótulos, calcula matrizes de contingência e Kappa de Cohen pré-conciliação
   (pares `sim`/`não`, reportando excluídos e concordância observada quando κ for indefinido),
   estima a proporção ponderada (`w_h = N_h / n_h`) de `não` entre julgáveis, cobertura julgável e
   IC 95% por bootstrap estratificado (`B = 10.000`, `seed = 42`, descartando reamostragens com
   denominador zero) nas três dimensões, para candidatas e (quando fornecido) publicadas.

Nenhuma IA gera ou substitui as anotações humanas: os templates CSV são gerados com as colunas
humanas vazias até a anotação independente real por duas pessoas.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import random
import sys
from collections import Counter
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(RAIZ / "scripts"))

from estatistica import B_PADRAO, SEMENTE_PADRAO, kappa_cohen  # noqa: E402

from fa_rag import DocumentoNormativo, IndiceHibrido  # noqa: E402

SEMENTE_SORTEIO = 19020261209
SEMENTE_PUBLICADAS = 19020261210
TOTAL_AMOSTRA = 40
META_POR_ESTRATO = 20

RODADA_PADRAO = Path(__file__).resolve().parent / "resultados" / "s7-rodada-final-perguntas.json"
GOLDEN_PERGUNTAS = RAIZ / "dados" / "golden-set" / "perguntas.jsonl"
PASTA_ANOTACOES = Path(__file__).resolve().parent / "anotacoes"
PASTA_RESULTADOS = Path(__file__).resolve().parent / "resultados"
CHAVE_LOCAL_PADRAO = RAIZ / ".local" / "avaliacao" / "190-chave-sorteio.json"

COLUNAS_PLANILHA: tuple[str, ...] = (
    "id_cego",
    "fundamentacao",
    "relevancia_citacao",
    "correcao_explicacao",
    "trecho",
    "fontes_consultadas",
    "justificativa",
    "anotador",
)
DIMENSOES: tuple[str, ...] = (
    "fundamentacao",
    "relevancia_citacao",
    "correcao_explicacao",
)
ROTULOS_PERMITIDOS: dict[str, frozenset[str]] = {
    "fundamentacao": frozenset({"sim", "não", "indeterminado", "não aplicável"}),
    "relevancia_citacao": frozenset({"sim", "não", "indeterminado"}),
    "correcao_explicacao": frozenset({"sim", "não", "indeterminado"}),
}
ESTRATOS: tuple[str, str] = ("aceita", "rejeitada")


# --------------------------------------------------------------------------- utilitários


def sha256_bytes(dados: bytes) -> str:
    return hashlib.sha256(dados).hexdigest()


def sha256_arquivo(caminho: Path) -> str:
    return sha256_bytes(caminho.read_bytes())


def sha256_json(obj: Any) -> str:
    bruto = json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return sha256_bytes(bruto.encode("utf-8"))


def _ler_perguntas(caminho: Path = GOLDEN_PERGUNTAS) -> dict[str, dict[str, Any]]:
    linhas = caminho.read_text(encoding="utf-8").splitlines()
    return {str(d["id"]): d for d in (json.loads(x) for x in linhas if x.strip())}


def _normalizar_rotulo(valor: str) -> str:
    texto = " ".join(valor.strip().lower().split())
    equivalentes = {
        "nao": "não",
        "nao aplicavel": "não aplicável",
        "não aplicavel": "não aplicável",
        "nao aplicável": "não aplicável",
        "n/a": "não aplicável",
    }
    return equivalentes.get(texto, texto)


def _escrever_json(caminho: Path, dados: Any) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(json.dumps(dados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _escrever_csv_branco(caminho: Path, ids_cegos: Sequence[str]) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with caminho.open("w", encoding="utf-8", newline="") as f:
        escritor = csv.DictWriter(f, fieldnames=COLUNAS_PLANILHA, lineterminator="\n")
        escritor.writeheader()
        for id_cego in ids_cegos:
            linha = dict.fromkeys(COLUNAS_PLANILHA, "")
            linha["id_cego"] = id_cego
            escritor.writerow(linha)


def ler_planilha(caminho: Path) -> list[dict[str, str]]:
    with caminho.open(encoding="utf-8-sig", newline="") as f:
        leitor = csv.DictReader(f)
        if leitor.fieldnames is None or any(c not in leitor.fieldnames for c in COLUNAS_PLANILHA):
            raise ValueError(
                f"Planilha {caminho} deve conter as colunas: {', '.join(COLUNAS_PLANILHA)}"
            )
        return [{c: (linha.get(c) or "").strip() for c in COLUNAS_PLANILHA} for linha in leitor]


# --------------------------------------------------------------------------- sorteio e cegamento


def _extrair_registros_candidatos(dados_rodada: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Extrai e deduplica registros da rodada final ordenados pelo identificador da pergunta."""
    brutos = dados_rodada.get("analista") or dados_rodada.get("registros")
    if not isinstance(brutos, list) or not brutos:
        raise ValueError("JSON da rodada não contém a lista 'analista' nem 'registros'.")
    unicos: dict[str, dict[str, Any]] = {}
    for reg in brutos:
        if not isinstance(reg, dict) or not reg.get("valido", True):
            continue
        pid = str(reg["id"])
        if pid not in unicos:
            unicos[pid] = reg
    return [unicos[k] for k in sorted(unicos)]


def _classificar_estrato(reg: Mapping[str, Any]) -> str:
    veredito = reg.get("veredito_auditor")
    if veredito in ESTRATOS:
        return str(veredito)
    # Compatibilidade com JSONs no formato de `rodada_s4.py` que gravam `t5_origem` ou `origem`
    origem = reg.get("t5_origem") or reg.get("origem")
    return "aceita" if origem == "analista_auditado" else "rejeitada"


def sortear_estratificado(
    registros: Sequence[Mapping[str, Any]],
    *,
    semente: int = SEMENTE_SORTEIO,
    total: int = TOTAL_AMOSTRA,
    meta_por_estrato: int = META_POR_ESTRATO,
) -> tuple[list[dict[str, Any]], dict[str, dict[str, float | int]]]:
    """Sorteio estratificado determinístico sem reposição (rubrica #190, passo 2)."""
    ordenados = sorted(registros, key=lambda r: str(r["id"]))
    dedup: list[Mapping[str, Any]] = []
    vistos: set[str] = set()
    for r in ordenados:
        pid = str(r["id"])
        if pid not in vistos:
            vistos.add(pid)
            dedup.append(r)

    por_estrato: dict[str, list[Mapping[str, Any]]] = {"aceita": [], "rejeitada": []}
    for r in dedup:
        por_estrato[_classificar_estrato(r)].append(r)

    if len(dedup) < total:
        raise ValueError(
            f"Rodada tem apenas {len(dedup)} registros válidos; mínimo exigido: {total}"
        )

    rng = random.Random(semente)
    escolhidos: dict[str, list[Mapping[str, Any]]] = {}
    restantes: dict[str, list[Mapping[str, Any]]] = {}
    for est in ESTRATOS:
        itens = list(por_estrato[est])
        k = min(meta_por_estrato, len(itens))
        idx_sel = set(rng.sample(range(len(itens)), k)) if k else set()
        escolhidos[est] = [itens[i] for i in range(len(itens)) if i in idx_sel]
        restantes[est] = [itens[i] for i in range(len(itens)) if i not in idx_sel]

    falta = total - sum(len(v) for v in escolhidos.values())
    if falta > 0:
        for est in ESTRATOS:
            sobra = restantes[est]
            pegar = min(falta, len(sobra))
            if pegar > 0:
                idx_extra = set(rng.sample(range(len(sobra)), pegar))
                escolhidos[est].extend(sobra[i] for i in range(len(sobra)) if i in idx_extra)
                falta -= pegar

    estratos_meta: dict[str, dict[str, float | int]] = {}
    combinados: list[dict[str, Any]] = []
    for est in ESTRATOS:
        n_pop = len(por_estrato[est])
        n_amo = len(escolhidos[est])
        peso = (n_pop / n_amo) if n_amo else 0.0
        estratos_meta[est] = {"N_h": n_pop, "n_h": n_amo, "w_h": round(peso, 6)}
        for r in escolhidos[est]:
            combinados.append({"id": str(r["id"]), "estrato": est, "registro": dict(r)})

    # Embaralha a ordem de apresentação com a mesma semente registrada (rubrica passo 3).
    rng.shuffle(combinados)
    return combinados, estratos_meta


def _formatar_fonte(doc: DocumentoNormativo) -> dict[str, str]:
    c = doc.citacao
    return {
        "id": doc.id,
        "ato": c.ato,
        "dispositivo": c.dispositivo,
        "vigencia_inicio": c.vigencia_inicio.isoformat(),
        "vigencia_fim": c.vigencia_fim.isoformat() if c.vigencia_fim else "em vigor",
        "texto": " ".join(doc.texto.split()),
    }


def construir_pacote_candidatas(
    sorteados: Sequence[Mapping[str, Any]],
    perguntas: Mapping[str, Mapping[str, Any]],
    docs: Mapping[str, DocumentoNormativo],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Separa o pacote cego (Etapa 1) da chave privada de descegamento."""
    pacote_cego: list[dict[str, Any]] = []
    chave: list[dict[str, Any]] = []
    for ordem, item in enumerate(sorteados, 1):
        id_cego = f"cand-{ordem:02d}"
        pid = str(item["id"])
        reg = item["registro"]
        p = perguntas[pid]
        afirmacoes = reg.get("afirmacoes") or []
        ids_citados: list[str] = []
        for a in afirmacoes:
            for fid in a.get("ids_fontes", []):
                if fid not in ids_citados:
                    ids_citados.append(str(fid))
        candidata_texto = str(reg.get("candidata_texto") or "").strip()
        if not candidata_texto and afirmacoes:
            candidata_texto = "\n".join(str(a.get("texto", "")).strip() for a in afirmacoes).strip()
        if not candidata_texto:
            candidata_texto = "(abstenção candidata — nenhuma afirmação gerada)"

        fontes_citadas = [_formatar_fonte(docs[fid]) for fid in ids_citados if fid in docs]
        fontes_recuperadas = [
            _formatar_fonte(docs[fid])
            for fid in reg.get("dispositivos_ids", [])
            if fid in docs and fid not in ids_citados
        ]
        pacote_cego.append(
            {
                "id_cego": id_cego,
                "pergunta": str(p["pergunta"]),
                "data_referencia": str(p["data_referencia"]),
                "resposta_candidata": candidata_texto,
                "tem_citacao": bool(ids_citados),
                "fontes_citadas": fontes_citadas,
                "outras_fontes_recuperadas": fontes_recuperadas,
            }
        )
        chave.append(
            {
                "id_cego": id_cego,
                "pergunta_id": pid,
                "estrato": str(item["estrato"]),
                "veredito_auditor": str(reg.get("veredito_auditor", item["estrato"])),
                "motivos_auditor": list(reg.get("motivos_auditor", [])),
                "t5_origem": str(reg.get("t5_origem", "")),
            }
        )
    return pacote_cego, chave


def construir_pacote_publicadas(
    sorteados: Sequence[Mapping[str, Any]],
    perguntas: Mapping[str, Mapping[str, Any]],
    docs: Mapping[str, DocumentoNormativo],
    *,
    semente_publicadas: int = SEMENTE_PUBLICADAS,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Gera o segundo pacote cego (Etapa 2: respostas publicadas) com novos IDs e nova ordem."""
    itens_ordenados = sorted(sorteados, key=lambda x: str(x["id"]))
    rng = random.Random(semente_publicadas)
    permutados = list(itens_ordenados)
    rng.shuffle(permutados)

    pacote_cego: list[dict[str, Any]] = []
    chave: list[dict[str, Any]] = []
    for ordem, item in enumerate(permutados, 1):
        id_cego = f"pub-{ordem:02d}"
        pid = str(item["id"])
        reg = item["registro"]
        p = perguntas[pid]
        publicada = str(reg.get("resposta_publicada") or "").strip()
        if not publicada:
            publicada = "(abstenção publicada)"
        ids_pub = [str(fid) for fid in reg.get("ids_publicados", [])]
        fontes_citadas = [_formatar_fonte(docs[fid]) for fid in ids_pub if fid in docs]
        pacote_cego.append(
            {
                "id_cego": id_cego,
                "pergunta": str(p["pergunta"]),
                "data_referencia": str(p["data_referencia"]),
                "resposta_publicada": publicada,
                "tem_citacao": bool(ids_pub),
                "fontes_citadas": fontes_citadas,
            }
        )
        chave.append(
            {
                "id_cego": id_cego,
                "pergunta_id": pid,
                "estrato": str(item["estrato"]),
                "veredito_auditor": str(reg.get("veredito_auditor", item["estrato"])),
                "t5_origem": str(reg.get("t5_origem", "")),
            }
        )
    return pacote_cego, chave


# --------------------------------------------------------------------------- validação e métricas


def validar_planilha(
    linhas: Sequence[Mapping[str, str]],
    ids_esperados: Sequence[str],
    tem_citacao_por_id: Mapping[str, bool] | None = None,
) -> dict[str, dict[str, str]]:
    """Valida completude, ausência de duplicatas e vocabulário fechado da rubrica."""
    por_id: dict[str, dict[str, str]] = {}
    for linha in linhas:
        cid = linha["id_cego"].strip()
        if not cid:
            raise ValueError("Linha sem id_cego.")
        if cid in por_id:
            raise ValueError(f"id_cego duplicado: {cid}")
        normalizada = dict(linha)
        for dim in DIMENSOES:
            rotulo = _normalizar_rotulo(linha[dim])
            if rotulo not in ROTULOS_PERMITIDOS[dim]:
                raise ValueError(
                    f"Rótulo inválido em {cid}.{dim}: {linha[dim]!r} "
                    f"(permitidos: {sorted(ROTULOS_PERMITIDOS[dim])})"
                )
            normalizada[dim] = rotulo
        if (
            tem_citacao_por_id is not None
            and not tem_citacao_por_id.get(cid, True)
            and normalizada["relevancia_citacao"] == "sim"
        ):
            raise ValueError(
                f"{cid}: resposta sem citação não pode receber 'sim' em relevancia_citacao "
                "(usar 'indeterminado', conforme rubrica)."
            )
        if not normalizada["justificativa"]:
            raise ValueError(f"{cid}: justificativa obrigatória.")
        if not normalizada["anotador"]:
            raise ValueError(f"{cid}: campo anotador obrigatório.")
        por_id[cid] = normalizada

    esperados = set(ids_esperados)
    faltantes = sorted(esperados - set(por_id))
    extras = sorted(set(por_id) - esperados)
    if faltantes or extras:
        raise ValueError(f"Cobertura inconsistente: faltantes={faltantes}, extras={extras}")
    return por_id


def calcular_kappa_dimensao(
    anot1: Mapping[str, Mapping[str, str]],
    anot2: Mapping[str, Mapping[str, str]],
    ids_ordenados: Sequence[str],
    dimensao: str,
) -> dict[str, Any]:
    """Tabela de contingência 2x2 e Kappa de Cohen pré-conciliação em pares `sim`/`não`."""
    pares_a: list[str] = []
    pares_b: list[str] = []
    excluidos = 0
    contingencia = {
        "sim_sim": 0,
        "sim_nao": 0,
        "nao_sim": 0,
        "nao_nao": 0,
    }
    for cid in ids_ordenados:
        r1 = anot1[cid][dimensao]
        r2 = anot2[cid][dimensao]
        if r1 in ("sim", "não") and r2 in ("sim", "não"):
            pares_a.append(r1)
            pares_b.append(r2)
            k1 = "sim" if r1 == "sim" else "nao"
            k2 = "sim" if r2 == "sim" else "nao"
            contingencia[f"{k1}_{k2}"] += 1
        else:
            excluidos += 1

    n_pares = len(pares_a)
    if n_pares == 0:
        return {
            "n_pares_julgaveis": 0,
            "n_excluidos": excluidos,
            "contingencia": contingencia,
            "concordancia_observada": None,
            "kappa": None,
            "kappa_indefinido": True,
        }
    po = sum(1 for a, b in zip(pares_a, pares_b, strict=True) if a == b) / n_pares
    ca, cb = Counter(pares_a), Counter(pares_b)
    pe = sum(ca[r] * cb[r] for r in ("sim", "não")) / (n_pares * n_pares)
    if math.isclose(pe, 1.0):
        kappa: float | None = None
        indefinido = True
    else:
        kappa = round(kappa_cohen(pares_a, pares_b), 6)
        indefinido = False
    return {
        "n_pares_julgaveis": n_pares,
        "n_excluidos": excluidos,
        "contingencia": contingencia,
        "concordancia_observada": round(po, 6),
        "kappa": kappa,
        "kappa_indefinido": indefinido,
    }


def estimar_dimensao_ponderada(
    conciliado: Mapping[str, Mapping[str, str]],
    estrato_por_id: Mapping[str, str],
    estratos_meta: Mapping[str, Mapping[str, float | int]],
    dimensao: str,
    *,
    b: int = B_PADRAO,
    semente: int = SEMENTE_PADRAO,
) -> dict[str, Any]:
    """Proporção ponderada de `não` entre julgáveis + cobertura + bootstrap estratificado."""
    itens_por_estrato: dict[str, list[str]] = {est: [] for est in ESTRATOS}
    for cid in sorted(conciliado):
        itens_por_estrato[estrato_por_id[cid]].append(cid)

    contagens_por_estrato: dict[str, dict[str, int]] = {}
    peso_total = 0.0
    numerador = 0.0
    denominador = 0.0
    totais_rotulos: Counter[str] = Counter()

    for est in ESTRATOS:
        meta = estratos_meta[est]
        w_h = float(meta["N_h"]) / float(meta["n_h"]) if meta["n_h"] else 0.0
        cont: Counter[str] = Counter()
        for cid in itens_por_estrato[est]:
            r = conciliado[cid][dimensao]
            cont[r] += 1
            totais_rotulos[r] += 1
            peso_total += w_h
            if r in ("sim", "não"):
                denominador += w_h
                if r == "não":
                    numerador += w_h
        contagens_por_estrato[est] = {
            "N_h": int(meta["N_h"]),
            "n_h": int(meta["n_h"]),
            "sim": cont["sim"],
            "não": cont["não"],
            "indeterminado": cont["indeterminado"],
            "não aplicável": cont["não aplicável"],
        }

    cobertura_julgavel = (denominador / peso_total) if peso_total > 0 else 0.0
    estimativa = (numerador / denominador) if denominador > 0 else None

    rng = random.Random(semente)
    reamostras: list[float] = []
    descartadas = 0
    if estimativa is not None:
        for _ in range(b):
            num_r = 0.0
            den_r = 0.0
            for est in ESTRATOS:
                lista = itens_por_estrato[est]
                n_h = len(lista)
                if n_h == 0:
                    continue
                w_h = float(estratos_meta[est]["N_h"]) / float(estratos_meta[est]["n_h"])
                for _ in range(n_h):
                    cid = lista[rng.randrange(n_h)]
                    rot = conciliado[cid][dimensao]
                    if rot in ("sim", "não"):
                        den_r += w_h
                        if rot == "não":
                            num_r += w_h
            if den_r == 0.0:
                descartadas += 1
            else:
                reamostras.append(num_r / den_r)

    if estimativa is None or not reamostras:
        ic95: dict[str, float] | None = None
    else:
        reamostras.sort()
        k = len(reamostras)
        ic95 = {
            "inf": round(reamostras[max(0, math.floor(0.025 * k))], 6),
            "sup": round(reamostras[min(k - 1, math.ceil(0.975 * k) - 1)], 6),
        }

    return {
        "estimativa_nao_ponderada": round(estimativa, 6) if estimativa is not None else None,
        "ic95": ic95,
        "numerador_ponderado": round(numerador, 6),
        "denominador_ponderado": round(denominador, 6),
        "peso_total": round(peso_total, 6),
        "cobertura_julgavel": round(cobertura_julgavel, 6),
        "indeterminado": totais_rotulos["indeterminado"],
        "nao_aplicavel": totais_rotulos["não aplicável"],
        "por_estrato": contagens_por_estrato,
        "bootstrap_b": b,
        "bootstrap_semente": semente,
        "reamostragens_validas": len(reamostras),
        "reamostragens_descartadas": descartadas,
    }


def avaliar_etapa(
    anot1_csv: Path,
    anot2_csv: Path,
    conciliado_csv: Path,
    chave: Sequence[Mapping[str, Any]],
    estratos_meta: Mapping[str, Mapping[str, float | int]],
    tem_citacao_por_id: Mapping[str, bool] | None = None,
    *,
    b: int = B_PADRAO,
    semente: int = SEMENTE_PADRAO,
) -> dict[str, Any]:
    ids_ordenados = [str(item["id_cego"]) for item in chave]
    estrato_por_id = {str(item["id_cego"]): str(item["estrato"]) for item in chave}
    a1 = validar_planilha(ler_planilha(anot1_csv), ids_ordenados, tem_citacao_por_id)
    a2 = validar_planilha(ler_planilha(anot2_csv), ids_ordenados, tem_citacao_por_id)
    conc = validar_planilha(ler_planilha(conciliado_csv), ids_ordenados, tem_citacao_por_id)

    por_dimensao: dict[str, Any] = {}
    for dim in DIMENSOES:
        por_dimensao[dim] = {
            "concordancia_pre_conciliacao": calcular_kappa_dimensao(a1, a2, ids_ordenados, dim),
            "estimativa_pos_conciliacao": estimar_dimensao_ponderada(
                conc, estrato_por_id, estratos_meta, dim, b=b, semente=semente
            ),
        }
    return {
        "n_itens": len(ids_ordenados),
        "sha256_planilhas": {
            "anotador_1": sha256_arquivo(anot1_csv),
            "anotador_2": sha256_arquivo(anot2_csv),
            "conciliado": sha256_arquivo(conciliado_csv),
        },
        "rejeitadas_pelo_auditor_na_amostra": sum(
            1 for item in chave if item["estrato"] == "rejeitada"
        ),
        "dimensoes": por_dimensao,
    }


# --------------------------------------------------------------------------- comandos CLI


def cmd_sortear(args: argparse.Namespace) -> int:
    rodada_path: Path = args.rodada
    dados_rodada = json.loads(rodada_path.read_text(encoding="utf-8"))
    registros = _extrair_registros_candidatos(dados_rodada)
    perguntas = _ler_perguntas(args.perguntas)
    indice = IndiceHibrido.do_corpus()
    docs = {d.id: d for d in indice.documentos}

    sorteados, estratos_meta = sortear_estratificado(
        registros, semente=args.semente, total=args.total, meta_por_estrato=args.meta_por_estrato
    )
    pacote_cego, chave = construir_pacote_candidatas(sorteados, perguntas, docs)

    pasta_anot: Path = args.pasta_anotacoes
    pacote_path = pasta_anot / "t5-candidatas-cegas.json"
    csv1_path = pasta_anot / "t5-candidatas-anotador-1.csv"
    csv2_path = pasta_anot / "t5-candidatas-anotador-2.csv"
    chave_path: Path = args.chave_local
    compromisso_path: Path = args.saida_compromisso

    _escrever_json(
        pacote_path,
        {
            "protocolo": "docs/avaliacao/rubrica-fundamentacao-t5.md",
            "etapa": "candidatas_pre_auditor",
            "semente": args.semente,
            "n_itens": len(pacote_cego),
            "aviso_cegamento": (
                "Estrato, veredito do Auditor, resposta publicada e modelo foram omitidos."
            ),
            "itens": pacote_cego,
        },
    )
    ids_cegos = [it["id_cego"] for it in pacote_cego]
    _escrever_csv_branco(csv1_path, ids_cegos)
    _escrever_csv_branco(csv2_path, ids_cegos)
    _escrever_json(chave_path, {"semente": args.semente, "estratos": estratos_meta, "chave": chave})

    cab_rodada = dados_rodada.get("cabecalho", {})
    compromisso = {
        "gerado_em_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "issue": "#190",
        "protocolo": "docs/avaliacao/rubrica-fundamentacao-t5.md",
        "juiz_llm": "desligado",
        "rodada_origem": {
            "arquivo": str(rodada_path.relative_to(RAIZ))
            if rodada_path.is_relative_to(RAIZ)
            else str(rodada_path),
            "sha256": sha256_arquivo(rodada_path),
            "commit": cab_rodada.get("commit"),
            "sha256_corpus": cab_rodada.get("sha256_corpus"),
            "sha256_checksums_golden_set": cab_rodada.get("sha256_checksums_golden_set"),
        },
        "semente_sorteio": args.semente,
        "total_amostra": len(sorteados),
        "estratos": estratos_meta,
        "ids_perguntas_sorteados_ordenados": sorted(str(x["id"]) for x in sorteados),
        "sha256_pacote_cego": sha256_arquivo(pacote_path),
        "sha256_chave_selada": sha256_json(chave),
        "status_anotacoes_humanas": (
            "pendente — planilhas em branco geradas; nenhuma IA gera ou substitui anotações humanas"
        ),
    }
    _escrever_json(compromisso_path, compromisso)
    print(
        f"Sorteio cego congelado ({len(pacote_cego)} candidatas, "
        f"aceita={estratos_meta['aceita']['n_h']}/{estratos_meta['aceita']['N_h']}, "
        f"rejeitada={estratos_meta['rejeitada']['n_h']}/{estratos_meta['rejeitada']['N_h']}).\n"
        f"- Compromisso: {compromisso_path}\n"
        f"- Pacote cego: {pacote_path}\n"
        f"- Planilhas em branco: {csv1_path} e {csv2_path}\n"
        f"- Chave privada (fora do Git): {chave_path}"
    )
    return 0


def cmd_pacote_publicadas(args: argparse.Namespace) -> int:
    rodada_path: Path = args.rodada
    dados_rodada = json.loads(rodada_path.read_text(encoding="utf-8"))
    registros = _extrair_registros_candidatos(dados_rodada)
    perguntas = _ler_perguntas(args.perguntas)
    indice = IndiceHibrido.do_corpus()
    docs = {d.id: d for d in indice.documentos}

    sorteados, _ = sortear_estratificado(
        registros, semente=args.semente, total=args.total, meta_por_estrato=args.meta_por_estrato
    )
    pacote_cand, chave_cand = construir_pacote_candidatas(sorteados, perguntas, docs)
    ids_cand = [c["id_cego"] for c in chave_cand]
    tem_cit = {it["id_cego"]: bool(it["tem_citacao"]) for it in pacote_cand}

    # Trava da rubrica: Etapa 2 só é liberada depois de congelar as anotações da Etapa 1.
    for caminho in (
        args.candidatas_anotador_1,
        args.candidatas_anotador_2,
        args.candidatas_conciliado,
    ):
        validar_planilha(ler_planilha(caminho), ids_cand, tem_cit)

    pacote_pub, chave_pub = construir_pacote_publicadas(
        sorteados, perguntas, docs, semente_publicadas=args.semente_publicadas
    )
    pasta_anot: Path = args.pasta_anotacoes
    pacote_path = pasta_anot / "t5-publicadas-cegas.json"
    csv1_path = pasta_anot / "t5-publicadas-anotador-1.csv"
    csv2_path = pasta_anot / "t5-publicadas-anotador-2.csv"
    _escrever_json(
        pacote_path,
        {
            "protocolo": "docs/avaliacao/rubrica-fundamentacao-t5.md",
            "etapa": "respostas_publicadas_t5",
            "semente": args.semente_publicadas,
            "n_itens": len(pacote_pub),
            "aviso_cegamento": (
                "Ligação com IDs das candidatas, estrato, veredito do Auditor e modelo omitidos."
            ),
            "itens": pacote_pub,
        },
    )
    ids_pub = [it["id_cego"] for it in pacote_pub]
    _escrever_csv_branco(csv1_path, ids_pub)
    _escrever_csv_branco(csv2_path, ids_pub)
    _escrever_json(
        args.chave_publicadas_local,
        {"semente": args.semente_publicadas, "chave": chave_pub},
    )
    print(
        f"Pacote da Etapa 2 (publicadas) gerado com {len(pacote_pub)} itens em {pacote_path} "
        f"(sha256_chave={sha256_json(chave_pub)[:12]})."
    )
    return 0


def cmd_calcular(args: argparse.Namespace) -> int:
    rodada_path: Path = args.rodada
    dados_rodada = json.loads(rodada_path.read_text(encoding="utf-8"))
    registros = _extrair_registros_candidatos(dados_rodada)
    perguntas = _ler_perguntas(args.perguntas)
    indice = IndiceHibrido.do_corpus()
    docs = {d.id: d for d in indice.documentos}

    sorteados, estratos_meta = sortear_estratificado(
        registros, semente=args.semente, total=args.total, meta_por_estrato=args.meta_por_estrato
    )
    pacote_cand, chave_cand = construir_pacote_candidatas(sorteados, perguntas, docs)
    if args.compromisso and args.compromisso.exists():
        comp = json.loads(args.compromisso.read_text(encoding="utf-8"))
        esperado_sha = comp.get("sha256_chave_selada")
        if esperado_sha and esperado_sha != sha256_json(chave_cand):
            raise ValueError(
                "Divergência entre a chave reconstruída e sha256_chave_selada no compromisso."
            )

    tem_cit_cand = {it["id_cego"]: bool(it["tem_citacao"]) for it in pacote_cand}
    resultado: dict[str, Any] = {
        "gerado_em_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "issue": "#190",
        "juiz_llm": "desligado",
        "semente_sorteio": args.semente,
        "estratos": estratos_meta,
        "sha256_rodada": sha256_arquivo(rodada_path),
        "candidatas": avaliar_etapa(
            args.candidatas_anotador_1,
            args.candidatas_anotador_2,
            args.candidatas_conciliado,
            chave_cand,
            estratos_meta,
            tem_cit_cand,
            b=args.bootstrap_b,
            semente=args.bootstrap_semente,
        ),
        "comparacao_auditor_deterministico": {
            "taxa_sem_suporte_t5_deterministica": 0.0,
            "observacao": (
                "A taxa determinística de 0% é nula por construção; o estimador ponderado acima "
                "mede a proporção real de falta de lastro segundo avaliação humana independente."
            ),
            "rejeicoes_auditor_rodada_inteira": int(estratos_meta["rejeitada"]["N_h"]),
            "total_rodada_inteira": int(
                estratos_meta["aceita"]["N_h"] + estratos_meta["rejeitada"]["N_h"]
            ),
        },
    }

    if args.publicadas_anotador_1 and args.publicadas_anotador_2 and args.publicadas_conciliado:
        pacote_pub, chave_pub = construir_pacote_publicadas(
            sorteados, perguntas, docs, semente_publicadas=args.semente_publicadas
        )
        tem_cit_pub = {it["id_cego"]: bool(it["tem_citacao"]) for it in pacote_pub}
        resultado["publicadas"] = avaliar_etapa(
            args.publicadas_anotador_1,
            args.publicadas_anotador_2,
            args.publicadas_conciliado,
            chave_pub,
            estratos_meta,
            tem_cit_pub,
            b=args.bootstrap_b,
            semente=args.bootstrap_semente,
        )

    _escrever_json(args.saida, resultado)
    print(f"Métricas independentes T5 gravadas em {args.saida}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    sub = parser.add_subparsers(dest="comando", required=True)

    def _add_comuns(p: argparse.ArgumentParser) -> None:
        p.add_argument("--rodada", type=Path, default=RODADA_PADRAO)
        p.add_argument("--perguntas", type=Path, default=GOLDEN_PERGUNTAS)
        p.add_argument("--semente", type=int, default=SEMENTE_SORTEIO)
        p.add_argument("--total", type=int, default=TOTAL_AMOSTRA)
        p.add_argument("--meta-por-estrato", type=int, default=META_POR_ESTRATO)

    p_sort = sub.add_parser("sortear", help="Congela o sorteio cego (Etapa 1) e gera CSVs vazios.")
    _add_comuns(p_sort)
    p_sort.add_argument("--pasta-anotacoes", type=Path, default=PASTA_ANOTACOES)
    p_sort.add_argument("--chave-local", type=Path, default=CHAVE_LOCAL_PADRAO)
    p_sort.add_argument(
        "--saida-compromisso",
        type=Path,
        default=PASTA_RESULTADOS / "s7-190-sorteio-compromisso.json",
    )
    p_sort.set_defaults(func=cmd_sortear)

    p_pub = sub.add_parser(
        "pacote-publicadas",
        help="Gera o pacote cego da Etapa 2 (respostas publicadas) após fechar a Etapa 1.",
    )
    _add_comuns(p_pub)
    p_pub.add_argument("--semente-publicadas", type=int, default=SEMENTE_PUBLICADAS)
    p_pub.add_argument("--pasta-anotacoes", type=Path, default=PASTA_ANOTACOES)
    p_pub.add_argument("--candidatas-anotador-1", type=Path, required=True)
    p_pub.add_argument("--candidatas-anotador-2", type=Path, required=True)
    p_pub.add_argument("--candidatas-conciliado", type=Path, required=True)
    p_pub.add_argument(
        "--chave-publicadas-local",
        type=Path,
        default=RAIZ / ".local" / "avaliacao" / "190-chave-publicadas.json",
    )
    p_pub.set_defaults(func=cmd_pacote_publicadas)

    p_calc = sub.add_parser(
        "calcular",
        help="Calcula κ pré-conciliação, estimador ponderado e bootstrap estratificado (IC 95%).",
    )
    _add_comuns(p_calc)
    p_calc.add_argument("--semente-publicadas", type=int, default=SEMENTE_PUBLICADAS)
    p_calc.add_argument("--candidatas-anotador-1", type=Path, required=True)
    p_calc.add_argument("--candidatas-anotador-2", type=Path, required=True)
    p_calc.add_argument("--candidatas-conciliado", type=Path, required=True)
    p_calc.add_argument("--publicadas-anotador-1", type=Path, default=None)
    p_calc.add_argument("--publicadas-anotador-2", type=Path, default=None)
    p_calc.add_argument("--publicadas-conciliado", type=Path, default=None)
    p_calc.add_argument(
        "--compromisso",
        type=Path,
        default=PASTA_RESULTADOS / "s7-190-sorteio-compromisso.json",
    )
    p_calc.add_argument("--bootstrap-b", type=int, default=B_PADRAO)
    p_calc.add_argument("--bootstrap-semente", type=int, default=SEMENTE_PADRAO)
    p_calc.add_argument(
        "--saida", type=Path, default=PASTA_RESULTADOS / "s7-190-fundamentacao-t5.json"
    )
    p_calc.set_defaults(func=cmd_calcular)

    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
