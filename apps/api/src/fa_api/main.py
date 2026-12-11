"""API para conferência determinística e análise complementar de agentes."""

import asyncio
import base64
import binascii
import contextlib
import contextvars
import functools
import hmac
import json
import logging
import os
import re
import shutil
import traceback
import uuid
from collections import deque
from collections.abc import AsyncIterator, Awaitable, Callable, Iterable, Iterator, Mapping
from datetime import date
from math import ceil, isfinite
from threading import Lock
from time import perf_counter
from typing import Any, Literal
from urllib.parse import urlsplit

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, PrivateAttr, model_validator

from fa_agentes import (
    Persona,
    RespostaPergunta,
    analisar_com_agentes,
    obter_orquestrador,
    provedor_llm_servico,
    verificar_linguagem,
)
from fa_agentes.llm import OllamaIndisponivel
from fa_agentes.observabilidade import ouvinte, registrar_evento
from fa_api import __version__
from fa_api.documentos import (
    MAX_PIXELS,
    MAX_PIXELS_TESSERACT,
    ExtratorTesseract,
    renderizar_pagina,
    tesseract_disponivel,
    validar_foto,
)
from fa_api.limites import LimitesDeEntrada
from fa_contratos import Achado, Citacao, Fatura, distribuidora_brasilia
from fa_extracao import ErroExtracao, FaturaCandidata, ForaDoEscopo, VlmIndisponivel
from fa_extracao.ocr import SemCamposOCR
from fa_motor import analisar_nivel_a, analisar_nivel_b_api
from fa_motor.nivel_b import carregar_tabela_tarifas_versionada
from fa_rag import ErroPersistenciaIndice, carregar_corpus
from fa_rag.prazos import prazo_agentes

logger = logging.getLogger("fa_api")
logger_fluxo = logging.getLogger("uvicorn.error.fluxo")
# Na configuração padrão, o Uvicorn instala seu próprio handler e deixa a raiz sem destino.
# Compartilha esse destino com a biblioteca RAG apenas quando ela não tem configuração própria.
logger_rag = logging.getLogger("fa_rag.vector_store")
if not logger_rag.hasHandlers():
    for handler in logging.getLogger("uvicorn").handlers:
        logger_rag.addHandler(handler)
    if logger_rag.handlers and logger_rag.level == logging.NOTSET:
        logger_rag.setLevel(logging.getLogger("uvicorn").getEffectiveLevel())

# Somente UUIDs v4 podem ser propagados. Texto livre no cabeçalho pode conter dados pessoais.
_REQUEST_ID: contextvars.ContextVar[str] = contextvars.ContextVar("request_id", default="-")
_REQUEST_ID_VALIDO = re.compile(
    r"[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}", re.I
)

StatusAgentes = Literal["concluido", "tempo_esgotado", "indisponivel", "nao_executado"]
EtapaAnalise = Literal["extracao", "motor", "rag", "agentes"]


def _escrever_evento(evento: str, campos: Mapping[str, object]) -> None:
    if evento == "agente":
        metricas.registrar_passo(campos.get("agente"), campos.get("duracao_ms"))
    logger_fluxo.info(
        json.dumps(
            {"evento": evento, "request_id": _REQUEST_ID.get(), **campos}, ensure_ascii=False
        )
    )


def _registrar_falha(contexto: str, erro: BaseException, nivel: int = logging.ERROR) -> None:
    """Registra os quadros da pilha sem caminhos pessoais, valores locais ou texto-fonte."""
    pilha = "\n".join(
        f"{os.path.basename(quadro.f_code.co_filename)}:{linha} em {quadro.f_code.co_name}"
        for quadro, linha in traceback.walk_tb(erro.__traceback__)
    )
    logger.log(
        nivel, "%s: %s (request_id=%s)\n%s", contexto, type(erro).__name__, _REQUEST_ID.get(), pilha
    )
    registrar_evento("falha", etapa=contexto, erro=type(erro).__name__)


# Preserva os orçamentos do perfil Ollama e do perfil extrativo da aplicação.
USA_OLLAMA = provedor_llm_servico() == "ollama"
TEMPO_MAXIMO_AGENTES_SEGUNDOS = float(
    os.getenv("FA_AGENTES_TIMEOUT_S") or ("60" if USA_OLLAMA else "15")
)
TEMPO_MAXIMO_FILA_AGENTES_SEGUNDOS = float(os.getenv("FA_AGENTES_FILA_TIMEOUT_S") or "2")
CONCORRENCIA_AGENTES = int(os.getenv("FA_AGENTES_CONCORRENCIA") or ("1" if USA_OLLAMA else "2"))
_VAGAS_AGENTES = asyncio.Semaphore(CONCORRENCIA_AGENTES)


async def _com_vaga[T](trabalho: Callable[[], Awaitable[T]], timeout: float) -> T:
    """A espera e a execução têm prazos próprios; o HTTP acompanha a execução."""
    vagas = _VAGAS_AGENTES
    async with asyncio.timeout(TEMPO_MAXIMO_FILA_AGENTES_SEGUNDOS):
        await vagas.acquire()
    try:
        with prazo_agentes(timeout):
            async with asyncio.timeout(timeout):
                return await trabalho()
    finally:
        vagas.release()


def _devolver_vaga(vagas: asyncio.Semaphore, tarefa: "asyncio.Future[Any]") -> None:
    vagas.release()
    if not tarefa.cancelled():
        tarefa.exception()  # já tratada por quem esperou; evita o aviso de exceção não lida


# Leitura de foto usa um semáforo próprio: um modelo de visão local ocupa a GPU por minutos e não
# pode tomar as vagas dos agentes.
_VAGAS_FOTO = asyncio.Semaphore(int(os.getenv("FA_FOTO_CONCORRENCIA", "1")))

# Leitura de PDF também tem vagas próprias. Dividindo com os agentes, duas análises com LLM local
# (~25 s cada) faziam um PDF que se lê em milissegundos cair em 504 na fila; e um PDF lento, cuja
# thread segue rodando depois do timeout, prendia uma vaga dos agentes.
_VAGAS_PDF = asyncio.Semaphore(int(os.getenv("FA_PDF_CONCORRENCIA", "2")))


