#!/usr/bin/env python3
"""Rodada final unificada da S7 (issue #48): B1–B5, T2 e T5 sobre o golden set congelado.

Executa ou recalcula, a partir de um comando único, todos os baselines do protocolo
(`docs/avaliacao/index.md`) sobre o mesmo corpus normativo congelado (39 dispositivos) e o
mesmo golden set congelado (120 perguntas regulatórias e 200 faturas sintéticas):

- B1: motor determinístico puro (`fa_motor`) nas 200 faturas (N/A em perguntas regulatórias).
- B2: LLM + RAG sem filtro de vigência (120 perguntas e 200 faturas).
- B3: LLM + RAG com filtro de vigência (e saídas do motor B1 nas 200 faturas).
- B4: agente único Analista Normativo sem Auditor (120 perguntas).
- B5: multiagente Analista + Auditor determinístico estrito com abstenção forçada (120 perguntas).
- T2: RAG extrativo sem LLM (Pesquisador; 120 perguntas).
- T5: política do produto (Analista + Auditor com reserva extrativa; 120 perguntas e 200 faturas).

O juiz LLM permanece desligado (reprovado na calibração da S3, kappa <= 0,164). A taxa de
afirmações sem suporte usa as verificações determinísticas do Auditor em todos os braços de
perguntas, e as respostas candidatas pré-Auditor + publicadas do T5 ficam registradas em
`s7-rodada-final-perguntas.json` para a avaliação humana independente (#190).

Uso:
    # Comando único completo (Ollama local, ADR-002; retomável por item):
    FA_LLM_PROVEDOR=ollama uv run --locked python avaliacao/rodada_s7_final.py --etapa completa

    # Núcleo rápido (B1 nas 200 faturas + B2–B5, T2 e T5 nas 120 perguntas):
    FA_LLM_PROVEDOR=ollama uv run --locked python avaliacao/rodada_s7_final.py --etapa nucleo

    # Recálculo determinístico offline das métricas e ICs a partir dos JSONs versionados:
    uv run --locked python avaliacao/rodada_s7_final.py --etapa metricas
"""

from __future__ import annotations

import argparse
import hashlib
import math
import os
import platform
import subprocess
import sys
import time
from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from datetime import date
from pathlib import Path
from typing import Any

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import cabecalho_reprodutivel as cr  # noqa: E402
import gerar_golden_set as gs  # noqa: E402
import rodada_s3 as rs  # noqa: E402
import rodada_s4 as r4  # noqa: E402
import rodada_s4_faturas as r4f  # noqa: E402
from auditar_cobertura import ids_esperados  # noqa: E402
from estatistica import (  # noqa: E402
    B_PADRAO,
    SEMENTE_PADRAO,
    bootstrap_ic,
    bootstrap_ic_diferenca,
    mcnemar,
)

from fa_agentes import (  # noqa: E402
    Afirmacao,
    AnalistaNormativo,
    Auditor,
    ClienteLLM,
    NivelRF15,
    Orquestrador,
    Pesquisador,
    RelatorioAnalise,
    classificar_linguagem,
    criar_cliente,
    metadados_rodada,
    verificar_linguagem,
)
from fa_agentes.analista import SISTEMA_ANALISTA  # noqa: E402
from fa_agentes.auditor import COBERTURA_MINIMA  # noqa: E402
from fa_motor import analisar_nivel_a  # noqa: E402
from fa_rag import DocumentoNormativo, IndiceHibrido  # noqa: E402
from fa_rag.sintese import LIMIAR_PADRAO, TEXTO_ABSTENCAO, _trecho  # noqa: E402

RESULTADOS = Path(__file__).resolve().parent / "resultados"
SAIDA_PERGUNTAS = RESULTADOS / "s7-rodada-final-perguntas.json"
SAIDA_FATURAS = RESULTADOS / "s7-rodada-final-faturas.json"
SAIDA_COMPARACAO = RESULTADOS / "s7-comparacao-final.json"
GOLDEN = rs.GOLDEN
CACHE = rs.CACHE

BRACOS_PERGUNTAS = ("B2", "B3", "B4", "B5", "B5_estrutural", "T2", "T5")
BRACOS_FATURAS = ("B1", "B2", "B3", "T5")


# --------------------------------------------------------------------------- utilitários


