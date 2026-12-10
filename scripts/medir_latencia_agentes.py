"""Mede POST /analisar com uma fatura sintética, um Uvicorn isolado e Ollama local."""

from __future__ import annotations

import argparse
import json
import os
import platform
import re
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from collections.abc import Iterator, Sequence
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from math import ceil
from pathlib import Path
from time import perf_counter, sleep
from typing import Any, cast
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from uuid import uuid4

from demonstrar_multiagentes import fatura_divergente

from fa_agentes.llm import ClienteOllama, criar_cliente_servico

RAIZ = Path(__file__).resolve().parents[1]
AGENTES = ("Pesquisador", "Analista", "Auditor", "Comunicador")
_ENDERECO = re.compile(r"Uvicorn running on (http://127\.0\.0\.1:\d+)")


@dataclass(frozen=True, slots=True)
class Requisicao:
    request_id: str
    duracao_ms: float
    status_http: int | None
    agentes: str | None = None
    timeout: bool = False


def _comando(*args: str) -> str:
    try:
        return subprocess.check_output(
            args, cwd=RAIZ, text=True, stderr=subprocess.DEVNULL, timeout=10
        ).strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def _hardware() -> dict[str, object]:
    sistema = platform.system()
    cpu = platform.processor()
    ram = 0
    gpus: list[dict[str, object]] = []
    if sistema == "Darwin":
        cpu = _comando("sysctl", "-n", "machdep.cpu.brand_string") or cpu
        ram = int(_comando("sysctl", "-n", "hw.memsize") or 0)
        dados = json.loads(_comando("system_profiler", "-json", "SPDisplaysDataType") or "{}")
        gpus = [
            {
                "modelo": gpu.get("sppci_model"),
                "nucleos": gpu.get("sppci_cores"),
                "driver": str(gpu.get("spdisplays_mtlgpufamilysupport", "")).replace(
                    "spdisplays_metal", "Metal "
                )
                or None,
            }
            for gpu in dados.get("SPDisplaysDataType", [])
        ]
    elif sys.platform == "linux":
        cpuinfo = Path("/proc/cpuinfo").read_text(encoding="utf-8")
        modelo = re.search(r"^model name\s*:\s*(.+)$", cpuinfo, re.MULTILINE)
        cpu = modelo[1] if modelo else cpu
        ram = os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE")
    elif sistema == "Windows":
        ram = int(
            _comando(
                "powershell",
                "-NoProfile",
                "-Command",
                "(Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory",
            )
            or 0
        )
        dados = json.loads(
            _comando(
                "powershell",
                "-NoProfile",
                "-Command",
                "@(Get-CimInstance Win32_VideoController | Select-Object Name,DriverVersion)"
                " | ConvertTo-Json -Compress -AsArray",
            )
            or "[]"
        )
        gpus = [{"modelo": gpu["Name"], "driver": gpu["DriverVersion"]} for gpu in dados]

    if sistema == "Linux":
        for linha in _comando(
            "nvidia-smi", "--query-gpu=name,driver_version", "--format=csv,noheader"
        ).splitlines():
            modelo_gpu, _, driver = linha.partition(",")
            gpus.append({"modelo": modelo_gpu.strip(), "driver": driver.strip()})
        tem_driver_nvidia = bool(gpus)
        for bloco in re.split(r"\n(?=\S)", _comando("lspci", "-k")):
            if not (linhas := bloco.splitlines()):
                continue
            dispositivo = re.search(r"(?:VGA|3D|Display).*?: (.+)", linhas[0])
            if dispositivo:
                modulo = re.search(r"Kernel driver in use: (.+)", bloco)
                driver_nome = modulo[1] if modulo else None
                if driver_nome != "nvidia" or not tem_driver_nvidia:
                    gpus.append({"modelo": dispositivo[1], "driver": driver_nome})
    return {
        "sistema": sistema,
        "versao": platform.mac_ver()[0] if sistema == "Darwin" else platform.release(),
        "kernel": platform.release(),
        "build_sistema": _comando("sysctl", "-n", "kern.osversion")
        if sistema == "Darwin"
        else None,
        "arquitetura": platform.machine(),
        "cpu": cpu or platform.machine(),
        "nucleos_logicos": os.cpu_count(),
        "ram_bytes": ram or None,
        "gpus": gpus,
        "python": platform.python_version(),
    }


def _json_ollama(url: str, caminho: str) -> dict[str, Any]:
    with urlopen(f"{url}{caminho}", timeout=5) as resposta:  # noqa: S310 -- apenas loopback
        return cast(dict[str, Any], json.load(resposta))


def _modelo_carregado(url: str, modelo: str, modo: str) -> dict[str, object]:
    nome = modelo if ":" in modelo.rsplit("/", 1)[-1] else f"{modelo}:latest"
    for dados in _json_ollama(url, "/api/ps").get("models", []):
        if dados.get("name") != nome:
            continue
        vram = int(dados["size_vram"])
        if (vram == 0) != (modo == "cpu"):
            raise ValueError(f"{nome} carregado com {vram} bytes em VRAM, modo esperado {modo}.")
        return {
            "nome": nome,
            "digest": dados["digest"],
            "bytes": dados["size"],
            "vram_bytes": vram,
            "contexto": dados.get("context_length"),
            "quantizacao": dados.get("details", {}).get("quantization_level"),
        }
    raise ValueError(f"{nome} não está carregado no Ollama após uma análise.")


