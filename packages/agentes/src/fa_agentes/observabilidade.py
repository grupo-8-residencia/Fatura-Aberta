"""Eventos operacionais opcionais, propagados às threads da requisição atual."""

from collections.abc import Callable, Mapping
from contextvars import ContextVar

Ouvinte = Callable[[str, Mapping[str, object]], None]
ouvinte: ContextVar[Ouvinte | None] = ContextVar("ouvinte_fluxo", default=None)


def registrar_evento(evento: str, **campos: object) -> None:
    """Os chamadores fornecem apenas metadados técnicos e IDs públicos do corpus."""
    emitir = ouvinte.get()
    if emitir is not None:
        emitir(evento, campos)