async def _com_vaga_documento[T](
    trabalho: Callable[[], Awaitable[T]], timeout: float, vagas: asyncio.Semaphore
) -> T:
    """Threads de OCR retêm a vaga de documento até concluírem o trabalho."""
    loop = asyncio.get_running_loop()
    prazo = loop.time() + timeout
    await asyncio.wait_for(vagas.acquire(), timeout=timeout)
    tarefa = asyncio.ensure_future(trabalho())
    tarefa.add_done_callback(functools.partial(_devolver_vaga, vagas))
    return await asyncio.wait_for(asyncio.shield(tarefa), timeout=max(prazo - loop.time(), 0))


ExecutarAgentes = Callable[[Fatura], Awaitable[list[Achado]]]


class MetricasAnalise:
    """Contadores em memória para acompanhar a operação local da API."""

    _ETAPAS = ("extracao", "motor", "rag", "agentes")
    _AGENTES = {
        "Pesquisador": "pesquisador",
        "Analista": "analista",
        "Auditor": "auditor",
        "Comunicador": "comunicador",
    }

    def __init__(self) -> None:
        self._lock = Lock()
        self._requisicoes = 0
        self._duracao_total_segundos = 0.0
        self._rotas = {
            "/analisar": "analisar",
            "/perguntar": "perguntar",
            "/extrair": "extrair_pdf",
            "/extrair-foto": "extrair_foto",
        }
        self._duracoes: dict[str, deque[float]] = {
            nome: deque(maxlen=256)
            for nome in (*self._rotas.values(), *self._ETAPAS, *self._AGENTES.values())
        }

    def registrar(self, duracao_segundos: float) -> None:
        with self._lock:
            self._requisicoes += 1
            self._duracao_total_segundos += duracao_segundos

    def resumo(self) -> dict[str, float | int]:
        with self._lock:
            media = self._duracao_total_segundos / self._requisicoes if self._requisicoes else 0.0
            return {
                "requisicoes_analisadas": self._requisicoes,
                "duracao_media_segundos": round(media, 6),
                **self._resumir_duracoes(self._duracoes),
            }

    def processamento(self) -> dict[str, float | int]:
        with self._lock:
            return self._resumir_duracoes(self._rotas.values())

    def _resumir_duracoes(self, nomes: Iterable[str]) -> dict[str, float | int]:
        resumo: dict[str, float | int] = {}
        for nome in nomes:
            duracoes = self._duracoes[nome]
            resumo[f"{nome}_p95_amostras"] = len(duracoes)
            if duracoes:
                ordenadas = sorted(duracoes)
                resumo[f"{nome}_p95_segundos"] = round(
                    ordenadas[ceil(len(ordenadas) * 0.95) - 1], 6
                )
                resumo[f"{nome}_duracao_ultima_segundos"] = round(duracoes[-1], 6)
        return resumo

    def registrar_rota(self, caminho: str, duracao: float) -> None:
        nome = self._rotas.get(caminho)
        if nome:
            with self._lock:
                self._duracoes[nome].append(duracao)

    @contextlib.contextmanager
    def medir_etapa(self, etapa: EtapaAnalise) -> Iterator[None]:
        inicio = perf_counter()
        try:
            yield
        finally:
            duracao = perf_counter() - inicio
            with self._lock:
                self._duracoes[etapa].append(duracao)

    def registrar_passo(self, agente: object, duracao_ms: object) -> None:
        if not isinstance(agente, str) or not isinstance(duracao_ms, (int, float)):
            return
        nome = self._AGENTES.get(agente)
        if nome is None or not isfinite(duracao_ms) or duracao_ms < 0:
            return
        duracao = duracao_ms / 1000
        with self._lock:
            self._duracoes[nome].append(duracao)
            if nome == "pesquisador":
                self._duracoes["rag"].append(duracao)


class RespostaAnalise(BaseModel):
    """Achados determinísticos para a fatura recebida.

    ``agentes`` diz o que aconteceu com a análise complementar, para o cliente distinguir "os
    agentes rodaram e não acrescentaram nada" (``concluido``) de "os agentes falharam"
    (``indisponivel`` ou ``tempo_esgotado``) e de "os agentes não rodaram" (``nao_executado``).
    """

    achados: list[Achado]
    aviso: str | None = None
    agentes: StatusAgentes = "concluido"


PDF_TAMANHO_MAXIMO_BYTES = int(os.getenv("FA_PDF_MAX_BYTES", str(5 * 1024 * 1024)))
PDF_PAGINAS_MAXIMAS = int(os.getenv("FA_PDF_MAX_PAGINAS", "5"))