@contextmanager
def _api_local() -> Iterator[tuple[str, Path]]:
    with tempfile.TemporaryDirectory(prefix="fa-bench-") as pasta:
        log = Path(pasta) / "api.log"
        with log.open("wb") as saida:
            processo = subprocess.Popen(
                [
                    sys.executable,
                    "-m",
                    "uvicorn",
                    "fa_api.main:app",
                    "--host",
                    "127.0.0.1",
                    "--port",
                    "0",
                    "--no-access-log",
                    "--no-use-colors",
                ],
                cwd=RAIZ,
                stdout=saida,
                stderr=subprocess.STDOUT,
            )
        try:
            prazo = perf_counter() + 45
            while processo.poll() is None and perf_counter() < prazo:
                log_inicial = log.read_text(encoding="utf-8", errors="replace")
                if encontrado := _ENDERECO.search(log_inicial):
                    yield encontrado[1], log
                    return
                sleep(0.05)
            raise RuntimeError("O Uvicorn dedicado não iniciou em até 45 segundos.")
        finally:
            if processo.poll() is None:
                processo.terminate()
                try:
                    processo.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    processo.kill()
                    processo.wait()


def _analisar(url: str, corpo: bytes, timeout_s: float) -> Requisicao:
    rid = str(uuid4())
    req = Request(
        f"{url}/analisar",
        data=corpo,
        headers={"Content-Type": "application/json", "X-Request-ID": rid},
    )
    inicio = perf_counter()
    try:
        with urlopen(req, timeout=timeout_s) as resp:  # noqa: S310 -- Uvicorn local
            status = resp.status
            resultado = json.load(resp)
            if resp.headers.get("X-Request-ID") != rid:
                raise ValueError("A API encerrou a requisição sem o request_id de correlação.")
        agentes = resultado["agentes"]
        if agentes not in {"concluido", "tempo_esgotado", "indisponivel", "nao_executado"}:
            raise ValueError("A API devolveu um estado de agentes desconhecido.")
        return Requisicao(rid, (perf_counter() - inicio) * 1000, status, agentes)
    except HTTPError as erro:
        erro.close()
        return Requisicao(
            rid, (perf_counter() - inicio) * 1000, erro.code, timeout=erro.code == 504
        )
    except URLError as erro:
        return Requisicao(
            rid,
            (perf_counter() - inicio) * 1000,
            None,
            timeout=isinstance(erro.reason, TimeoutError),
        )
    except TimeoutError:
        return Requisicao(rid, (perf_counter() - inicio) * 1000, None, timeout=True)


def _eventos(log: str, ids: set[str]) -> Iterator[dict[str, Any]]:
    for linha in log.splitlines():
        _, encontrado, json_log = linha.partition('{"evento":')
        if encontrado:
            evento = json.loads(encontrado + json_log)
            if evento.get("request_id") in ids:
                yield evento


def _percentis(amostras: list[tuple[float, bool]]) -> dict[str, float | int | None]:
    duracoes = sorted(duracao for duracao, _ in amostras)
    n = len(duracoes)
    timeouts = sum(timeout for _, timeout in amostras)
    return {
        "amostras": n,
        "p50_ms": round(duracoes[ceil(n * 0.50) - 1], 3) if n else None,
        "p95_ms": round(duracoes[ceil(n * 0.95) - 1], 3) if n else None,
        "timeouts": timeouts,
        "taxa_timeout": timeouts / n if n else None,
    }


def _resumo(requisicoes: Sequence[Requisicao], log: str) -> dict[str, object]:
    por_agente: dict[str, list[tuple[float, bool]]] = {agente: [] for agente in AGENTES}
    origens: dict[str, Counter[str]] = defaultdict(Counter)
    timeouts: set[str] = set()
    for evento in _eventos(log, {req.request_id for req in requisicoes}):
        if evento.get("timeout") is True:
            timeouts.add(evento["request_id"])
        agente = evento.get("agente")
        if evento["evento"] == "agente" and agente in por_agente:
            duracao = float(evento["duracao_ms"])
            por_agente[agente].append((duracao, evento["timeout"] is True))
            origem = evento["origem"]
            if origem not in {"llm", "fallback_t5"}:
                raise ValueError("A API registrou uma origem de agente desconhecida.")
            origens[agente][origem] += 1
    return {
        "analise": _percentis(
            [
                (
                    req.duracao_ms,
                    req.timeout or req.agentes == "tempo_esgotado" or req.request_id in timeouts,
                )
                for req in requisicoes
            ]
        ),
        "agentes": {
            agente: {**_percentis(amostras), "origens": dict(origens[agente])}
            for agente, amostras in por_agente.items()
        },
        "status_http": dict(Counter(str(req.status_http or "sem_resposta") for req in requisicoes)),
        "status_agentes": dict(Counter(req.agentes or "sem_resposta" for req in requisicoes)),
    }


