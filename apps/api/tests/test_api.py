import asyncio
import json
from datetime import date
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

import fa_api.main as api_main
from fa_agentes import Orquestrador, Persona
from fa_agentes.llm import ClienteFalso
from fa_api.main import _executar_agentes, app
from fa_contratos import Achado, Fatura, ItemFatura
from fa_rag import EmbedderHash, IndiceHibrido


def test_saude_responde_ok() -> None:
    resposta = TestClient(app).get("/saude")
    assert resposta.status_code == 200
    assert resposta.json()["status"] == "ok"


def test_saude_identifica_apenas_revisao_git_valida(monkeypatch: pytest.MonkeyPatch) -> None:
    cliente = TestClient(app)
    monkeypatch.setenv("RENDER_GIT_COMMIT", "a" * 40)
    assert cliente.get("/saude").json()["revisao"] == "a" * 40
    monkeypatch.setenv("RENDER_GIT_COMMIT", "indefinida")
    assert "revisao" not in cliente.get("/saude").json()


def test_origens_publicas_configuradas_sem_coringa(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FA_CORS_ORIGINS", " https://fatura.example/ , https://outra.example ")
    assert api_main.origens_permitidas() == [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "https://fatura.example",
        "https://outra.example",
    ]


@pytest.mark.parametrize(
    "origem",
    [
        "*",
        "http://fatura.example",
        "https://fatura.example/caminho",
        "https://usuario:senha@fatura.example",
    ],
)
def test_origens_publicas_invalidas_sao_rejeitadas(
    monkeypatch: pytest.MonkeyPatch, origem: str
) -> None:
    monkeypatch.setenv("FA_CORS_ORIGINS", origem)
    with pytest.raises(ValueError, match="HTTPS exatas"):
        api_main.origens_permitidas()


def test_metricas_nao_expoem_dados_da_fatura() -> None:
    resposta = TestClient(app).get("/metricas")
    assert resposta.status_code == 200
    assert {"requisicoes_analisadas", "duracao_media_segundos"} <= resposta.json().keys()


def test_analisar_devolve_achados_nivel_a_sem_cache() -> None:
    resposta = TestClient(app).post(
        "/analisar",
        json={
            "distribuidora": "Distribuidora Sintética",
            "mes_referencia": "2026-03-01",
            "leitura_anterior": "100",
            "leitura_atual": "150",
            "consumo_kwh": "50",
            "itens": [{"descricao": "Energia", "valor": "40"}],
            "total": "40",
        },
    )
    assert resposta.status_code == 200
    assert resposta.headers["cache-control"] == "no-store"
    nivel_a = {achado["item"] for achado in resposta.json()["achados"] if achado["nivel"] == "A"}
    assert nivel_a == {"Consumo medido", "Total da fatura"}


def test_falha_dos_agentes_preserva_analise_deterministica() -> None:
    async def falhar(_: Fatura) -> list[Achado]:
        raise RuntimeError("serviço indisponível")

    fatura = Fatura(
        distribuidora="Distribuidora Sintética",
        mes_referencia=date(2026, 3, 1),
        leitura_anterior=Decimal("100"),
        leitura_atual=Decimal("150"),
        consumo_kwh=Decimal("50"),
        itens=[ItemFatura(descricao="Energia", valor=Decimal("40"))],
        total=Decimal("40"),
    )

    adicionais, aviso, status = asyncio.run(_executar_agentes(fatura, falhar))

    assert adicionais == []
    assert aviso == "A análise adicional está indisponível; os achados A seguem disponíveis."
    assert status == "indisponivel"


def test_timeout_dos_agentes_preserva_analise_deterministica(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def demorar(_: Fatura) -> list[Achado]:
        await asyncio.sleep(0.01)
        return []

    monkeypatch.setattr(api_main, "TEMPO_MAXIMO_AGENTES_SEGUNDOS", 0.001)
    fatura = Fatura(
        distribuidora="Distribuidora Sintética",
        mes_referencia=date(2026, 3, 1),
        consumo_kwh=Decimal("50"),
        total=Decimal("40"),
    )

    adicionais, aviso, status = asyncio.run(_executar_agentes(fatura, demorar))

    assert adicionais == []
    assert status == "tempo_esgotado"
    assert aviso == "A análise adicional não respondeu a tempo; os achados A seguem disponíveis."


def test_perguntar_passa_pelos_quatro_agentes_e_cita_a_norma() -> None:
    resposta = TestClient(app).post(
        "/perguntar",
        json={
            "pergunta": "Posso ser cobrado pela média quando não conseguem ler o medidor?",
            "data_referencia": "2026-03-01",
            "persona": "celina",
        },
    )
    assert resposta.status_code == 200
    corpo = resposta.json()
    assert resposta.headers["cache-control"] == "no-store"
    assert not corpo["abstencao"] and corpo["citacoes"]
    assert corpo["persona"] == "celina"
    agentes = [p["agente"] for p in corpo["rastro"]]
    assert agentes[0] == "Pesquisador" and agentes[-1] == "Comunicador"


def test_perguntar_abstem_antes_da_vigencia_da_norma() -> None:
    corpo = (
        TestClient(app)
        .post(
            "/perguntar",
            json={
                "pergunta": "Como se calcula o custo de disponibilidade?",
                "data_referencia": "2021-06-01",
            },
        )
        .json()
    )
    assert corpo["abstencao"] and corpo["origem"] == "abstencao"
    assert corpo["citacoes"] == []


def test_analisar_explica_item_divergente_sem_mudar_o_nivel_a() -> None:
    corpo = (
        TestClient(app)
        .post(
            "/analisar",
            json={
                "distribuidora": "Distribuidora Sintética",
                "mes_referencia": "2026-03-01",
                "leitura_anterior": "100",
                "leitura_atual": "150",
                "consumo_kwh": "50",
                "itens": [{"descricao": "Energia", "valor": "40"}],
                "total": "55",
            },
        )
        .json()
    )
    niveis = {(a["item"], a["nivel"]) for a in corpo["achados"]}
    assert ("Total da fatura", "A") in niveis
    explicacoes = [a for a in corpo["achados"] if a["nivel"] == "C"]
    assert explicacoes and all(a["item"] == "Total da fatura" for a in explicacoes)


def _fatura_json() -> dict[str, str | list[dict[str, str]]]:
    return {
        "distribuidora": "Distribuidora Sintética",
        "mes_referencia": "2026-03-01",
        "leitura_anterior": "100",
        "leitura_atual": "150",
        "consumo_kwh": "50",
        "itens": [{"descricao": "Energia", "valor": "50"}],
        "total": "50",
    }


@pytest.mark.parametrize(
    "extra",
    [
        {"pergunta": "   "},
        {"pergunta": "  oi  "},
        {"pdf_base64": "JVBERi0xLjQK"},  # PDF direto não é aceito sem confirmação prévia
        {"correcoes": {"consumo_kwh": "10"}},
        {"campo_desconhecido": "valor"},
    ],
)
def test_perguntar_rejeita_payload_malformado_com_422(extra: dict[str, object]) -> None:
    resposta = TestClient(api_main.app).post(
        "/perguntar", json={"pergunta": "O consumo confere?", **extra}
    )
    assert resposta.status_code == 422


@pytest.mark.parametrize(
    "payload",
    [
        {"pdf_base64": "não é base64!!"},
        {"pdf_base64": "aXN0byBuYW8gZSBwZGY="},  # sem assinatura %PDF-
    ],
)
def test_extrair_rejeita_payload_malformado_com_422(payload: dict[str, object]) -> None:
    resposta = TestClient(api_main.app).post("/extrair", json=payload)
    assert resposta.status_code == 422


def test_extrair_rejeita_pdf_acima_do_limite(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(api_main, "PDF_TAMANHO_MAXIMO_BYTES", 3)
    resposta = TestClient(api_main.app).post("/extrair", json={"pdf_base64": "JVBERi0xLjQ="})
    assert resposta.status_code == 422


def test_perguntar_com_fatura_devolve_achados_e_campos_sem_quebrar_o_schema_antigo() -> None:
    resposta = TestClient(api_main.app).post(
        "/perguntar", json={"pergunta": "O consumo confere?", "fatura": _fatura_json()}
    )
    corpo = resposta.json()
    assert resposta.status_code == 200 and corpo["modo"] == "fatura"
    assert corpo["achados_motor"] and corpo["campos_fatura"]["consumo_kwh"] == "50"
    assert {"resposta", "mensagem", "persona", "citacoes", "abstencao", "rastro"} <= set(corpo)


@pytest.mark.parametrize("modo", ["texto", "fatura"])
def test_perguntar_barra_garantia_juridica_integral_da_fatura(
    modo: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    texto = "A sua fatura está de acordo com a lei"
    gerador = ClienteFalso(
        json.dumps({"afirmacoes": [{"texto": texto, "fontes": ["ren1000-art-285"]}]})
    )
    orquestrador = Orquestrador(IndiceHibrido.do_corpus(embedder=EmbedderHash()), gerador)
    monkeypatch.setattr(api_main, "obter_orquestrador", lambda: orquestrador)
    pedido: dict[str, object] = {
        "pergunta": (
            "Como a distribuidora deve faturar o consumo quando a leitura "
            "fica fora do intervalo de 27 a 33 dias?"
        ),
        "persona": "celina",
    }
    if modo == "fatura":
        pedido["fatura"] = _fatura_json()
    else:
        pedido["data_referencia"] = "2026-03-01"

    resposta = TestClient(api_main.app).post("/perguntar", json=pedido)

    assert resposta.status_code == 200
    corpo = resposta.json()
    assert corpo["modo"] == modo
    assert corpo["origem"] == "pesquisador_extrativo"
    assert any(c["dispositivo"] == "art. 285" for c in corpo["citacoes"])
    assert any(
        passo["agente"] == "Auditor" and "linguagem_proibida" in passo["detalhe"]
        for passo in corpo["rastro"]
    )
    assert texto not in corpo["resposta"] and texto not in corpo["mensagem"]


def test_saida_com_termo_vedado_e_substituida_pela_guarda_rf15() -> None:
    bruto = api_main.RespostaPerguntaAPI(
        resposta="Isso é ilegal.",
        mensagem="Peça restituição.",
        persona=Persona.MARCIA,
        citacoes=[],
        abstencao=False,
        origem="x",
        motivo_abstencao="processar",
        rastro=[],
        aviso="ação judicial",
    )
    limpo = api_main._sanitizar_saida(bruto)
    for texto in (limpo.resposta, limpo.mensagem, limpo.motivo_abstencao, limpo.aviso):
        assert texto == api_main.MSG_SAIDA_BLOQUEADA


def test_citacao_da_resposta_nao_libera_texto_forjado_entre_aspas() -> None:
    from fa_rag.corpus import carregar_corpus

    norma = next(d for d in carregar_corpus() if d.id == "ren1000-art-323")
    ato = norma.citacao.ato
    literal = "A distribuidora, no caso de faturar valores incorretos, não apresentar fatura"
    bruto = api_main.RespostaPerguntaAPI(
        resposta=f"{ato}, art. 323: “{literal}”",
        mensagem=f"{ato}, art. 323: “A distribuidora agiu de má-fé.”",
        persona=Persona.MARCIA,
        citacoes=[norma.citacao],
        abstencao=False,
        origem="pesquisador_extrativo",
        motivo_abstencao="",
        rastro=[],
    )
    bruto._trechos_literais = (literal,)
    limpo = api_main._sanitizar_saida(bruto)
    assert limpo.resposta == bruto.resposta
    assert limpo.mensagem == api_main.MSG_SAIDA_BLOQUEADA
    assert "_trechos_literais" not in limpo.model_dump()


@pytest.mark.parametrize("rota", ["/metricas", "/metricas/processamento"])
def test_metricas_sao_restritas_em_producao_e_aceitam_token_bearer(
    rota: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(api_main, "AMBIENTE_PRODUCAO", True)
    monkeypatch.delenv("FA_METRICAS_TOKEN", raising=False)
    monkeypatch.delenv("FA_METRICAS_PUBLICAS", raising=False)
    cliente = TestClient(api_main.app)

    bloqueada = cliente.get(rota)
    assert bloqueada.status_code == 403
    assert bloqueada.headers.get("strict-transport-security") == "max-age=31536000"

    monkeypatch.setenv("FA_METRICAS_TOKEN", "segredo-sintetico-teste")
    assert cliente.get(rota).status_code == 401
    assert cliente.get(rota, headers={"Authorization": "Bearer errado"}).status_code == 401
    ok = cliente.get(rota, headers={"Authorization": "Bearer segredo-sintetico-teste"})
    assert ok.status_code == 200
    assert ok.headers.get("cache-control") == "no-store"

    monkeypatch.delenv("FA_METRICAS_TOKEN", raising=False)
    monkeypatch.setenv("FA_METRICAS_PUBLICAS", "1")
    assert cliente.get(rota).status_code == 200


def test_producao_emite_hsts_e_cabecalhos_de_seguranca_em_saude(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(api_main, "AMBIENTE_PRODUCAO", True)
    resposta = TestClient(api_main.app).get("/saude")
    assert resposta.status_code == 200
    assert resposta.headers.get("strict-transport-security") == "max-age=31536000"
    assert resposta.headers.get("x-content-type-options") == "nosniff"
    assert resposta.headers.get("referrer-policy") == "no-referrer"
