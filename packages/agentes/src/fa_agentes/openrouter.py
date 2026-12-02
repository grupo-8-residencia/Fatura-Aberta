"""Resumo opcional de normas públicas com o roteador de modelos gratuitos."""

from __future__ import annotations

import json
import logging
import time
from collections import OrderedDict
from collections.abc import Sequence
from http import client
from threading import Lock
from typing import Any
from urllib import error, request

from fa_rag import DocumentoNormativo

_URL = "https://openrouter.ai/api/v1/chat/completions"
_MODELO = "openrouter/free"
_LOG = logging.getLogger("uvicorn.error")
_MODELOS_PUBLICOS = frozenset(
    {
        _MODELO,
        "google/gemma-4-26b-a4b-it:free",
        "google/gemma-4-31b-it:free",
        "liquid/lfm-3-1.7b:free",
        "nvidia/nemotron-3-nano-30b-a3b:free",
        "nvidia/nemotron-3.5-lightning:free",
    }
)
_CATEGORIAS_HTTP = {
    400: "solicitacao_invalida",
    401: "autenticacao",
    402: "credito",
    403: "acesso_bloqueado",
    404: "rota_indisponivel",
    408: "tempo_esgotado",
    422: "solicitacao_invalida",
    429: "limite_de_uso",
}
_SISTEMA = (
    "Resuma o dispositivo abaixo em português claro, em uma frase de até 360 caracteres. "
    "Use só o texto fornecido. Preserve condições e exceções. Não aplique a regra a um "
    "caso concreto nem oriente providências. Se o trecho não bastar, devolva um resumo vazio."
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


def _categoria_http(erro: error.HTTPError) -> str:
    categoria = _CATEGORIAS_HTTP.get(
        erro.code, "erro_provedor" if erro.code >= 500 else "erro_http"
    )
    if erro.code not in (400, 403, 404, 422):
        return categoria
    try:
        mensagem = json.loads(erro.read(4_096))["error"]["message"]
    except (OSError, client.HTTPException, ValueError, LookupError, TypeError, RecursionError):
        return categoria
    if not isinstance(mensagem, str):
        return categoria
    texto = mensagem.lower()
    if any(termo in texto for termo in ("data policy", "data collection", "data_collection")):
        return "politica_de_dados"
    if any(termo in texto for termo in ("response_format", "json_schema", "structured output")):
        return "formato_estruturado"
    if any(termo in texto for termo in ("max_price", "maximum price")):
        return "preco_maximo"
    return categoria


def _numero_uso(valor: Any) -> int | float | None:
    if (
        isinstance(valor, (int, float))
        and not isinstance(valor, bool)
        and 0 <= valor < 1_000_000_000
    ):
        return valor
    return None


def _registrar_tentativa(status: int | None, categoria: str, envelope: Any) -> None:
    dados = envelope if isinstance(envelope, dict) else {}
    modelo = dados.get("model")
    nome = (
        modelo.lower() if isinstance(modelo, str) and modelo.lower() in _MODELOS_PUBLICOS else "-"
    )
    uso = dados.get("usage")
    if not isinstance(uso, dict):
        uso = {}
    _LOG.log(
        logging.INFO if categoria == "rascunho_recebido" else logging.WARNING,
        "OpenRouter status=%s categoria=%s modelo_solicitado=%s modelo=%s "
        "custo_usd=%s tokens_entrada=%s tokens_saida=%s",
        status or "-", categoria, _MODELO, nome, _numero_uso(uso.get("cost")),
        _numero_uso(uso.get("prompt_tokens")), _numero_uso(uso.get("completion_tokens")),
    )  # fmt: skip


def _pedir_resumo(chave: str, trecho_publico: str) -> str:
    corpo = {
        "model": _MODELO,
        "messages": [
            {"role": "system", "content": _SISTEMA},
            {"role": "user", "content": trecho_publico},
        ],
        "max_tokens": 220,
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
    status = None
    categoria = "erro_transporte"
    envelope = None
    try:
        with request.build_opener(_SemRedirecionamento()).open(req, timeout=5) as resposta:
            status = resposta.status
            bruto = resposta.read(16_384)
        categoria = "schema_invalido"
        envelope = json.loads(bruto)
        conteudo = envelope["choices"][0]["message"]["content"]
        if not isinstance(conteudo, str):
            return ""
        resumo = json.loads(conteudo)["resumo"]
        if not isinstance(resumo, str) or len(resumo) > 360:
            return ""
        categoria = "rascunho_recebido" if resumo.strip() else "rascunho_vazio"
        return resumo.strip()
    except error.HTTPError as exc:
        status, categoria = exc.code, _categoria_http(exc)
        raise
    except TimeoutError:
        categoria = "tempo_esgotado"
        raise
    finally:
        _registrar_tentativa(status, categoria, envelope)


class RedatorCorpusOpenRouter:
    """Recebe o ID de um trecho e só envia texto do corpus fornecido na inicialização."""

    def __init__(self, chave: str, corpus_publico: Sequence[DocumentoNormativo]) -> None:
        self._chave = chave
        self._trechos = {d.id: " ".join(d.texto.split()) for d in corpus_publico}
        self._cache: OrderedDict[str, str] = OrderedDict()
        self._vaga = Lock()
        self._pausado_ate = 0.0
        _LOG.info("OpenRouter perfil_ativo modelo_solicitado=%s", _MODELO)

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
                resumo = _pedir_resumo(self._chave, trecho)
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
            ):
                self._pausado_ate = time.monotonic() + 60
                return ""
            self._cache[id_dispositivo] = resumo
            if len(self._cache) > 64:
                self._cache.popitem(last=False)
            return resumo
        finally:
            self._vaga.release()
