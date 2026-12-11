import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import acuracia_por_campo as ac
import extrair_fotos as ef
import pytest

from fa_api.documentos import MAX_PIXELS_TESSERACT
from fa_extracao import ErroExtracao

# Leitura FICTÍCIA devolvida pelo dublê do modelo de visão.
_LEITURA: dict[str, Any] = {
    "mes_referencia": "10/2026",
    "consumo_kwh": "77",
    "total": "81,95",
    "aliquota_icms": "12,00",
    "bandeira": "Amarela",
    "itens": [{"descricao": "Consumo-TUSD", "valor": "81,95"}],
    "nome": "MARIA FICTICIA DA SILVA",
}


class _Extrator:
    def extrair(self, imagem: bytes) -> Mapping[str, Any]:
        if imagem == b"ruim":
            raise ErroExtracao("O modelo de visão não devolveu JSON.")
        return _LEITURA


def _fotos(pasta: Path) -> list[Path]:
    for nome, conteudo in (("foto-01.jpg", b"ok"), ("foto-02.PNG", b"ruim"), ("leia.txt", b"x")):
        (pasta / nome).write_bytes(conteudo)
    return ef.listar_fotos(pasta)


def test_lista_so_imagens_em_ordem(tmp_path: Path) -> None:
    assert [f.name for f in _fotos(tmp_path)] == ["foto-01.jpg", "foto-02.PNG"]