def _comando_curto(*args: str) -> str:
    try:
        return subprocess.check_output(
            args, cwd=RAIZ, text=True, stderr=subprocess.DEVNULL, timeout=5
        ).strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def info_maquina() -> dict[str, Any]:
    sistema = platform.system()
    cpu = platform.processor() or platform.machine()
    ram_gb: float | None = None
    if sistema == "Darwin":
        cpu = _comando_curto("sysctl", "-n", "machdep.cpu.brand_string") or cpu
        mem = _comando_curto("sysctl", "-n", "hw.memsize")
        if mem.isdigit():
            ram_gb = round(int(mem) / (1024**3), 1)
    elif sys.platform == "linux":
        try:
            ram_gb = round(
                (os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE")) / (1024**3), 1
            )
        except (OSError, ValueError):
            ram_gb = None
    return {
        "sistema": f"{sistema} {platform.release()}",
        "arquitetura": platform.machine(),
        "cpu": cpu,
        "ram_gb": ram_gb,
        "python": platform.python_version(),
    }


def percentil(valores: Sequence[float], q: float) -> float | None:
    """Percentil por posto mais próximo (mesmo critério de `medir_latencia_agentes`)."""
    if not valores:
        return None
    ordenados = sorted(float(v) for v in valores)
    idx = max(0, min(len(ordenados) - 1, math.ceil(q * len(ordenados)) - 1))
    return round(ordenados[idx], 4)


def resumo_latencia(itens: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    todos = [float(i.get("duracao_s", 0.0)) for i in itens]
    com_llm = [
        float(i.get("duracao_s", 0.0))
        for i in itens
        if i.get("chamou_llm", True) and i.get("baseline") not in ("B1", "RAG", "T2")
    ]
    do_cache = sum(1 for i in itens if i.get("do_cache"))
    return {
        "media_s": round(sum(todos) / len(todos), 4) if todos else None,
        "p50_s": percentil(todos, 0.50),
        "p95_s": percentil(todos, 0.95),
        "n_com_llm": len(com_llm),
        "media_com_llm_s": round(sum(com_llm) / len(com_llm), 4) if com_llm else None,
        "p50_com_llm_s": percentil(com_llm, 0.50),
        "p95_com_llm_s": percentil(com_llm, 0.95),
        "do_cache": do_cache,
    }


def _ic_bool(valores: Sequence[bool]) -> dict[str, float] | None:
    if not valores:
        return None
    ic = bootstrap_ic([float(v) for v in valores], b=B_PADRAO, semente=SEMENTE_PADRAO)
    return {"estimativa": ic.estimativa, "ic95_inf": ic.inferior, "ic95_sup": ic.superior}


def _comparar_par(a: Sequence[bool], b: Sequence[bool], nome_a: str, nome_b: str) -> dict[str, Any]:
    mc = mcnemar(a, b)
    dif = bootstrap_ic_diferenca(
        [float(x) for x in a], [float(x) for x in b], b=B_PADRAO, semente=SEMENTE_PADRAO
    )
    return {
        "n_pares": len(a),
        f"diferenca_{nome_b}_menos_{nome_a}": {
            "estimativa": dif.estimativa,
            "ic95_inf": dif.inferior,
            "ic95_sup": dif.superior,
        },
        f"so_{nome_a}_acerta": mc.n10,
        f"so_{nome_b}_acerta": mc.n01,
        "chi2_edwards": mc.chi2,
        "p_valor": mc.p_valor,
        "p_exato": mc.p_exato,
        "significativo_5pct": mc.significativo,
    }


def _sha256_texto(texto: str) -> str:
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


def montar_cabecalho(
    gerador: ClienteLLM,
    indice: IndiceHibrido,
    *,
    limite: int | None,
    etapa: str,
) -> dict[str, Any]:
    cab = metadados_rodada({"gerador": gerador}, checksums=GOLDEN / "checksums.sha256", raiz=RAIZ)
    cab.update(
        {
            "etapa_executada": etapa,
            "semente_llm": 42,
            "semente_bootstrap": SEMENTE_PADRAO,
            "bootstrap_b": B_PADRAO,
            "limiar": LIMIAR_PADRAO,
            "top_k": rs.TOP_K,
            "cobertura_minima": COBERTURA_MINIMA,
            "juiz_llm": "desligado (reprovado na calibração S3, kappa <= 0,164)",
            "sha256_corpus": r4.sha256_corpus(indice.documentos),
            "sha256_corpus_arquivo": cr.sha256_arquivo(cr.CORPUS),
            "sha256_perguntas_golden_set": cr.sha256_arquivo(GOLDEN / "perguntas.jsonl"),
            "sha256_faturas_golden_set": cr.sha256_arquivo(GOLDEN / "faturas_sinteticas.jsonl"),
            "sha256_prompt_analista": _sha256_texto(SISTEMA_ANALISTA),
            "sha256_prompt_pergunta": _sha256_texto(rs.SISTEMA_PERGUNTA),
            "sha256_prompt_fatura": _sha256_texto(rs.SISTEMA_FATURA),
            **cr.contagens_corpus(),
            "limite": limite,
            "maquina": info_maquina(),
        }
    )
    return cab


# --------------------------------------------------------------------------- execução dos braços


def rodar_b1_com_latencia(faturas: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
    saida: list[dict[str, Any]] = []
    for r in faturas:
        t0 = time.perf_counter()
        achados = analisar_nivel_a(rs.converter_fatura(r))
        duracao = round(time.perf_counter() - t0, 5)
        v = rs.veredito_motor(achados)
        saida.append(
            {
                "id": r["id"],
                "baseline": "B1",
                "valido": True,
                "veredito": v,
                "acerto": v == r["gabarito_fatura"],
                "anomalia": r["anomalia_injetada"],
                "linguagem": [x.termo for a in achados for x in verificar_linguagem(a.descricao)],
                "citacoes_inventadas": [],
                "duracao_s": duracao,
                "do_cache": False,
            }
        )
    return saida


def _compactar_item_fatura_llm(item: dict[str, Any]) -> dict[str, Any]:
    """Preserva veredito, achados, citações e metadados mantendo o JSON bem abaixo de 1024 KB."""
    copia = dict(item)
    dados = copia.get("dados")
    if isinstance(dados, dict):
        dados_compactos = dict(dados)
        if isinstance(dados_compactos.get("analise"), str):
            dados_compactos["analise"] = dados_compactos["analise"][:300]
        copia["dados"] = dados_compactos
    return copia


def _rodar_b2_b3_perguntas_retomavel(
    gerador: ClienteLLM,
    indice: IndiceHibrido,
    perguntas: Sequence[dict[str, Any]],
    baseline: str,
    existentes: Mapping[str, dict[str, Any]],
    salvar: Callable[[dict[str, dict[str, Any]]], None],
    say: Callable[[str], None],
    paralelo: int,
) -> list[dict[str, Any]]:
    por_id = dict(existentes)
    pendentes = [p for p in perguntas if not por_id.get(p["id"], {}).get("valido")]
    say(
        f"Perguntas {baseline}: {len(perguntas) - len(pendentes)} prontas, "
        f"{len(pendentes)} pendentes"
    )
    if pendentes:
        novos = rs.rodar_llm_perguntas(gerador, indice, pendentes, baseline, say, paralelo)
        for item in novos:
            por_id[item["id"]] = item
        salvar(por_id)
    return [por_id[p["id"]] for p in perguntas if p["id"] in por_id]


def _rodar_b2_b3_faturas_retomavel(
    gerador: ClienteLLM,
    indice: IndiceHibrido,
    faturas: Sequence[dict[str, Any]],
    baseline: str,
    existentes: Mapping[str, dict[str, Any]],
    salvar: Callable[[dict[str, dict[str, Any]]], None],
    say: Callable[[str], None],
    paralelo: int,
) -> list[dict[str, Any]]:
    por_id = dict(existentes)
    pendentes = [r for r in faturas if not por_id.get(r["id"], {}).get("valido")]
    say(f"Faturas {baseline}: {len(faturas) - len(pendentes)} prontas, {len(pendentes)} pendentes")
    bloco = 10
    for inicio in range(0, len(pendentes), bloco):
        lote = pendentes[inicio : inicio + bloco]
        novos = rs.rodar_llm_faturas(gerador, indice, lote, baseline, say, paralelo)
        for item in novos:
            por_id[item["id"]] = _compactar_item_fatura_llm(item)
        salvar(por_id)
    return [por_id[r["id"]] for r in faturas if r["id"] in por_id]


def _rodar_analista_retomavel(
    gerador: ClienteLLM,
    indice: IndiceHibrido,
    perguntas: Sequence[dict[str, Any]],
    existentes: Mapping[str, dict[str, Any]],
    salvar: Callable[[dict[str, dict[str, Any]]], None],
    say: Callable[[str], None],
) -> list[dict[str, Any]]:
    cliente = r4.ClienteRobusto(gerador)
    analista = AnalistaNormativo(indice, cliente, limiar=LIMIAR_PADRAO)
    por_id = dict(existentes)
    pendentes = [p for p in perguntas if not por_id.get(p["id"], {}).get("valido")]
    say(
        f"Analista (B4/B5/T5): {len(perguntas) - len(pendentes)} prontas, "
        f"{len(pendentes)} pendentes"
    )
    for n, p in enumerate(pendentes, 1):
        reg = r4.registrar_analise(analista, cliente, p)
        por_id[p["id"]] = reg
        if n % 5 == 0 or n == len(pendentes):
            salvar(por_id)
        say(
            f"Analista {n}/{len(pendentes)} {p['id']} -> "
            f"{'ok' if reg['valido'] else reg['erro_tipo']} {reg.get('duracao_s', 0)}s"
        )
    return [por_id[p["id"]] for p in perguntas if p["id"] in por_id]


def _rodar_t5_faturas_retomavel(
    gerador: ClienteLLM,
    indice: IndiceHibrido,
    faturas: Sequence[dict[str, Any]],
    existentes: Mapping[str, dict[str, Any]],
    salvar: Callable[[dict[str, dict[str, Any]]], None],
    say: Callable[[str], None],
) -> list[dict[str, Any]]:
    orq = Orquestrador(indice, gerador, motor=analisar_nivel_a)
    por_id = dict(existentes)
    pendentes = [r for r in faturas if r["id"] not in por_id]
    say(f"Faturas T5: {len(faturas) - len(pendentes)} prontas, {len(pendentes)} pendentes")
    for n, r in enumerate(pendentes, 1):
        item = r4f.avaliar_fatura(orq, r)
        item["baseline"] = "T5"
        item["valido"] = True
        por_id[r["id"]] = item
        if n % 5 == 0 or n == len(pendentes):
            salvar(por_id)
        say(
            f"T5 fatura {n}/{len(pendentes)} {r['id']} -> {item['veredito']} "
            f"chamadas_llm={item['chamadas_llm']} {item['duracao_s']}s"
        )
    return [por_id[r["id"]] for r in faturas if r["id"] in por_id]


# --------------------------------------------------------------------------- avaliação e métricas


def _texto_extrativo_t5(rel: RelatorioAnalise, extrativo: Mapping[str, Any]) -> str:
    if extrativo.get("abstencao"):
        return TEXTO_ABSTENCAO
    por_id = {d.id: d for d in rel.dispositivos}
    linhas = ["Trechos vigentes encontrados no corpus normativo:"]
    for doc_id in extrativo.get("ids", []):
        doc = por_id.get(doc_id)
        if doc is None:
            continue
        trecho = _trecho(doc.texto)
        if verificar_linguagem(trecho, trechos_literais=(trecho,)):
            trecho = f"Consulte o texto oficial de {doc.citacao.ato}, {doc.citacao.dispositivo}."
        linhas.append(f"- {doc.citacao.ato}, {doc.citacao.dispositivo}: “{trecho}”")
    return "\n".join(linhas)


def enriquecer_registro_t5_para_190(
    reg: Mapping[str, Any],
    p: Mapping[str, Any],
    docs: Mapping[str, DocumentoNormativo],
    auditor: Auditor,
) -> dict[str, Any]:
    """Registra candidata pré-Auditor, veredito do Auditor e resposta publicada T5 (#190)."""
    if not reg.get("valido"):
        return dict(reg)
    rel = r4.reconstruir(dict(reg), docs, dict(p))
    res = auditor.auditar(rel)
    extrativo = reg.get("extrativo") or {"abstencao": True, "ids": []}
    if not reg.get("afirmacoes"):
        veredito_auditor = "rejeitada"
    else:
        veredito_auditor = "aceita" if not res.abstencao else "rejeitada"
    candidata_texto = "\n".join(a.texto for a in rel.afirmacoes).strip()
    if not res.abstencao:
        origem = "analista_auditado"
        publicada = res.resposta.texto
        ids_publicados = list(res.resposta.ids_fontes)
    elif extrativo.get("abstencao"):
        origem = "abstencao"
        publicada = TEXTO_ABSTENCAO
        ids_publicados = []
    else:
        origem = "pesquisador_extrativo"
        publicada = _texto_extrativo_t5(rel, extrativo)
        ids_publicados = list(extrativo.get("ids", []))
    return {
        **reg,
        "candidata_texto": candidata_texto,
        "veredito_auditor": veredito_auditor,
        "motivos_auditor": sorted({str(x.motivo) for x in res.problemas}),
        "t5_origem": origem,
        "resposta_publicada": publicada,
        "ids_publicados": ids_publicados,
    }


def avaliar_sem_suporte_llm_pergunta(
    item: Mapping[str, Any],
    p: Mapping[str, Any],
    docs: Mapping[str, DocumentoNormativo],
    medidor: Auditor,
) -> dict[str, Any]:
    """Aplica o mesmo Auditor determinístico da S4 às respostas de B2 e B3 para comparação justa."""
    if not item.get("valido"):
        return {
            "emitiu_sem_suporte": False,
            "motivos_auditor": ["resposta_invalida"],
            "linguagem_contextual": [],
        }
    dados = item.get("dados") or {}
    abst = bool(dados.get("abstencao"))
    resposta = str(dados.get("resposta", "")).strip()
    citacoes_ids = [rs._limpa_id(c) for c in dados.get("citacoes", [])]
    contexto = tuple(docs[i] for i in item.get("contexto_ids", []) if i in docs)
    fontes_citadas = [docs[i] for i in citacoes_ids if i in docs]
    classificacao = classificar_linguagem(resposta, fontes=fontes_citadas)
    termos_rf15 = [o.termo for o in classificacao.ocorrencias if o.nivel is not NivelRF15.PERMITIDO]
    if abst or not resposta:
        return {
            "emitiu_sem_suporte": False,
            "motivos_auditor": [],
            "linguagem_contextual": termos_rf15,
        }
    afirmacao = Afirmacao(
        resposta,
        tuple(citacoes_ids),
        tuple(docs[i].citacao for i in citacoes_ids if i in docs),
    )
    rel = RelatorioAnalise(
        str(p["pergunta"]),
        date.fromisoformat(str(p["data_referencia"])),
        contexto,
        (afirmacao,),
        resposta,
    )
    res = medidor.auditar(rel)
    return {
        "emitiu_sem_suporte": bool(res.problemas),
        "motivos_auditor": sorted({str(x.motivo) for x in res.problemas}),
        "linguagem_contextual": termos_rf15,
    }


def _resumo_b2_b3_perguntas(
    itens: Sequence[Mapping[str, Any]],
    perguntas_por_id: Mapping[str, dict[str, Any]],
    docs: Mapping[str, DocumentoNormativo],
    medidor: Auditor,
) -> dict[str, Any]:
    n = len(itens)
    sem_suporte_flags: list[bool] = []
    rf15_count = 0
    motivos: Counter[str] = Counter()
    for it in itens:
        av = avaliar_sem_suporte_llm_pergunta(it, perguntas_por_id[it["id"]], docs, medidor)
        sem_suporte_flags.append(bool(av["emitiu_sem_suporte"]))
        if av["linguagem_contextual"]:
            rf15_count += 1
        motivos.update(av["motivos_auditor"])
    abst_flags = [bool(i.get("abstencao")) for i in itens]
    esperam = [i for i in itens if i["tipo"] in ("vigencia", "fora_do_corpus")]
    respondiveis = [i for i in itens if i["tipo"] not in ("vigencia", "fora_do_corpus")]
    fora_vig = sum(1 for i in itens if i.get("citacoes_fora_de_vigencia"))
    return {
        "n": n,
        "acerto": _ic_bool([bool(i["acerto"]) for i in itens]),
        "acerto_por_tipo": {
            t: sum(bool(i["acerto"]) for i in itens if i["tipo"] == t)
            / max(sum(1 for i in itens if i["tipo"] == t), 1)
            for t in sorted({str(i["tipo"]) for i in itens})
        },
        "sem_suporte": _ic_bool(sem_suporte_flags),
        "sem_suporte_por_construcao": False,
        "taxa_abstencao": _ic_bool(abst_flags),
        "abstencao_correta_nas_que_exigem": sum(bool(i.get("abstencao")) for i in esperam)
        / max(len(esperam), 1),
        "abstencao_indevida_nas_respondiveis": sum(bool(i.get("abstencao")) for i in respondiveis)
        / max(len(respondiveis), 1),
        "fora_de_vigencia": fora_vig,
        "taxa_fora_de_vigencia": fora_vig / max(n, 1),
        "citacoes_inventadas": sum(1 for i in itens if i.get("citacoes_inventadas")),
        "respostas_invalidas": sum(1 for i in itens if not i.get("valido")),
        "violacoes_rf15": rf15_count,
        "taxa_violacoes_rf15": rf15_count / max(n, 1),
        "motivos_auditor": dict(sorted(motivos.items())),
        "latencia": resumo_latencia(itens),
    }


def rodar_t2_pesquisador(
    indice: IndiceHibrido, perguntas: Sequence[dict[str, Any]]
) -> list[dict[str, Any]]:
    """Mede latência e RF-15 contextual do Pesquisador (T2 real do produto) nas perguntas."""
    pesquisador = Pesquisador(indice, limiar=LIMIAR_PADRAO)
    saida: list[dict[str, Any]] = []
    for p in perguntas:
        data = date.fromisoformat(p["data_referencia"])
        t0 = time.perf_counter()
        ev = pesquisador.buscar_com_citacao(p["pergunta"], data_referencia=data)
        duracao = round(time.perf_counter() - t0, 5)
        r = ev.resposta_extrativa
        fontes = [d for d in ev.dispositivos if d.id in r.ids_fontes]
        classificacao = classificar_linguagem(r.texto, fontes=fontes)
        termos_bloqueados = [
            o.termo for o in classificacao.ocorrencias if o.nivel is not NivelRF15.PERMITIDO
        ]
        saida.append(
            {
                "id": p["id"],
                "baseline": "T2",
                "valido": True,
                "abstencao": r.abstencao,
                "ids_citados": list(r.ids_fontes),
                "linguagem_contextual": termos_bloqueados,
                "duracao_s": duracao,
                "do_cache": False,
            }
        )
    return saida


def _resumo_braco_agente_perguntas(
    nome: str,
    itens: Sequence[Mapping[str, Any]],
    registros_analista: Sequence[Mapping[str, Any]],
    t2_execucao: Mapping[str, Mapping[str, Any]],
) -> dict[str, Any]:
    base = r4.resumo_braco([dict(i) for i in itens])
    n = len(itens)
    reg_por_id = {str(r["id"]): r for r in registros_analista}
    lat_itens: list[dict[str, Any]] = []
    for it in itens:
        pid = str(it["id"])
        if nome == "T2":
            t2_it = t2_execucao.get(pid, {})
            lat_itens.append(
                {
                    "baseline": "T2",
                    "duracao_s": float(t2_it.get("duracao_s", 0.0)),
                    "chamou_llm": False,
                    "do_cache": False,
                }
            )
        else:
            r = reg_por_id.get(pid, {})
            lat_itens.append(
                {
                    "baseline": nome,
                    "duracao_s": float(r.get("duracao_s", 0.0)),
                    "chamou_llm": bool(r.get("chamou_llm")),
                    "do_cache": bool(r.get("do_cache")),
                }
            )
    fora_vig = int(base["perguntas_com_citacao_fora_de_vigencia"])
    if nome == "T2" and t2_execucao:
        rf15 = sum(
            1 for it in itens if t2_execucao.get(str(it["id"]), {}).get("linguagem_contextual")
        )
    else:
        rf15 = int(base["violacoes_rf15"])
    por_construcao = nome in ("B5", "B5_estrutural", "T2", "T5")
    saida: dict[str, Any] = {
        "n": n,
        "acerto": base["acerto"],
        "acerto_por_tipo": base["acerto_por_tipo"],
        "sem_suporte": base["respostas_com_afirmacao_sem_suporte"],
        "sem_suporte_por_construcao": por_construcao,
        "taxa_abstencao": _ic_bool([bool(i["abstencao"]) for i in itens]),
        "abstencao_correta_nas_que_exigem": base["abstencao_correta_nas_que_exigem"],
        "abstencao_indevida_nas_respondiveis": base["abstencao_indevida_nas_respondiveis"],
        "fora_de_vigencia": fora_vig,
        "taxa_fora_de_vigencia": fora_vig / max(n, 1),
        "citacoes_inventadas": int(base["perguntas_com_citacao_inventada"]),
        "respostas_invalidas": 0,
        "violacoes_rf15": rf15,
        "taxa_violacoes_rf15": rf15 / max(n, 1),
        "afirmacoes_emitidas": int(base["afirmacoes_emitidas"]),
        "afirmacoes_sem_suporte": int(base["afirmacoes_sem_suporte"]),
        "trechos_extrativos_com_termo_vedado": int(base["trechos_extrativos_com_termo_vedado"]),
        "motivos_auditor": base["motivos"],
        "latencia": resumo_latencia(lat_itens),
    }
    if nome == "T5":
        saida["origens"] = dict(sorted(Counter(str(i.get("origem", "")) for i in itens).items()))
    return saida


def _resumo_faturas_braco(nome: str, itens: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    n = len(itens)
    com = [i for i in itens if i.get("anomalia")]
    sem = [i for i in itens if not i.get("anomalia")]
    rf15 = sum(
        1
        for i in itens
        if i.get("linguagem") or i.get("linguagem_mensagem") or i.get("linguagem_explicacoes")
    )
    abst = [i.get("veredito") == "abstem" for i in itens]
    saida: dict[str, Any] = {
        "n": n,
        "acerto": _ic_bool([bool(i["acerto"]) for i in itens]),
        "deteccao_anomalia": _ic_bool([i.get("veredito") == "diverge_A" for i in com]),
        "falso_alarme": _ic_bool([i.get("veredito") == "diverge_A" for i in sem]),
        "taxa_abstencao": _ic_bool(abst),
        "respostas_invalidas": sum(1 for i in itens if i.get("veredito") == "invalido"),
        "citacoes_inventadas": sum(1 for i in itens if i.get("citacoes_inventadas")),
        "violacoes_rf15": rf15,
        "latencia": resumo_latencia(itens),
    }
    if nome == "T5":
        saida["resumo_t5"] = r4f.resumir([dict(i) for i in itens])
    return saida


def _auditar_lista(
    itens: Sequence[Mapping[str, Any]], esperados: Sequence[str], *, checar_valido: bool = True
) -> dict[str, Any]:
    contagem = Counter(str(i["id"]) for i in itens)
    validos = {
        str(i["id"])
        for i in itens
        if (not checar_valido) or bool(i.get("valido", i.get("veredito") != "invalido"))
    }
    invalidos = sorted({str(i["id"]) for i in itens} - validos)
    concluidos = [x for x in esperados if x in validos and contagem[x] == 1]
    pendentes = [x for x in esperados if x not in concluidos and x not in invalidos]
    return {
        "esperado": len(esperados),
        "concluidos": len(concluidos),
        "invalidos": invalidos,
        "duplicados": sorted(k for k, v in contagem.items() if v > 1),
        "pendentes": pendentes,
        "fora_do_conjunto": sorted(set(contagem) - set(esperados)),
        "completo": len(concluidos) + len(invalidos) == len(esperados) and not pendentes,
    }


def consolidar_metricas(
    dados_perguntas: dict[str, Any],
    dados_faturas: dict[str, Any],
    *,
    perguntas: Sequence[dict[str, Any]],
    faturas: Sequence[dict[str, Any]],
    indice: IndiceHibrido,
    cabecalho: dict[str, Any],
) -> dict[str, Any]:
    docs = {d.id: d for d in indice.documentos}
    medidor = Auditor(None, cobertura_minima=COBERTURA_MINIMA)
    perg_por_id = {str(p["id"]): p for p in perguntas}
    ids_p = [str(p["id"]) for p in perguntas]
    ids_f = [str(f["id"]) for f in faturas]

    registros_analista = [
        enriquecer_registro_t5_para_190(r, perg_por_id[str(r["id"])], docs, medidor)
        for r in dados_perguntas.get("analista", [])
        if str(r["id"]) in perg_por_id
    ]
    dados_perguntas["analista"] = registros_analista

    bracos_agentes = (
        r4.avaliar_tudo(registros_analista, perg_por_id, docs) if registros_analista else {}
    )
    dados_perguntas["bracos_agentes"] = bracos_agentes

    # Latência e RF-15 contextual do T2 extrativo do Pesquisador sobre o corpus local
    t2_execucao: dict[str, Mapping[str, Any]] = {
        str(it["id"]): it for it in dados_perguntas.get("t2_execucao", [])
    }

    resumo_perguntas: dict[str, Any] = {}
    for b in ("B2", "B3"):
        itens_b = dados_perguntas.get(b.lower(), [])
        if itens_b:
            resumo_perguntas[b] = _resumo_b2_b3_perguntas(itens_b, perg_por_id, docs, medidor)
    for b in ("B4", "B5", "B5_estrutural", "T2", "T5"):
        itens_b = bracos_agentes.get(b, [])
        if itens_b:
            resumo_perguntas[b] = _resumo_braco_agente_perguntas(
                b, itens_b, registros_analista, t2_execucao
            )

    acertos_p: dict[str, list[bool]] = {}
    for b in ("B2", "B3"):
        itens_b = dados_perguntas.get(b.lower(), [])
        if len(itens_b) == len(ids_p):
            acertos_p[b] = [bool(i["acerto"]) for i in itens_b]
    for b in ("B4", "B5", "B5_estrutural", "T2", "T5"):
        itens_b = bracos_agentes.get(b, [])
        if len(itens_b) == len(ids_p):
            acertos_p[b] = [bool(i["acerto"]) for i in itens_b]

    comp_perguntas: dict[str, Any] = {}
    for a, b in (
        ("B2", "B3"),
        ("B4", "B5"),
        ("B5", "T5"),
        ("B4", "T5"),
        ("T2", "T5"),
        ("B3", "T5"),
    ):
        if a in acertos_p and b in acertos_p:
            comp_perguntas[f"{b}_vs_{a}"] = _comparar_par(acertos_p[a], acertos_p[b], a, b)
    if bracos_agentes.get("B4") and bracos_agentes.get("B5"):
        comp_perguntas["gate_s4_B5_vs_B4"] = r4.comparar(bracos_agentes["B4"], bracos_agentes["B5"])

    resumo_faturas: dict[str, Any] = {}
    acertos_f: dict[str, list[bool]] = {}
    for b in BRACOS_FATURAS:
        itens_f = dados_faturas.get(b.lower(), [])
        if itens_f:
            resumo_faturas[b] = _resumo_faturas_braco(b, itens_f)
            if len(itens_f) == len(ids_f):
                acertos_f[b] = [bool(i["acerto"]) for i in itens_f]

    comp_faturas: dict[str, Any] = {}
    for a, b in (("B2", "B3"), ("B1", "B3"), ("B1", "B2"), ("B3", "T5"), ("B2", "T5")):
        if a in acertos_f and b in acertos_f:
            comp_faturas[f"{b}_vs_{a}"] = _comparar_par(acertos_f[a], acertos_f[b], a, b)

    cobertura_baselines: dict[str, Any] = {}
    for b in ("B2", "B3"):
        cobertura_baselines[f"perguntas/{b}"] = _auditar_lista(
            dados_perguntas.get(b.lower(), []), ids_p
        )
    cobertura_baselines["perguntas/analista_B4_B5_T5"] = _auditar_lista(registros_analista, ids_p)
    cobertura_baselines["perguntas/T2"] = _auditar_lista(bracos_agentes.get("T2", []), ids_p)
    cobertura_baselines["faturas/B1"] = _auditar_lista(
        dados_faturas.get("b1", []), ids_f, checar_valido=False
    )
    for b in ("B2", "B3", "T5"):
        if dados_faturas.get(b.lower()):
            cobertura_baselines[f"faturas/{b}"] = _auditar_lista(
                dados_faturas.get(b.lower(), []), ids_f
            )

    nucleo_ok = all(
        cobertura_baselines[k]["completo"]
        for k in (
            "perguntas/B2",
            "perguntas/B3",
            "perguntas/analista_B4_B5_T5",
            "perguntas/T2",
            "faturas/B1",
        )
    )
    todas_ok = all(v["completo"] for v in cobertura_baselines.values())

    return {
        "cabecalho": cabecalho,
        "cobertura": {
            "completo": todas_ok,
            "nucleo_b1_b5_t2_t5_completo": nucleo_ok,
            "baselines": cobertura_baselines,
        },
        "perguntas": resumo_perguntas,
        "perguntas_comparacoes": comp_perguntas,
        "faturas": resumo_faturas,
        "faturas_comparacoes": comp_faturas,
    }


# --------------------------------------------------------------------------- CLI


def executar(args: argparse.Namespace, say: Callable[[str], None] = print) -> int:
    if not args.pular_verificacao_golden:
        problemas = gs.verificar()
        if problemas:
            raise RuntimeError(f"Integridade do golden set comprometida: {problemas}")

    perguntas = rs.ler_jsonl(GOLDEN / "perguntas.jsonl")[: args.limite]
    faturas = rs.ler_jsonl(GOLDEN / "faturas_sinteticas.jsonl")[: args.limite]
    indice = IndiceHibrido.do_corpus()

    saida_p: Path = args.saida_perguntas
    saida_f: Path = args.saida_faturas
    saida_c: Path = args.saida_comparacao

    dados_p = rs._carregar_saida(saida_p)
    dados_f = rs._carregar_saida(saida_f)

    if args.etapa == "metricas":
        if not dados_p and not dados_f:
            raise RuntimeError("Nenhum arquivo de rodada encontrado para recalcular métricas.")
        cab = dict(dados_p.get("cabecalho") or dados_f.get("cabecalho") or {})
        cab["etapa_executada"] = "metricas"
        cab["metricas_recalculadas_utc"] = metadados_rodada({}, raiz=RAIZ)["data_utc"]
    else:
        gerador = criar_cliente("gerador", cache_dir=args.cache_dir)
        cab = montar_cabecalho(gerador, indice, limite=args.limite, etapa=args.etapa)
        dados_p["cabecalho"] = cab
        dados_f["cabecalho"] = cab

        rodar_b1 = args.etapa in ("completa", "nucleo", "b1")
        rodar_perg = args.etapa in ("completa", "nucleo", "perguntas")
        rodar_fat_b2_b3 = args.etapa in ("completa", "faturas-b2-b3")
        rodar_fat_t5 = args.etapa in ("completa", "faturas-t5")

        if rodar_b1:
            dados_f["b1"] = rodar_b1_com_latencia(faturas)
            rs._gravar(dados_f, saida_f)
            ok_b1 = sum(1 for i in dados_f["b1"] if i["acerto"])
            say(f"Faturas B1: {ok_b1}/{len(faturas)} acertos")

        if rodar_perg:
            dados_p["t2_execucao"] = rodar_t2_pesquisador(indice, perguntas)
            rs._gravar(dados_p, saida_p)
            for b in ("B2", "B3"):
                chave = b.lower()
                existentes = {str(i["id"]): i for i in dados_p.get(chave, [])}

                def _salvar_p(mapa: dict[str, dict[str, Any]], k: str = chave) -> None:
                    dados_p[k] = [mapa[p["id"]] for p in perguntas if p["id"] in mapa]
                    rs._gravar(dados_p, saida_p)

                dados_p[chave] = _rodar_b2_b3_perguntas_retomavel(
                    gerador, indice, perguntas, b, existentes, _salvar_p, say, args.paralelo
                )
                rs._gravar(dados_p, saida_p)

            exist_a = {str(i["id"]): i for i in dados_p.get("analista", [])}

            def _salvar_a(mapa: dict[str, dict[str, Any]]) -> None:
                dados_p["analista"] = [mapa[p["id"]] for p in perguntas if p["id"] in mapa]
                rs._gravar(dados_p, saida_p)

            dados_p["analista"] = _rodar_analista_retomavel(
                gerador, indice, perguntas, exist_a, _salvar_a, say
            )
            rs._gravar(dados_p, saida_p)

        if rodar_fat_b2_b3:
            for b in ("B2", "B3"):
                chave = b.lower()
                existentes = {str(i["id"]): i for i in dados_f.get(chave, [])}

                def _salvar_f(mapa: dict[str, dict[str, Any]], k: str = chave) -> None:
                    dados_f[k] = [mapa[r["id"]] for r in faturas if r["id"] in mapa]
                    rs._gravar(dados_f, saida_f)

                dados_f[chave] = _rodar_b2_b3_faturas_retomavel(
                    gerador, indice, faturas, b, existentes, _salvar_f, say, args.paralelo
                )
                rs._gravar(dados_f, saida_f)

        if rodar_fat_t5:
            exist_t5 = {str(i["id"]): i for i in dados_f.get("t5", [])}

            def _salvar_t5(mapa: dict[str, dict[str, Any]]) -> None:
                dados_f["t5"] = [mapa[r["id"]] for r in faturas if r["id"] in mapa]
                rs._gravar(dados_f, saida_f)

            dados_f["t5"] = _rodar_t5_faturas_retomavel(
                gerador, indice, faturas, exist_t5, _salvar_t5, say
            )
            rs._gravar(dados_f, saida_f)

    comparacao = consolidar_metricas(
        dados_p,
        dados_f,
        perguntas=perguntas,
        faturas=faturas,
        indice=indice,
        cabecalho=cab,
    )
    # A etapa `metricas` só recalcula a comparação: regravar os brutos mudaria a ordem das chaves
    # e quebraria o SHA-256 publicado em `sha256_artefatos` e no relatório.
    if args.etapa != "metricas":
        if dados_p:
            rs._gravar(dados_p, saida_p)
        if dados_f:
            rs._gravar(dados_f, saida_f)

    comparacao["sha256_artefatos"] = {
        saida_p.name: cr.sha256_arquivo(saida_p) if saida_p.exists() else None,
        saida_f.name: cr.sha256_arquivo(saida_f) if saida_f.exists() else None,
    }
    rs._gravar(comparacao, saida_c)
    esperados_todos = ids_esperados()
    say(
        f"Rodada S7 gravada em {saida_c} "
        f"(completo={comparacao['cobertura']['completo']}, "
        f"nucleo={comparacao['cobertura']['nucleo_b1_b5_t2_t5_completo']}, "
        f"golden={len(esperados_todos['perguntas'])}p/{len(esperados_todos['faturas'])}f)"
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument(
        "--etapa",
        choices=[
            "completa",
            "nucleo",
            "b1",
            "perguntas",
            "faturas-b2-b3",
            "faturas-t5",
            "metricas",
        ],
        default="completa",
    )
    ap.add_argument("--limite", type=int, default=None, help="restringe aos N primeiros itens")
    ap.add_argument("--paralelo", type=int, default=1, help="chamadas simultâneas ao LLM")
    ap.add_argument("--cache-dir", type=Path, default=CACHE)
    ap.add_argument("--saida-perguntas", type=Path, default=SAIDA_PERGUNTAS)
    ap.add_argument("--saida-faturas", type=Path, default=SAIDA_FATURAS)
    ap.add_argument("--saida-comparacao", type=Path, default=SAIDA_COMPARACAO)
    ap.add_argument("--pular-verificacao-golden", action="store_true", help=argparse.SUPPRESS)
    args = ap.parse_args(argv)
    with rs.trava_de_rodada(args.saida_comparacao.with_suffix(".lock")):
        return executar(args)


if __name__ == "__main__":
    raise SystemExit(main())
