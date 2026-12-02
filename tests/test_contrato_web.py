"""O contrato Python deve continuar compatível com os campos lidos pela interface (#182)."""

import re
from pathlib import Path
from typing import Any

import pytest

from fa_contratos import Achado, Fatura

API_TS = Path(__file__).resolve().parents[1] / "apps/web/app/lib/api.ts"
CAMPO = re.compile(r"^\s*(\w+)(\?)?:\s*(.+);$", re.MULTILINE)


def _campos_ts(nome: str) -> dict[str, str]:
    texto = API_TS.read_text(encoding="utf-8")
    bloco = re.search(rf"export type {nome} = \{{\n(.*?)^\}};", texto, re.MULTILINE | re.DOTALL)
    assert bloco, f"tipo {nome} não encontrado em api.ts"
    return {campo: tipo.strip() for campo, _, tipo in CAMPO.findall(bloco.group(1))}


def _campos_item_ts() -> dict[str, str]:
    texto = API_TS.read_text(encoding="utf-8")
    item = re.search(r"^  itens: \{ (.+) \}\[\];$", texto, re.MULTILINE)
    assert item, "tipo dos itens de FaturaApi não encontrado"
    return {
        campo: tipo.strip()
        for campo, _, tipo in re.findall(r"(\w+)(\?)?:\s*([^;]+)(?:;|$)", item.group(1))
    }


def _tipos_json(propriedade: dict[str, Any], definicoes: dict[str, Any]) -> set[str]:
    """Resolve tipos, referências e uniões do JSON Schema de serialização."""
    if "anyOf" in propriedade:
        return set().union(*(_tipos_json(parte, definicoes) for parte in propriedade["anyOf"]))
    if "$ref" in propriedade:
        nome = propriedade["$ref"].split("/")[-1]
        return _tipos_json(definicoes[nome], definicoes)
    return {propriedade["type"]}


def _tipo_ts(tipo: str) -> set[str]:
    if tipo.startswith("{") and tipo.endswith("}[]"):
        return {"array"}
    alternativas = [parte.strip() for parte in tipo.split("|")]
    mapa = {
        "string": "string",
        "boolean": "boolean",
        "null": "null",
        "Nivel": "string",
        "CategoriaAchado": "string",
        "RegistroAuditavel": "object",
    }
    return {"array" if parte.endswith("[]") else mapa[parte] for parte in alternativas}


def _conferir_campos(campos: dict[str, str], esquema: dict[str, Any]) -> None:
    propriedades = esquema["properties"]
    definicoes = esquema.get("$defs", {})
    for campo, tipo in campos.items():
        assert campo in propriedades, f"Campo usado pela UI sumiu do contrato: {campo}"
        esperado = _tipo_ts(tipo)
        recebido = _tipos_json(propriedades[campo], definicoes)
        assert recebido == esperado, f"Tipo de {campo} mudou: UI={esperado}, API={recebido}"


def test_fatura_e_achado_preservam_campos_e_tipos_usados_pela_ui() -> None:
    fatura = Fatura.model_json_schema(mode="serialization")
    achado = Achado.model_json_schema(mode="serialization")
    _conferir_campos(_campos_ts("FaturaApi"), fatura)
    _conferir_campos(_campos_item_ts(), fatura["$defs"]["ItemFatura"])
    _conferir_campos(_campos_ts("Achado"), achado)
    _conferir_campos(_campos_ts("Citacao"), achado["$defs"]["Citacao"])
    _conferir_campos(_campos_ts("RegistroAuditavel"), achado["$defs"]["RegistroAuditavel"])


def test_renomear_campo_de_achado_faz_contrato_falhar() -> None:
    """Simula a mudança de nome exigida no critério de aceite, sem alterar o produto."""
    esquema = Achado.model_json_schema(mode="serialization")
    esquema["properties"]["item_renomeado"] = esquema["properties"].pop("item")
    with pytest.raises(AssertionError, match="Campo usado pela UI sumiu do contrato: item"):
        _conferir_campos(_campos_ts("Achado"), esquema)
