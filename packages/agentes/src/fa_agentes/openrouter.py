"""Resumo opcional de normas públicas com o roteador de modelos gratuitos."""

from __future__ import annotations

import json
import time
from collections import OrderedDict
from collections.abc import Sequence
from http import client
from threading import Lock
from typing import Any
from urllib import error, request

from fa_rag import DocumentoNormativo
from fa_rag.prazos import abrir_http, em_execucao_agentes, prazo_llm

_URL = "https://openrouter.ai/api/v1/chat/completions"
MODELO_OPENROUTER_PADRAO = "openrouter/free"
_TEMPO_LIMITE_S = 9
_SISTEMA = (
    "Resuma o dispositivo abaixo em português claro, em uma frase de até 360 caracteres. "
    "Reutilize as expressões do texto fornecido para preservar condições e exceções. "
    "Não aplique a regra a um caso concreto nem oriente providências. "
    "Se o trecho não bastar, devolva um resumo vazio."
)
_FORMATO = {
    "type": "json_schema",
    "json_schema": {
        "name": "resumo_normativo",
        "strict": True,
        "schema": {
            "type": "object",
            "properties": {"resumo": {"type": "string"}},
            "required": ["resumo"],
            "additionalProperties": False,
        },
    },
}


class _SemRedirecionamento(request.HTTPRedirectHandler):
    def redirect_request(
        self, req: request.Request, fp: Any, code: int, msg: str, headers: Any, newurl: str
    ) -> None:
        return None


def _pedir_resumo(chave: str, trecho_publico: str, modelo: str) -> str:
    corpo = {
        "model": modelo,
        "messages": [
            {"role": "system", "content": _SISTEMA},
            {"role": "user", "content": trecho_publico},
        ],
        # O limite inclui o raciocínio interno e precisa reservar espaço para o JSON da resposta.
        "max_tokens": 768,
        "reasoning": {"effort": "low", "exclude": True},
        "temperature": 0,
        "response_format": _FORMATO,
        "provider": {
            "data_collection": "deny",
            "require_parameters": True,
            "max_price": {"prompt": 0, "completion": 0, "request": 0, "image": 0},
        },
    }
    req = request.Request(
        _URL,
        method="POST",
        headers={"Content-Type": "application/json"},
        data=json.dumps(corpo, ensure_ascii=False).encode("utf-8"),
    )
    req.add_unredirected_header("Authorization", f"Bearer {chave}")
    prazo = prazo_llm(_TEMPO_LIMITE_S)
    if prazo is not None:
        dados = abrir_http(req, timeout=prazo - time.monotonic(), limite_bytes=16_384)
    else:
        abridor = request.build_opener(_SemRedirecionamento())
        with abridor.open(req, timeout=_TEMPO_LIMITE_S) as resposta:
            dados = resposta.read(16_384)
    envelope = json.loads(dados)
    escolha = envelope["choices"][0]
    if isinstance(escolha, dict) and escolha.get("finish_reason") == "length":
        return ""
    conteudo = escolha["message"]["content"]
    if not isinstance(conteudo, str):
        return ""
    resumo = json.loads(conteudo)["resumo"]
    return resumo.strip() if isinstance(resumo, str) and len(resumo) <= 360 else ""


class RedatorCorpusOpenRouter:
    """Recebe o ID de um trecho e só envia texto do corpus fornecido na inicialização."""

    def __init__(
        self,
        chave: str,
        corpus_publico: Sequence[DocumentoNormativo],
        *,
        modelo: str = MODELO_OPENROUTER_PADRAO,
    ) -> None:
        self._chave = chave
        self.modelo = modelo
        self._trechos = {d.id: " ".join(d.texto.split()) for d in corpus_publico}
        self._cache: OrderedDict[str, str] = OrderedDict()
        self._vaga = Lock()
        self._pausado_ate = 0.0

    def resumir(self, id_dispositivo: str) -> str:
        trecho = self._trechos.get(id_dispositivo, "")
        if not trecho or len(trecho) > 2_000 or not self._vaga.acquire(blocking=False):
            return ""
        try:
            if id_dispositivo in self._cache:
                self._cache.move_to_end(id_dispositivo)
                return self._cache[id_dispositivo]
            if time.monotonic() < self._pausado_ate:
                return ""
            try:
                resumo = _pedir_resumo(self._chave, trecho, self.modelo)
            except error.HTTPError as exc:
                exc.close()
                pausa = 900 if exc.code == 429 else 60
                self._pausado_ate = time.monotonic() + pausa
                return ""
            except (
                OSError,
                client.HTTPException,
                ValueError,
                LookupError,
                TypeError,
                RecursionError,
            ) as exc:
                self._pausado_ate = time.monotonic() + 60
                if isinstance(exc, TimeoutError) and em_execucao_agentes():
                    raise
                return ""
            self._cache[id_dispositivo] = resumo
            if len(self._cache) > 64:
                self._cache.popitem(last=False)
            return resumo
        finally:
            self._vaga.release()