def _medir(args: argparse.Namespace) -> tuple[dict[str, object], bool]:
    # Compartilha os defaults do serviço; a API dedicada herda o mesmo ambiente.
    from fa_api.main import (
        CONCORRENCIA_AGENTES,
        TEMPO_MAXIMO_AGENTES_SEGUNDOS,
        TEMPO_MAXIMO_FILA_AGENTES_SEGUNDOS,
    )

    commit = _comando("git", "rev-parse", "HEAD")
    cliente = criar_cliente_servico(os.environ)
    assert isinstance(cliente, ClienteOllama)
    url_ollama = cliente.url.rstrip("/")
    versao_ollama = _json_ollama(url_ollama, "/api/version")["version"]
    corpo = fatura_divergente().model_dump_json().encode()
    timeout_s = TEMPO_MAXIMO_AGENTES_SEGUNDOS + TEMPO_MAXIMO_FILA_AGENTES_SEGUNDOS + 10
    with _api_local() as (url, log):
        for _ in range(args.aquecimento):
            r = _analisar(url, corpo, timeout_s)
            if r.status_http != 200 or r.agentes == "indisponivel":
                raise ValueError(f"Falha no aquecimento: HTTP {r.status_http}, {r.agentes=}.")
        modelo = _modelo_carregado(url_ollama, cliente.modelo, args.modo)
        with ThreadPoolExecutor(max_workers=args.concorrencia) as pool:
            requisicoes = list(
                pool.map(lambda _: _analisar(url, corpo, timeout_s), range(args.requisicoes))
            )
        _modelo_carregado(url_ollama, cliente.modelo, args.modo)
        resumo = _resumo(requisicoes, log.read_text(encoding="utf-8", errors="replace"))

    if _comando("git", "rev-parse", "HEAD") != commit:
        raise RuntimeError("O commit mudou durante a rodada. Execute novamente no mesmo commit.")
    valido = all(r.status_http == 200 and r.agentes != "indisponivel" for r in requisicoes)
    return {
        "data_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "commit": commit or None,
        "hardware": _hardware(),
        "ollama": {"versao": versao_ollama, "modo_verificado": args.modo, "modelo": modelo},
        "configuracao": {
            "FA_AGENTES_CONCORRENCIA": CONCORRENCIA_AGENTES,
            "FA_AGENTES_TIMEOUT_S": TEMPO_MAXIMO_AGENTES_SEGUNDOS,
            "FA_AGENTES_FILA_TIMEOUT_S": TEMPO_MAXIMO_FILA_AGENTES_SEGUNDOS,
            "FA_LLM_PROVEDOR": "ollama",
            "FA_LLM_URL": url_ollama,
            "FA_LLM_MODELO": cliente.modelo,
            "FA_LLM_TIMEOUT_S": cliente.timeout_s,
            "FA_LLM_CONTEXTO": cliente.contexto,
            "FA_LLM_MAX_TOKENS": cliente.max_tokens,
            "FA_LLM_KEEP_ALIVE": cliente.keep_alive,
            "FA_RAG_EMBEDDER": "hash",
            "temperatura": cliente.temperatura,
            "semente": cliente.semente,
            "pensar": cliente.pensar,
        },
        "rodada": {
            "requisicoes": args.requisicoes,
            "concorrencia_cliente": args.concorrencia,
            "aquecimento": args.aquecimento,
            "timeout_cliente_s": timeout_s,
        },
        **resumo,
    }, valido


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--modo", choices=["cpu", "gpu"], required=True)
    parser.add_argument("--modelo", default="qwen2.5:1.5b")
    parser.add_argument("--url-ollama", default="http://127.0.0.1:11434")
    parser.add_argument("--requisicoes", type=int, default=20)
    parser.add_argument("--concorrencia", type=int, default=1)
    parser.add_argument("--aquecimento", type=int, default=2)
    args = parser.parse_args(argv)
    if min(args.requisicoes, args.concorrencia, args.aquecimento) < 1:
        parser.error("requisições, concorrência e aquecimento devem ser positivos")
    url = urlsplit(args.url_ollama)
    if (
        url.scheme != "http"
        or url.hostname not in {"127.0.0.1", "::1", "localhost"}
        or url.username is not None
        or url.path not in {"", "/"}
        or url.query
        or url.fragment
    ):
        parser.error("informe a URL HTTP local do Ollama, sem credenciais, caminho ou query")
    os.environ.update(
        FA_LLM_PROVEDOR="ollama",
        FA_LLM_MODELO=args.modelo,
        FA_LLM_URL=args.url_ollama.rstrip("/"),
        FA_RAG_EMBEDDER="hash",
    )
    os.environ.pop("FA_RAG_ARQUIVO_VETORES", None)
    try:
        resultado, valido = _medir(args)
    except (OSError, RuntimeError, ValueError) as erro:
        parser.exit(1, f"Benchmark interrompido: {erro}\n")
    print(json.dumps(resultado, ensure_ascii=False, indent=2))
    return 0 if valido else 1


if __name__ == "__main__":
    raise SystemExit(main())
