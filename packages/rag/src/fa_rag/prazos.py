"""Limite de relógio para HTTP síncrono iniciado por um worker da API."""

import asyncio
from collections.abc import Iterator
from concurrent.futures import CancelledError
from contextlib import contextmanager
from contextvars import ContextVar
from email.message import Message
from threading import Event
from time import monotonic
from urllib import error, request

import httpx2


class _Prazo:
    def __init__(self, duracao: float) -> None:
        self.loop = asyncio.get_running_loop()
        self.fim = monotonic() + duracao
        self.encerrado = Event()
        self.chamadas: set[asyncio.Task[bytes]] = set()

    def restante(self) -> float:
        return 0.0 if self.encerrado.is_set() else self.fim - monotonic()

    def encerrar(self) -> None:
        self.encerrado.set()
        for chamada in self.chamadas:
            chamada.cancel()

    async def abrir(self, req: request.Request, fim: float, limite_bytes: int | None) -> bytes:
        tarefa = asyncio.current_task()
        assert tarefa is not None
        self.chamadas.add(tarefa)
        try:
            restante = min(self.restante(), fim - monotonic())
            if restante <= 0:
                raise TimeoutError("Prazo da chamada HTTP esgotado.")
            corpo = req.data
            assert corpo is None or isinstance(corpo, bytes)
            async with (
                asyncio.timeout(restante),
                httpx2.AsyncClient(timeout=None) as cliente,
                cliente.stream(
                    req.get_method(), req.full_url, content=corpo, headers=req.header_items()
                ) as resposta,
            ):
                if not resposta.is_success:
                    raise error.HTTPError(
                        req.full_url, resposta.status_code, resposta.reason_phrase, Message(), None
                    )
                if limite_bytes is None:
                    return await resposta.aread()
                return await anext(resposta.aiter_bytes(chunk_size=limite_bytes), b"")
        except httpx2.RequestError as exc:
            raise error.URLError("Falha de transporte HTTP.") from exc
        finally:
            self.chamadas.discard(tarefa)


_prazo: ContextVar[_Prazo | None] = ContextVar("prazo_agentes", default=None)


@contextmanager
def prazo_agentes(duracao: float) -> Iterator[None]:
    """Vincula as chamadas HTTP dos workers ao ciclo de vida da análise."""
    prazo = _Prazo(duracao)
    token = _prazo.set(prazo)
    try:
        yield
    finally:
        prazo.encerrar()
        _prazo.reset(token)


def em_execucao_agentes() -> bool:
    return _prazo.get() is not None


def verificar_prazo_agentes() -> None:
    prazo = _prazo.get()
    if prazo is not None and prazo.restante() <= 0:
        raise TimeoutError("Prazo da análise esgotado.")


def abrir_http(req: request.Request, timeout: float, *, limite_bytes: int | None = None) -> bytes:
    """No worker, faz o HTTP na task cancelável da API. Fora dela, usa urllib."""
    prazo = _prazo.get()
    if prazo is None:
        with request.urlopen(req, timeout=timeout) as resposta:  # noqa: S310
            dados: bytes = resposta.read() if limite_bytes is None else resposta.read(limite_bytes)
        return dados
    verificar_prazo_agentes()
    chamada = prazo.abrir(req, monotonic() + timeout, limite_bytes)
    try:
        futuro = asyncio.run_coroutine_threadsafe(chamada, prazo.loop)
    except RuntimeError:
        chamada.close()
        raise
    try:
        return futuro.result()
    except CancelledError as exc:
        raise TimeoutError("Chamada HTTP cancelada ao encerrar a análise.") from exc


def prazo_llm(timeout: float) -> float | None:
    """Reserva até 1 s (10% do saldo) para concluir a resposta extrativa após timeout."""
    prazo = _prazo.get()
    if prazo is None:
        return None
    verificar_prazo_agentes()
    agora = monotonic()
    restante = prazo.fim - agora
    return agora + min(timeout, restante - min(1.0, restante * 0.1))
