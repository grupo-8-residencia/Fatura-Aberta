"""O contrato Python deve continuar compatível com os campos lidos pela interface (#182)."""

import json
import re
from pathlib import Path
from typing import Any

import pytest

from fa_contratos import Achado, Fatura

API_TS = Path(__file__).resolve().parents[1] / "apps/web/app/lib/api.ts"
# Os objetos deste contrato podem ter campos de objeto inline (FaturaApi.itens).
OBJETO = r"\{(?:[^{}]|\{[^{}]*\})*\}"
CAMPO = re.compile(rf"\s*(\w+)\??\s*:\s*({OBJETO}\s*\[\s*\]|[^;{{}}]+?)\s*(?:;|$)")


def _declaracao(nome: str, texto: str) -> str:
    tipo = re.search(rf"\bexport\s+type\s+{re.escape(nome)}\s*=\s*({OBJETO}|[^;{{}}]+)\s*;", texto)
    assert tipo, f"Declaração de {nome} ausente ou não reconhecida em api.ts"
    return tipo[1].strip()


def _campos_ts(objeto: str) -> dict[str, str]:
    corpo = objeto[1:-1].strip()
    campos: dict[str, str] = {}
    while corpo:
        campo = CAMPO.match(corpo)
        assert campo, f"Campo TypeScript não reconhecido: {corpo}"
        campos[campo[1]] = campo[2].strip()
        corpo = corpo[campo.end() :].strip()
    assert campos, "Objeto TypeScript sem campos para conferir"
    return campos


def _conferir_tipo(
    tipo: str, esquema: dict[str, Any], defs: dict[str, Any], texto: str, caminho: str
) -> None:
    if "$ref" in esquema:
        esquema = defs[esquema["$ref"].split("/")[-1]]

    if re.fullmatch(r"[A-Z]\w*", tipo):
        tipo = _declaracao(tipo, texto)

    if tipo.startswith("{") and tipo.endswith("}"):
        assert esquema.get("type") == "object", f"Tipo de {caminho} mudou"
        for campo, tipo_campo in _campos_ts(tipo).items():
            assert campo in esquema["properties"], f"Campo usado pela UI sumiu: {caminho}.{campo}"
            _conferir_tipo(
                tipo_campo, esquema["properties"][campo], defs, texto, f"{caminho}.{campo}"
            )
        return

    if re.search(r"\[\s*\]$", tipo):
        assert esquema.get("type") == "array", f"Tipo de {caminho} mudou"
        elemento = tipo[: tipo.rindex("[")].strip()
        _conferir_tipo(elemento, esquema["items"], defs, texto, f"{caminho}[]")
        return

    if '"' in tipo:
        valores_ts = {json.loads(p) for p in re.split(r"\s*\|\s*", tipo) if p}
        assert valores_ts == set(esquema.get("enum", [])), f"Valores de {caminho} mudaram"
        return

    partes = [parte.strip() for parte in tipo.split("|")]
    if "null" in partes and len(partes) == 2:
        alternativas = esquema.get("anyOf", [])
        assert len(alternativas) == 2 and {"type": "null"} in alternativas, (
            f"Nulabilidade de {caminho} mudou"
        )
        concreto = next(parte for parte in alternativas if parte != {"type": "null"})
        nome = next(parte for parte in partes if parte != "null")
        _conferir_tipo(nome, concreto, defs, texto, caminho)
        return

    assert tipo == esquema.get("type"), f"Tipo de {caminho} mudou: UI={tipo}, API={esquema}"


def _conferir(nome: str, esquema: dict[str, Any]) -> None:
    # Comentários e quebras de linha não alteram o contrato dos objetos.
    texto = re.sub(r"/\*.*?\*/", "", API_TS.read_text(encoding="utf-8"), flags=re.DOTALL)
    _conferir_tipo(nome, esquema, esquema.get("$defs", {}), texto, nome)


def test_fatura_e_achado_preservam_campos_e_tipos_usados_pela_ui() -> None:
    _conferir("FaturaApi", Fatura.model_json_schema(mode="serialization"))
    _conferir("Achado", Achado.model_json_schema(mode="serialization"))


def test_renomear_campo_de_achado_faz_contrato_falhar() -> None:
    esquema = Achado.model_json_schema(mode="serialization")
    esquema["properties"]["item_renomeado"] = esquema["properties"].pop("item")
    with pytest.raises(AssertionError, match=r"sumiu: Achado\.item"):
        _conferir("Achado", esquema)


def test_campo_em_varias_linhas_continua_sendo_verificado() -> None:
    texto = "export type Exemplo = {\n item?:\n string | null;\n};"
    esquema = {"type": "object", "properties": {}}
    with pytest.raises(AssertionError, match=r"sumiu: Exemplo\.item"):
        _conferir_tipo("Exemplo", esquema, {}, texto, "Exemplo")


def test_mudar_elemento_de_lista_faz_contrato_falhar() -> None:
    esquema = Achado.model_json_schema(mode="serialization")
    esquema["properties"]["citacoes"]["items"] = {"type": "string"}
    with pytest.raises(AssertionError, match=r"Tipo de Achado\.citacoes\[\] mudou"):
        _conferir("Achado", esquema)


def test_remover_unidade_enviada_em_montar_fatura_faz_contrato_falhar() -> None:
    esquema = Fatura.model_json_schema(mode="serialization")
    del esquema["$defs"]["ItemFatura"]["properties"]["unidade"]
    with pytest.raises(AssertionError, match=r"sumiu: FaturaApi\.itens\[\]\.unidade"):
        _conferir("FaturaApi", esquema)


def test_mudar_valores_de_nivel_faz_contrato_falhar() -> None:
    esquema = Achado.model_json_schema(mode="serialization")
    esquema["$defs"]["Nivel"]["enum"].append("D")
    with pytest.raises(AssertionError, match=r"Valores de Achado\.nivel mudaram"):
        _conferir("Achado", esquema)