def test_rejeita_ids_repetidos_antes_de_ler_ou_sobrescrever_arquivos(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    fotos = [tmp_path / "id-ficticio.jpg", tmp_path / "id-ficticio.png"]
    with pytest.raises(ValueError, match="IDs de foto repetidos"):
        ef.extrair_todas(fotos, _Extrator())
    with pytest.raises(ValueError, match="IDs de foto repetidos"):
        ef.gabarito_modelo([foto.stem for foto in fotos])

    for foto in fotos:
        foto.touch()
    saida = tmp_path / "avaliacao"
    saida.mkdir()
    gabarito = saida / "gabarito-modelo.json"
    gabarito.write_text("preservar", encoding="utf-8")
    assert ef.main([str(tmp_path), "--saida", str(saida), "--gabarito-modelo"]) == 2
    erro = capsys.readouterr().err
    assert "IDs de foto repetidos" in erro
    assert "id-ficticio" not in erro
    assert gabarito.read_text(encoding="utf-8") == "preservar"
    assert not (saida / "previsto.json").exists()


def test_extrai_todas_e_falha_conta_como_vazia(tmp_path: Path) -> None:
    previsto, meta = ef.extrair_todas(_fotos(tmp_path), _Extrator())

    assert previsto["foto-02"] == {}
    assert previsto["foto-01"]["total"] == "81,95"
    assert "nome" not in previsto["foto-01"]  # descartado pela candidata
    assert meta["fotos"] == 2
    assert meta["extraidas"] == 1
    assert meta["falhas"] == {"O modelo de visão não devolveu JSON.": 1}
    assert set(meta["latencia_s"]) == {"p50", "p95", "max"}


def test_metadados_nao_tem_valores_da_fatura(tmp_path: Path) -> None:
    _, meta = ef.extrair_todas(_fotos(tmp_path), _Extrator())
    texto = json.dumps(meta, ensure_ascii=False)
    for valor in ("81,95", "MARIA", "10/2026"):
        assert valor not in texto


def test_previsto_alimenta_a_acuracia_por_campo(tmp_path: Path) -> None:
    previsto, _ = ef.extrair_todas(_fotos(tmp_path), _Extrator())
    gabarito = {
        "foto-01": {"mes_referencia": "10/2026", "consumo_kwh": "77", "total": "81,95"},
        "foto-02": {"mes_referencia": "09/2026", "consumo_kwh": "80", "total": "90,00"},
    }
    por_campo = {r.campo: r for r in ac.avaliar(previsto, gabarito)}

    assert (por_campo["total"].avaliados, por_campo["total"].acertos) == (2, 1)
    assert por_campo["mes_referencia"].taxa == pytest.approx(0.5)


def test_gabarito_modelo_tem_todos_os_campos_vazios() -> None:
    modelo = ef.gabarito_modelo(["foto-01"])
    assert modelo["foto-01"]["total"] is None
    assert modelo["foto-01"]["base_icms"] is None
    assert modelo["foto-01"]["valor_icms"] is None
    assert modelo["foto-01"]["itens"][0] == {
        "descricao": None,
        "quantidade": None,
        "unidade": None,
        "tarifa": None,
        "tarifa_sem_tributos": None,
        "valor": None,
    }
    assert modelo["foto-01"]["medidores"][0] == {
        "leitura_anterior": None,
        "leitura_atual": None,
        "constante": None,
    }


def test_pii_em_campos_permitidos_nao_chega_a_previsto_nem_logs(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    import logging

    class _ExtratorPiiEmCampo:
        def extrair(self, imagem: bytes) -> Mapping[str, Any]:
            return {
                **_LEITURA,
                "bandeira": "MARIA FICTICIA DA SILVA",
                "distribuidora": "MARIA FICTICIA DA SILVA",
                "itens": [{"descricao": "Energia MARIA FICTICIA DA SILVA", "valor": "81,95"}],
            }

    (tmp_path / "foto-01.jpg").write_bytes(b"ok")
    fotos = ef.listar_fotos(tmp_path)
    with caplog.at_level(logging.DEBUG):
        previsto, meta = ef.extrair_todas(fotos, _ExtratorPiiEmCampo())
    destino = tmp_path / "previsto.json"
    ef._gravar(destino, previsto)
    conteudo = (
        destino.read_text(encoding="utf-8") + json.dumps(meta, ensure_ascii=False) + caplog.text
    )
    for trecho in ("MARIA", "FICTICIA", "SILVA"):
        assert trecho not in conteudo
    assert previsto["foto-01"]["bandeira"] is None
    assert previsto["foto-01"]["itens"][0]["descricao"] == "Energia"


def test_sem_fotos_devolve_codigo_2(tmp_path: Path) -> None:
    assert ef.main([str(tmp_path)]) == 2


def test_tesseract_usa_extrator_do_render_e_preserva_gabarito(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fotos = tmp_path / "fotos"
    fotos.mkdir()
    (fotos / "foto-01.jpg").write_bytes(b"ok")
    saida = tmp_path / "saida"

    def verificar_imagem(dados: bytes, *, max_pixels: int) -> None:
        assert dados == b"ok"
        assert max_pixels == MAX_PIXELS_TESSERACT

    def extrator(prazo: float) -> _Extrator:
        assert prazo == 12.0
        return _Extrator()

    monkeypatch.setenv("FA_FOTO_TIMEOUT_S", "12")
    monkeypatch.setattr(ef, "_versao_tesseract", lambda: "tesseract 5.5.0")
    monkeypatch.setattr(ef, "validar_foto", verificar_imagem)
    monkeypatch.setattr(ef, "ExtratorTesseract", extrator)
    args = [str(fotos), "--leitor", "tesseract", "--saida", str(saida), "--gabarito-modelo"]
    assert ef.main(args) == 0

    previsto = json.loads((saida / "previsto.json").read_text())
    meta = json.loads((saida / "metadados.json").read_text())
    gabarito = json.loads((saida / "gabarito-modelo.json").read_text())
    assert previsto["foto-01"]["total"] == "81,95"
    assert gabarito["foto-01"]["total"] is None
    assert meta["modelo"] == "tesseract-por"
    assert meta["versao"] == "tesseract 5.5.0"
    assert "esquema_prompt_sha256" not in meta


def test_tesseract_exceder_prazo_conta_como_foto_nao_lida(tmp_path: Path) -> None:
    class _ExtratorLento:
        def extrair(self, imagem: bytes) -> Mapping[str, Any]:
            raise TimeoutError("dado privado do subprocesso")

    foto = tmp_path / "foto-01.jpg"
    foto.write_bytes(b"ok")
    previsto, meta = ef.extrair_todas([foto], _ExtratorLento())
    assert previsto == {"foto-01": {}}
    assert meta["extraidas"] == 0
    assert meta["falhas"] == {"A leitura excedeu o prazo.": 1}
