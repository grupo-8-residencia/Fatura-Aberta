"""Limita custo da entrada antes da validação JSON e aplica política de cache."""

import asyncio
from collections import OrderedDict
from time import monotonic

from starlette.datastructures import Headers, MutableHeaders
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send


class LimitesDeEntrada:
    def __init__(
        self,
        app: ASGIApp,
        *,
        bytes_por_rota: dict[str, int],
        simultaneas: int,
        por_minuto: int,
        tempo_corpo: float,
    ) -> None:
        self.app = app
        self.bytes_por_rota = bytes_por_rota
        self.simultaneas = simultaneas
        self.por_minuto = por_minuto
        self.tempo_corpo = tempo_corpo
        self.em_andamento = 0
        self.clientes: OrderedDict[str, tuple[float, int]] = OrderedDict()

    def _permite(self, cliente: str) -> bool:
        if not self.por_minuto:
            return True
        agora = monotonic()
        while self.clientes and agora - next(iter(self.clientes.values()))[0] >= 60:
            self.clientes.popitem(last=False)
        if cliente not in self.clientes and len(self.clientes) >= 4096:
            return False
        inicio, total = self.clientes.get(cliente, (agora, 0))
        if total >= self.por_minuto:
            return False
        self.clientes[cliente] = (inicio, total + 1)
        return True

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        async def cabecalhos(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                headers["Cache-Control"] = "no-store"
                headers["X-Content-Type-Options"] = "nosniff"
                headers["Referrer-Policy"] = "no-referrer"
            await send(message)

        async def rejeitar(status: int, detalhe: str, espera: str | None = None) -> None:
            headers = {"Retry-After": espera} if espera else None
            resposta = JSONResponse({"detail": detalhe}, status_code=status, headers=headers)
            await resposta(scope, receive, cabecalhos)

        limite = self.bytes_por_rota.get(scope["path"]) if scope["method"] == "POST" else None
        if limite is None:
            await self.app(scope, receive, cabecalhos)
            return
        tamanho = Headers(scope=scope).get("content-length")
        if tamanho and (not tamanho.isascii() or not tamanho.isdecimal() or len(tamanho) > 12):
            await rejeitar(400, "O tamanho informado para o conteúdo é inválido.")
            return
        if tamanho and int(tamanho) > limite:
            await rejeitar(413, "O arquivo ou os dados enviados excedem o limite aceito.")
            return
        cliente = scope.get("client")
        if not self._permite(cliente[0] if cliente else "local"):
            await rejeitar(429, "Muitas solicitações. Aguarde um minuto para tentar de novo.", "60")
            return
        if self.em_andamento >= self.simultaneas:
            await rejeitar(503, "O serviço está ocupado. Tente novamente em instantes.", "5")
            return
        self.em_andamento += 1
        try:
            partes: list[bytes] = []
            total = 0
            try:
                async with asyncio.timeout(self.tempo_corpo):
                    while True:
                        mensagem = await receive()
                        if mensagem["type"] == "http.disconnect":
                            return
                        trecho: bytes = mensagem.get("body", b"")
                        total += len(trecho)
                        if total > limite:
                            await rejeitar(413, "O arquivo ou os dados excedem o limite aceito.")
                            return
                        if trecho:
                            partes.append(trecho)
                        if not mensagem.get("more_body", False):
                            break
            except TimeoutError:
                await rejeitar(
                    408, "O envio demorou demais. Verifique a conexão e tente novamente."
                )
                return

            async def corpo_validado() -> Message:
                if partes:
                    corpo = b"".join(partes)
                    partes.clear()
                    return {"type": "http.request", "body": corpo, "more_body": False}
                return await receive()

            # Mesmo um corpo vazio deve ser entregue uma vez ao FastAPI antes de ler disconnect.
            if not partes:
                partes.append(b"")
            await self.app(scope, corpo_validado, cabecalhos)
        finally:
            self.em_andamento -= 1