MSG_PDF_INVALIDO = (
    "Não foi possível ler o PDF: o arquivo está corrompido ou não é um PDF válido. "
    "Envie outro arquivo ou digite os dados da fatura."
)
MSG_PDF_SEM_TEXTO = (
    "O PDF não tem camada de texto (parece digitalizado ou é uma imagem). "
    "Envie o PDF original da distribuidora ou digite os dados da fatura."
)
MSG_PDF_PROTEGIDO = (
    "O PDF está protegido por senha e não pode ser lido. "
    "Envie uma cópia sem proteção ou digite os dados da fatura."
)
MSG_PDF_MUITAS_PAGINAS = (
    "O PDF tem mais páginas do que o limite aceito ({limite}). "
    "Envie só as páginas da fatura ou digite os dados."
)
MSG_EXTRACAO_FALHOU = (
    "Não foi possível extrair os dados da fatura do PDF. "
    "Confira o arquivo ou digite os dados manualmente."
)
MSG_ANALISE_INDISPONIVEL = "A análise adicional está indisponível; os achados A seguem disponíveis."
MSG_ANALISE_TEMPO_ESGOTADO = (
    "A análise adicional não respondeu a tempo; os achados A seguem disponíveis."
)
MSG_AGENTES_TEMPO_ESGOTADO = (
    "A análise com os agentes não respondeu a tempo; "
    "os achados determinísticos do motor foram preservados e nenhuma conclusão foi inferida."
)
MSG_ERRO_INTERNO = (
    "Erro interno ao processar a solicitação. Tente de novo; se persistir, informe o request_id."
)
MSG_AGENTES_INDISPONIVEIS = (
    "A análise com os agentes está indisponível no momento; "
    "os achados determinísticos do motor foram preservados e nenhuma conclusão foi inferida."
)
TAMANHO_MAXIMO_FOTO_BYTES = 10 * 1024 * 1024  # mesmo limite do extrator de foto (vlm.py)
TAMANHO_MAXIMO_FOTO_BASE64 = 4 * ((TAMANHO_MAXIMO_FOTO_BYTES + 2) // 3)
ITENS_MAXIMOS_FATURA = max(1, int(os.getenv("FA_ITENS_MAXIMOS_FATURA", "100")))
TEMPO_MAXIMO_FOTO_SEGUNDOS = float(os.getenv("FA_FOTO_TIMEOUT_S", "300"))
LEITOR_IMAGEM = os.getenv("FA_LEITOR_IMAGEM", "ollama")
if LEITOR_IMAGEM not in {"ollama", "tesseract"}:
    raise ValueError("FA_LEITOR_IMAGEM deve ser ollama ou tesseract.")
OCR_PDF = os.getenv("FA_OCR_PDF", "0") == "1"
VISAO_OBRIGATORIA = os.getenv("FA_PRONTIDAO_EXIGE_VISAO", "0") == "1"
AMBIENTE_PRODUCAO = os.getenv("FA_AMBIENTE", "local") == "producao"
MSG_FOTO_NAO_LIDA = (
    "Não foi possível ler a foto. Envie outra foto (JPEG, PNG ou WEBP, até 10 MB), "
    "envie o PDF da fatura ou digite os dados."
)
MSG_LEITURA_INCOMPLETA = (
    "A leitura da foto trouxe um item ou campo que não pôde ser aceito "
    "(parte do texto pode ter sido descartada por segurança). "
    "Confira a foto ou digite os dados da fatura."
)
MSG_CAMPOS_PENDENTES = (
    "A foto não trouxe todos os campos obrigatórios. Digite os campos indicados para continuar."
)
MSG_LEITOR_INDISPONIVEL = (
    "O leitor de fotos não está disponível agora. Envie o PDF da fatura ou digite os dados."
)
MSG_SAIDA_BLOQUEADA = "Texto omitido por não atender à política de linguagem do produto."
MSG_ENTRADA_BLOQUEADA = (
    "A entrada contém instruções incompatíveis com a análise da fatura. "
    "Remova essas instruções e tente novamente."
)


def _validar_pdf_base64(texto: str) -> bytes:
    """Base64 válido, dentro do tamanho máximo e com a assinatura ``%PDF-`` (senão, 422)."""
    try:
        dados = base64.b64decode(texto, validate=True)
    except (binascii.Error, ValueError) as erro:
        raise ValueError("pdf_base64 não é base64 válido.") from erro
    if len(dados) > PDF_TAMANHO_MAXIMO_BYTES:
        raise ValueError("PDF acima do tamanho máximo permitido.")
    if not dados.startswith(b"%PDF-"):
        raise ValueError("O arquivo não tem a assinatura de um PDF.")
    return dados


TAMANHO_MAXIMO_BASE64 = 4 * ((PDF_TAMANHO_MAXIMO_BYTES + 2) // 3)
TEMPO_MAXIMO_EXTRACAO_SEGUNDOS = float(os.getenv("FA_EXTRACAO_TIMEOUT_S", "30"))


class PedidoExtracao(BaseModel):
    """PDF em base64 para extração dos campos; a análise só roda depois da confirmação."""

    model_config = ConfigDict(extra="forbid")

    pdf_base64: str = Field(min_length=1, max_length=TAMANHO_MAXIMO_BASE64)
    _dados: bytes = PrivateAttr()

    @model_validator(mode="after")
    def _pdf_valido(self) -> "PedidoExtracao":
        self._dados = _validar_pdf_base64(self.pdf_base64)
        return self


class RespostaExtracao(BaseModel):
    """Campos confirmáveis do PDF ou da foto. ``candidata`` preserva leituras incompletas."""

    fatura: Fatura | None = None
    candidata: FaturaCandidata | None = None
    erro: str | None = None
    motivo: str | None = None
    pendentes: list[str] = Field(default_factory=list)


class PedidoPergunta(BaseModel):
    """Pergunta regulatória, opcionalmente junto com a fatura já confirmada pelo usuário.

    Modos: ``pergunta`` isolada; ``fatura`` confirmada + ``pergunta``. PDFs devem passar antes
    por ``POST /extrair`` para confirmação do usuário.
    """

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    pergunta: str = Field(min_length=3, max_length=500)
    data_referencia: date = Field(default_factory=date.today)
    persona: Persona = Persona.MARCIA
    fatura: Fatura | None = None


class PassoRastro(BaseModel):
    agente: str
    acao: str
    detalhe: str
    duracao_s: float


class RespostaPerguntaAPI(BaseModel):
    """Resposta dos agentes: texto para a persona, citações, origem e rastro da colaboração.

    Os campos ``modo``, ``achados_motor``, ``campos_fatura`` e ``aviso`` são aditivos: clientes
    antigos que só leem os demais continuam funcionando.
    """

    resposta: str
    mensagem: str
    persona: Persona
    citacoes: list[Citacao]
    abstencao: bool
    origem: str
    motivo_abstencao: str
    rastro: list[PassoRastro]
    modo: Literal["texto", "fatura"] = "texto"
    achados_motor: list[Achado] = Field(default_factory=list)
    campos_fatura: dict[str, str] = Field(default_factory=dict)
    aviso: str | None = None
    _trechos_literais: tuple[str, ...] = PrivateAttr(default=())


def origens_permitidas() -> list[str]:
    """Inclui a origem pública configurada sem liberar origens arbitrárias."""
    locais = [] if AMBIENTE_PRODUCAO else ["http://localhost:3000", "http://127.0.0.1:3000"]
    publicas = []
    for valor in os.getenv("FA_CORS_ORIGINS", "").split(","):
        origem = valor.strip().rstrip("/")
        if not origem:
            continue
        partes = urlsplit(origem)
        if (
            partes.scheme != "https"
            or not partes.hostname
            or partes.username
            or partes.password
            or partes.path
            or partes.query
            or partes.fragment
        ):
            raise ValueError("FA_CORS_ORIGINS deve conter apenas origens HTTPS exatas")
        publicas.append(origem)
    return [*locais, *publicas]


@contextlib.asynccontextmanager
async def _ciclo_de_vida(_: FastAPI) -> AsyncIterator[None]:
    """Pré-aquece tabela tarifária e índice vetorial em produção para reduzir cold start."""
    if AMBIENTE_PRODUCAO:
        for nome, tarefa in (
            ("tarifas", carregar_tabela_tarifas_versionada),
            ("orquestrador", obter_orquestrador),
        ):
            try:
                await asyncio.to_thread(tarefa)
            except Exception as erro:
                _registrar_falha(f"aquecimento de {nome} indisponível", erro, logging.WARNING)
    yield


app = FastAPI(
    title="Fatura Aberta - API",
    version=__version__,
    docs_url=None if AMBIENTE_PRODUCAO else "/docs",
    redoc_url=None if AMBIENTE_PRODUCAO else "/redoc",
    openapi_url=None if AMBIENTE_PRODUCAO else "/openapi.json",
    lifespan=_ciclo_de_vida,
)
metricas = MetricasAnalise()


def _resposta_erro_interno(rid: str) -> JSONResponse:
    return JSONResponse(
        status_code=500,
        content={"detail": MSG_ERRO_INTERNO, "request_id": rid},
        headers={
            "Cache-Control": "no-store",
            "X-Request-ID": rid,
            "X-Content-Type-Options": "nosniff",
            "Referrer-Policy": "no-referrer",
        },
    )


@app.exception_handler(Exception)
async def _erro_fora_dos_middlewares(_: Request, __: Exception) -> JSONResponse:
    """Mantém a política de cache até em falhas no ingresso, fora do middleware comum."""
    return _resposta_erro_interno(str(uuid.uuid4()))


@app.middleware("http")
async def _com_request_id(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    """Põe o request-id no contexto, no log e no cabeçalho da resposta.

    É também a última barreira: um erro não previsto vira 500 com corpo e request-id, nunca 500
    vazio. Fica aqui, e não num ``exception_handler(Exception)``, porque esse roda fora do
    middleware e já não enxerga o request-id.
    """
    recebido = request.headers.get("x-request-id", "")
    rid = recebido if _REQUEST_ID_VALIDO.fullmatch(recebido) else str(uuid.uuid4())
    token = _REQUEST_ID.set(rid)
    observacao = ouvinte.set(_escrever_evento)
    inicio = perf_counter()
    try:
        try:
            resposta = await call_next(request)
        except Exception as erro:
            _registrar_falha("erro não tratado", erro)
            resposta = _resposta_erro_interno(rid)
        if request.method == "POST":
            duracao = perf_counter() - inicio
            metricas.registrar_rota(request.url.path, duracao)
            # A rota registrada pelo framework nunca inclui a query nem o caminho livre do usuário.
            registrar_evento(
                "requisicao",
                rota=getattr(request.scope.get("route"), "path", "desconhecida"),
                status_http=resposta.status_code,
                duracao_ms=round(duracao * 1000, 2),
            )
    finally:
        ouvinte.reset(observacao)
        _REQUEST_ID.reset(token)
    resposta.headers["X-Request-ID"] = rid
    if AMBIENTE_PRODUCAO:
        resposta.headers.setdefault("Strict-Transport-Security", "max-age=31536000")
        resposta.headers.setdefault("X-Content-Type-Options", "nosniff")
        resposta.headers.setdefault("Referrer-Policy", "no-referrer")
    return resposta


app.add_middleware(
    LimitesDeEntrada,
    bytes_por_rota={
        "/extrair": TAMANHO_MAXIMO_BASE64 + 1024,
        "/extrair-foto": TAMANHO_MAXIMO_FOTO_BASE64 + 1024,
        "/analisar": 256 * 1024,
        "/perguntar": 256 * 1024,
    },
    por_minuto=max(0, int(os.getenv("FA_RATE_POR_MINUTO", "120" if AMBIENTE_PRODUCAO else "0"))),
    simultaneas=max(1, int(os.getenv("FA_REQUISICOES_SIMULTANEAS", "8"))),
    tempo_corpo=float(os.getenv("FA_CORPO_TIMEOUT_S", "45")),
)
# O CORS cobre também as recusas na entrada e os erros internos.
app.add_middleware(
    CORSMiddleware,
    allow_origins=origens_permitidas(),
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["content-type", "x-request-id"],
    expose_headers=["x-request-id", "retry-after"],
)


@app.exception_handler(RequestValidationError)
async def _erro_de_validacao(_: Request, erro: RequestValidationError) -> JSONResponse:
    """422 sem o valor recebido: o padrão do FastAPI ecoa o corpo (inclui o PDF em base64)."""
    detalhes = [
        {
            "loc": ["body"] if item["type"] == "extra_forbidden" else item["loc"],
            "msg": item["msg"],
            "type": item["type"],
        }
        for item in erro.errors()
    ]
    return JSONResponse(status_code=422, content={"detail": detalhes})


@app.get("/saude")
def saude() -> dict[str, str]:
    resposta = {"status": "ok", "versao": __version__}
    revisao = os.getenv("RENDER_GIT_COMMIT", "")
    if re.fullmatch(r"[0-9a-f]{40}", revisao):
        resposta["revisao"] = revisao
    return resposta


def _capacidades() -> dict[str, bool]:
    from fa_extracao import criar_extrator

    try:
        tarifas = bool(carregar_tabela_tarifas_versionada().linhas)
    except Exception as erro:
        _registrar_falha("tabela tarifária indisponível", erro)
        tarifas = False
    try:
        # Revalida a fonte mesmo se o processo já tem um índice em memória. No perfil local,
        # verifica também a carga do índice, inclusive o acesso ao diretório de persistência.
        corpus = bool(carregar_corpus())
        embedder_remoto = os.getenv("FA_RAG_EMBEDDER", "").strip().lower().startswith("ollama:")
        if corpus and (provedor_llm_servico() == "openrouter" or not embedder_remoto):
            corpus = bool(obter_orquestrador().pesquisador.indice.documentos)
    except Exception as erro:
        _registrar_falha("corpus normativo indisponível", erro)
        corpus = False
    visao = tesseract_disponivel() if LEITOR_IMAGEM == "tesseract" else False
    if LEITOR_IMAGEM == "ollama":
        with contextlib.suppress(VlmIndisponivel, TypeError, AttributeError):
            visao = bool(criar_extrator().versao(timeout=2))
    return {
        "tarifas": tarifas,
        "corpus": corpus,
        "foto": visao,
        "pdf_digitalizado": OCR_PDF and visao and shutil.which("pdftoppm") is not None,
    }


@app.get("/ready")
def prontidao(response: Response) -> dict[str, str | dict[str, bool]]:
    capacidades = _capacidades()
    pronta = capacidades["tarifas"] and capacidades["corpus"]
    if VISAO_OBRIGATORIA:
        pronta = pronta and capacidades["foto"] and (not OCR_PDF or capacidades["pdf_digitalizado"])
    response.status_code = 200 if pronta else 503
    return {"status": "ok" if pronta else "indisponivel", "capacidades": capacidades}


def _autorizar_metricas(request: Request) -> None:
    """Restringe métricas em produção (fail-closed) ou quando FA_METRICAS_TOKEN está ativo."""
    token_esperado = os.getenv("FA_METRICAS_TOKEN", "").strip()
    if token_esperado:
        cabecalho = request.headers.get("authorization", "")
        prefixo = "bearer "
        recebido = (
            cabecalho[len(prefixo) :].strip() if cabecalho.lower().startswith(prefixo) else ""
        )
        if not recebido or not hmac.compare_digest(recebido, token_esperado):
            raise HTTPException(
                status_code=401,
                detail="Autenticação necessária para consultar métricas.",
                headers={"WWW-Authenticate": "Bearer", "Cache-Control": "no-store"},
            )
        return
    if AMBIENTE_PRODUCAO and os.getenv("FA_METRICAS_PUBLICAS", "0").strip() != "1":
        raise HTTPException(
            status_code=403,
            detail="Métricas operacionais restritas em produção.",
            headers={"Cache-Control": "no-store"},
        )


@app.get("/metricas")
def obter_metricas(request: Request, response: Response) -> dict[str, float | int]:
    """Expõe métricas operacionais sem registrar conteúdo de faturas."""
    _autorizar_metricas(request)
    response.headers["Cache-Control"] = "no-store"
    return metricas.resumo()


@app.get("/metricas/processamento")
def obter_metricas_de_processamento(request: Request, response: Response) -> dict[str, float | int]:
    _autorizar_metricas(request)
    response.headers["Cache-Control"] = "no-store"
    return metricas.processamento()


async def _executar_agentes(
    fatura: Fatura, executar: ExecutarAgentes
) -> tuple[list[Achado], str | None, StatusAgentes]:
    try:
        adicionais = await _com_vaga(lambda: executar(fatura), TEMPO_MAXIMO_AGENTES_SEGUNDOS)
        return adicionais, None, "concluido"
    except TimeoutError as erro:
        _registrar_falha("agentes excederam o tempo limite em /analisar", erro, logging.WARNING)
        return [], MSG_ANALISE_TEMPO_ESGOTADO, "tempo_esgotado"
    except Exception as erro:
        _registrar_falha("agentes indisponíveis em /analisar", erro)
        return [], MSG_ANALISE_INDISPONIVEL, "indisponivel"


@app.post("/analisar", response_model=RespostaAnalise)
async def analisar(fatura: Fatura, response: Response) -> RespostaAnalise:
    """Preserva o nível A quando agentes falham ou excedem o tempo máximo."""
    _validar_fatura_para_conferencia(fatura)
    inicio = perf_counter()
    response.headers["Cache-Control"] = "no-store"
    with metricas.medir_etapa("motor"):
        achados = analisar_nivel_a(fatura)
        nivel_b, aviso_b = _achados_b(fatura)
    if _fatura_hostil(fatura):
        # Campo textual com instrução de controle (vindo de PDF, foto ou digitação): os agentes
        # não rodam; os achados determinísticos (A e B) seguem disponíveis.
        metricas.registrar(perf_counter() - inicio)
        return RespostaAnalise(
            achados=[*achados, *nivel_b], aviso=MSG_ENTRADA_BLOQUEADA, agentes="nao_executado"
        )
    with metricas.medir_etapa("agentes"):
        adicionais, aviso, status = await _executar_agentes(
            fatura, lambda f: analisar_com_agentes(f, achados)
        )
    registrar_evento("analise_agentes", status=status, timeout=status == "tempo_esgotado")
    metricas.registrar(perf_counter() - inicio)
    return RespostaAnalise(
        achados=[*achados, *nivel_b, *adicionais], aviso=aviso or aviso_b, agentes=status
    )


MSG_TABELA_INDISPONIVEL = (
    "A conferência com a tabela tarifária não pôde ser feita agora; "
    "os achados A seguem disponíveis."
)


def _achados_b(fatura: Fatura) -> tuple[list[Achado], str | None]:
    """Nível B (TUSD+TE e bandeira). Falha ao ler a tabela vira aviso; o nível A não se perde."""
    try:
        return analisar_nivel_b_api(fatura), None
    except Exception as erro:
        _registrar_falha("tabela de nível B indisponível", erro)
        return [], MSG_TABELA_INDISPONIVEL


def _limpo(texto: str, *, trechos_literais: tuple[str, ...] = ()) -> str:
    """RF-15 de ponta a ponta: texto com termo vedado nunca sai pela API."""
    return (
        MSG_SAIDA_BLOQUEADA
        if verificar_linguagem(texto, trechos_literais=trechos_literais)
        else texto
    )


def _sanitizar_saida(r: RespostaPerguntaAPI) -> RespostaPerguntaAPI:
    """Aplica o verificador de linguagem em todos os campos textuais devolvidos ao cliente."""
    return r.model_copy(
        update={
            "resposta": _limpo(r.resposta, trechos_literais=r._trechos_literais),
            "mensagem": _limpo(r.mensagem, trechos_literais=r._trechos_literais),
            "aviso": None if r.aviso is None else _limpo(r.aviso),
            "motivo_abstencao": _limpo(r.motivo_abstencao),
            "achados_motor": [
                a.model_copy(update={"descricao": _limpo(a.descricao)}) for a in r.achados_motor
            ],
            "rastro": [p.model_copy(update={"detalhe": _limpo(p.detalhe)}) for p in r.rastro],
        }
    )


def _falha(
    pedido: PedidoPergunta,
    modo: Literal["texto", "fatura"],
    mensagem: str,
    origem: str,
    motivo: str,
    *,
    achados: list[Achado] | None = None,
    campos: dict[str, str] | None = None,
    rastro: list[PassoRastro] | None = None,
) -> RespostaPerguntaAPI:
    """Abstenção estruturada: mensagem clara, sem conclusão inventada."""
    return RespostaPerguntaAPI(
        resposta=mensagem,
        mensagem=mensagem,
        persona=pedido.persona,
        citacoes=[],
        abstencao=True,
        origem=origem,
        motivo_abstencao=motivo,
        rastro=rastro or [],
        modo=modo,
        achados_motor=achados or [],
        campos_fatura=campos or {},
        aviso=mensagem,
    )


class _FalhaExtracao(Exception):
    def __init__(
        self,
        mensagem: str,
        motivo: str,
        paginas_ocr: tuple[int, ...] = (),
        *,
        pagina_unica: bool = False,
    ) -> None:
        super().__init__(motivo)
        self.mensagem = mensagem
        self.motivo = motivo
        self.paginas_ocr = paginas_ocr
        self.pagina_unica = pagina_unica


def _extrair_fatura(dados: bytes) -> Fatura:
    """Bytes de PDF -> Fatura, com limites. Mensagens nunca repetem dados da fatura."""
    from io import BytesIO

    from pypdf import PdfReader
    from pypdf.errors import FileNotDecryptedError, PyPdfError

    # fa_extracao vem antes do primeiro PdfReader: o import silencia o log do pypdf, cujos avisos
    # repetem trechos crus do arquivo.
    from fa_extracao import ErroExtracao, contem_instrucao_controle, parse_texto
    from fa_extracao.layouts import LAYOUT_NEOENERGIA_B1, MES_REFERENCIA

    try:
        leitor = PdfReader(BytesIO(dados))
        # Não usa `is_encrypted`: ele também é verdadeiro em PDF que abre sem senha e só restringe
        # cópia ou impressão (senha de dono), e esse PDF é lido normalmente. Só recusa quando a
        # leitura das páginas exige a senha de usuário.
        try:
            paginas = len(leitor.pages)
        except FileNotDecryptedError:
            raise _FalhaExtracao(MSG_PDF_PROTEGIDO, "pdf_protegido") from None
        if paginas > PDF_PAGINAS_MAXIMAS:
            raise _FalhaExtracao(
                MSG_PDF_MUITAS_PAGINAS.format(limite=PDF_PAGINAS_MAXIMAS), "pdf_muitas_paginas"
            )
        textos = [pagina.extract_text() for pagina in leitor.pages]
        texto = "\n".join(textos)
        if contem_instrucao_controle(texto):
            raise _FalhaExtracao(MSG_ENTRADA_BLOQUEADA, "instrucao_controle")
        if not texto.strip():
            raise _FalhaExtracao(
                MSG_PDF_SEM_TEXTO,
                "pdf_sem_texto",
                tuple(range(1, paginas + 1)),
                pagina_unica=paginas == 1,
            )
        # Cabeçalhos independentes podem pertencer a contas diferentes (até no mesmo mês).
        if (
            sum(
                bool(MES_REFERENCIA.search(t) and LAYOUT_NEOENERGIA_B1.total.search(t))
                for t in textos
            )
            > 1
        ):
            raise _FalhaExtracao("Envie um PDF com uma única fatura.", "multiplas_faturas")
        try:
            return parse_texto(texto)
        except ForaDoEscopo as erro:
            raise _FalhaExtracao(MSG_EXTRACAO_FALHOU, "extracao_falhou") from erro
        except ErroExtracao as erro:
            # Um rodapé de scanner é texto válido, embora os campos existam só na imagem.
            imagens = (
                tuple(i for i, pagina in enumerate(leitor.pages, 1) if pagina.images)
                if OCR_PDF
                else ()
            )
            raise _FalhaExtracao(
                MSG_EXTRACAO_FALHOU, "extracao_falhou", imagens, pagina_unica=paginas == 1
            ) from erro
    except (
        PyPdfError,
        ValueError,
        KeyError,
        TypeError,
        IndexError,
        OSError,
        NotImplementedError,
    ) as erro:
        raise _FalhaExtracao(MSG_PDF_INVALIDO, "pdf_invalido") from erro


def _resposta_da_fatura(
    pedido: PedidoPergunta, fatura: Fatura, achados: list[Achado]
) -> RespostaPerguntaAPI:
    r = obter_orquestrador().responder_sobre_fatura(
        pedido.pergunta, fatura, achados_motor=achados, persona=pedido.persona
    )
    saida = RespostaPerguntaAPI(
        resposta=r.resposta.texto,
        mensagem=r.mensagem.texto,
        persona=r.mensagem.persona,
        citacoes=list(r.resposta.citacoes),
        abstencao=r.abstencao,
        origem=r.origem,
        motivo_abstencao=r.motivo_abstencao,
        rastro=[
            PassoRastro(agente=p.agente, acao=p.acao, detalhe=p.detalhe, duracao_s=p.duracao_s)
            for p in r.rastro
        ],
        modo="fatura",
        achados_motor=achados,
        campos_fatura=r.campos_usados,
    )
    saida._trechos_literais = r.trechos_literais
    return saida


@app.post("/extrair", response_model=RespostaExtracao)
async def extrair(pedido: PedidoExtracao, response: Response) -> RespostaExtracao:
    """Lê o PDF e devolve os campos para confirmação; não roda motor nem agentes."""
    response.headers["Cache-Control"] = "no-store"
    dados = pedido._dados
    with metricas.medir_etapa("extracao"):
        try:
            fatura = await _com_vaga_documento(
                lambda: asyncio.to_thread(_extrair_fatura, dados),
                TEMPO_MAXIMO_EXTRACAO_SEGUNDOS,
                _VAGAS_PDF,
            )
        except _FalhaExtracao as erro:
            if OCR_PDF and erro.paginas_ocr:
                return await _ler_por_visao(
                    dados, paginas=erro.paginas_ocr, pagina_unica=erro.pagina_unica
                )
            if erro.motivo == "pdf_muitas_paginas":
                response.status_code = 422
            return RespostaExtracao(erro=erro.mensagem, motivo=erro.motivo)
        except TimeoutError as erro:
            logger.warning("leitura do PDF excedeu o tempo limite")
            raise HTTPException(504, "A leitura do PDF não respondeu a tempo.") from erro
        return RespostaExtracao(fatura=fatura)


class PedidoFoto(BaseModel):
    """Foto da fatura em base64; a leitura devolve campos para confirmação, sem rodar a análise."""

    model_config = ConfigDict(extra="forbid")

    imagem_base64: str = Field(min_length=1, max_length=TAMANHO_MAXIMO_FOTO_BASE64)
    _dados: bytes = PrivateAttr()

    @model_validator(mode="after")
    def _base64_valido(self) -> "PedidoFoto":
        try:
            self._dados = base64.b64decode(self.imagem_base64, validate=True)
        except (binascii.Error, ValueError) as erro:
            raise ValueError("imagem_base64 não é base64 válido.") from erro
        return self


def _resposta_da_foto(dados: bytes, prazo: float) -> RespostaExtracao:
    """Foto -> candidata -> `Fatura` para o usuário conferir na tela. Não roda motor nem agentes."""
    from fa_extracao import (
        Confirmacao,
        ForaDoEscopo,
        campos_pendentes,
        confirmar,
        criar_extrator,
        extrair_candidata,
        validar_escopo_candidata,
    )

    extrator = (
        ExtratorTesseract(prazo)
        if LEITOR_IMAGEM == "tesseract"
        else criar_extrator(prazo_restante=prazo)
    )
    candidata = extrair_candidata(dados, extrator)
    try:
        validar_escopo_candidata(candidata)
        pendentes = campos_pendentes(candidata)
        if pendentes:
            return RespostaExtracao(
                candidata=candidata,
                erro=MSG_CAMPOS_PENDENTES,
                motivo="campos_pendentes",
                pendentes=pendentes,
            )
        # Só monta o contrato `Fatura`. Quem confirma é o usuário, na tela, antes de /analisar.
        fatura = confirmar(candidata, Confirmacao(confirmado=True))
    except ForaDoEscopo as erro:
        return RespostaExtracao(erro=str(erro), motivo="fora_do_escopo")
    except ErroExtracao:
        # Mensagem técnica do contrato fica fora da resposta: ela pode apontar valores lidos.
        return RespostaExtracao(
            candidata=candidata, erro=MSG_LEITURA_INCOMPLETA, motivo="leitura_incompleta"
        )
    return RespostaExtracao(fatura=fatura)


def _prazo_restante(limite: float) -> float:
    restante = limite - perf_counter()
    if restante <= 0:
        raise TimeoutError("A leitura da imagem excedeu o prazo.")
    return restante


def _ler_imagem(
    dados: bytes, paginas: tuple[int, ...], limite: float, *, pagina_unica: bool = False
) -> RespostaExtracao:
    if not paginas:
        try:
            max_pixels = MAX_PIXELS_TESSERACT if LEITOR_IMAGEM == "tesseract" else MAX_PIXELS
            validar_foto(dados, max_pixels=max_pixels)
        except ErroExtracao as erro:
            return RespostaExtracao(erro=str(erro), motivo="imagem_invalida")
        return _resposta_da_foto(dados, _prazo_restante(limite))

    parcial = None
    for numero in paginas:
        imagem = renderizar_pagina(dados, numero, min(_prazo_restante(limite), 30.0))
        try:
            pagina = _resposta_da_foto(imagem, _prazo_restante(limite))
        except SemCamposOCR:
            continue
        if pagina.fatura is not None or pagina.motivo == "fora_do_escopo":
            return pagina
        if parcial is None or (
            pagina.motivo == "campos_pendentes"
            and (
                parcial.motivo != "campos_pendentes"
                or len(pagina.pendentes) < len(parcial.pendentes)
            )
        ):
            parcial = pagina
    if parcial is None and pagina_unica and LEITOR_IMAGEM == "tesseract":
        imagem = renderizar_pagina(
            dados, 1, min(_prazo_restante(limite), 30.0), alta_resolucao=True
        )
        return _resposta_da_foto(imagem, _prazo_restante(limite))
    return parcial or RespostaExtracao(erro=MSG_EXTRACAO_FALHOU, motivo="extracao_falhou")


async def _ler_por_visao(
    dados: bytes, *, paginas: tuple[int, ...] = (), pagina_unica: bool = False
) -> RespostaExtracao:
    limite = perf_counter() + TEMPO_MAXIMO_FOTO_SEGUNDOS
    try:
        return await _com_vaga_documento(
            lambda: asyncio.to_thread(
                _ler_imagem, dados, paginas, limite, pagina_unica=pagina_unica
            ),
            TEMPO_MAXIMO_FOTO_SEGUNDOS,
            _VAGAS_FOTO,
        )
    except VlmIndisponivel as erro:
        logger.warning("leitor de imagens indisponível: %s", type(erro).__name__)
        if paginas:
            return RespostaExtracao(erro=MSG_LEITOR_INDISPONIVEL, motivo="leitor_indisponivel")
        raise HTTPException(503, MSG_LEITOR_INDISPONIVEL) from erro
    except ErroExtracao as erro:
        logger.warning("imagem não lida: %s", type(erro).__name__)
        if paginas:
            return RespostaExtracao(erro=MSG_EXTRACAO_FALHOU, motivo="extracao_falhou")
        return RespostaExtracao(erro=MSG_FOTO_NAO_LIDA, motivo="foto_nao_lida")
    except TimeoutError as erro:
        logger.warning("leitura da imagem excedeu o tempo limite")
        raise HTTPException(
            504, "A leitura não respondeu a tempo. Envie outro arquivo ou digite os dados."
        ) from erro


@app.post("/extrair-foto", response_model=RespostaExtracao)
async def extrair_foto(pedido: PedidoFoto, response: Response) -> RespostaExtracao:
    """Lê a foto com o leitor local e devolve os campos para confirmação.

    Erros de formato e de leitura voltam com ``motivo``. Leitor indisponível vira 503 e tempo
    esgotado vira 504; em nenhum caso a resposta traz a imagem, o texto lido ou um traceback.
    """
    response.headers["Cache-Control"] = "no-store"
    with metricas.medir_etapa("extracao"):
        return await _ler_por_visao(pedido._dados)


def _fatura_hostil(fatura: Fatura) -> bool:
    from fa_extracao import contem_instrucao_controle

    textos = [fatura.distribuidora, fatura.bandeira or "", *(i.descricao for i in fatura.itens)]
    return any(contem_instrucao_controle(t) for t in textos)


@app.post("/perguntar", response_model=RespostaPerguntaAPI)
async def perguntar(pedido: PedidoPergunta, response: Response) -> RespostaPerguntaAPI:
    """Pergunta regulatória respondida pelos 4 agentes, opcionalmente com fatura confirmada."""
    if pedido.fatura is not None:
        _validar_fatura_para_conferencia(pedido.fatura)
    response.headers["Cache-Control"] = "no-store"
    resultado = await _processar_pergunta(pedido)
    registrar_evento(
        "resposta",
        modo=resultado.modo,
        origem=resultado.origem,
        abstencao=resultado.abstencao,
        citacoes=len(resultado.citacoes),
    )
    return resultado


def _validar_fatura_para_conferencia(fatura: Fatura) -> None:
    if len(fatura.itens) > ITENS_MAXIMOS_FATURA:
        raise HTTPException(
            status_code=422,
            detail=f"A fatura excede o limite de {ITENS_MAXIMOS_FATURA} itens.",
        )

    if (
        not distribuidora_brasilia(fatura.distribuidora)
        or fatura.grupo_tarifario.strip().upper() != "B1"
    ):
        raise HTTPException(
            status_code=422,
            detail="Esta conferência atende às faturas da Neoenergia Brasília do grupo B1.",
        )


async def _processar_pergunta(pedido: PedidoPergunta) -> RespostaPerguntaAPI:
    from fa_extracao import contem_instrucao_controle

    pergunta_hostil = contem_instrucao_controle(pedido.pergunta)
    if pedido.fatura is None:
        if pergunta_hostil:
            return _falha(
                pedido, "texto", MSG_ENTRADA_BLOQUEADA, "entrada_bloqueada", "instrucao_controle"
            )
        return _sanitizar_saida(await _perguntar_texto(pedido))

    fatura = pedido.fatura
    with metricas.medir_etapa("motor"):
        achados = analisar_nivel_a(fatura)
        nivel_b, aviso_b = _achados_b(fatura)
    if pergunta_hostil or _fatura_hostil(fatura):
        return _sanitizar_saida(
            _falha(
                pedido,
                "fatura",
                MSG_ENTRADA_BLOQUEADA,
                "entrada_bloqueada",
                "instrucao_controle",
                achados=[*achados, *nivel_b],
            )
        )
    try:
        with metricas.medir_etapa("agentes"):
            r = await _com_vaga(
                lambda: asyncio.to_thread(
                    _resposta_da_fatura, pedido, fatura, [*achados, *nivel_b]
                ),
                TEMPO_MAXIMO_AGENTES_SEGUNDOS,
            )
    except Exception as erro:
        mensagem, origem = _classificar_falha("/perguntar com fatura", erro)
        passo = PassoRastro(
            agente="Motor",
            acao="analisar_nivel_a",
            detalhe=f"{len(achados)} achado(s) preservado(s)",
            duracao_s=0.0,
        )
        return _sanitizar_saida(
            _falha(
                pedido,
                "fatura",
                mensagem,
                origem,
                origem,
                achados=[*achados, *nivel_b],
                rastro=[passo],
            )
        )
    if aviso_b:
        r = r.model_copy(update={"aviso": aviso_b})
    return _sanitizar_saida(r)


def _classificar_falha(contexto: str, erro: Exception) -> tuple[str, str]:
    """Mesma regra nos dois modos do /perguntar: tempo esgotado ou agentes indisponíveis."""
    if isinstance(erro, TimeoutError):
        _registrar_falha(f"agentes excederam o tempo limite em {contexto}", erro, logging.WARNING)
        return MSG_AGENTES_TEMPO_ESGOTADO, "agentes_tempo_esgotado"
    if isinstance(erro, ErroPersistenciaIndice):
        _registrar_falha("armazenamento do índice vetorial indisponível", erro)
        return (
            "A consulta às normas está indisponível. Tente novamente em instantes.",
            "indice_indisponivel",
        )
    if isinstance(erro, OllamaIndisponivel):
        _registrar_falha("modelo local indisponível", erro)
        return (
            "O modelo local está indisponível para explicar a norma. Tente novamente em instantes.",
            "llm_indisponivel",
        )
    _registrar_falha(f"agentes indisponíveis em {contexto}", erro)
    return MSG_AGENTES_INDISPONIVEIS, "agentes_indisponiveis"


async def _perguntar_texto(pedido: PedidoPergunta) -> RespostaPerguntaAPI:
    def responder() -> RespostaPergunta:
        return obter_orquestrador().responder_pergunta(
            pedido.pergunta, data_referencia=pedido.data_referencia, persona=pedido.persona
        )

    try:
        with metricas.medir_etapa("agentes"):
            r = await _com_vaga(lambda: asyncio.to_thread(responder), TEMPO_MAXIMO_AGENTES_SEGUNDOS)
    except Exception as erro:
        mensagem, origem = _classificar_falha("/perguntar", erro)
        return _falha(pedido, "texto", mensagem, origem, origem)
    saida = RespostaPerguntaAPI(
        resposta=r.resposta.texto,
        mensagem=r.mensagem.texto,
        persona=r.mensagem.persona,
        citacoes=list(r.resposta.citacoes),
        abstencao=r.abstencao,
        origem=r.origem,
        motivo_abstencao=r.motivo_abstencao,
        rastro=[
            PassoRastro(agente=p.agente, acao=p.acao, detalhe=p.detalhe, duracao_s=p.duracao_s)
            for p in r.rastro
        ],
    )
    saida._trechos_literais = r.trechos_literais
    return saida
