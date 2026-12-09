"""Sistema multiagentes (S4): Pesquisador, Analista, Auditor, Comunicador e Orquestrador.

LLM simulado (``ClienteFalso``): sem rede e sem modelo. Cada teste fixa um papel do fluxo.
"""

from __future__ import annotations

import io
import json
from collections.abc import Sequence
from datetime import date
from decimal import Decimal
from email.message import Message
from pathlib import Path
from types import SimpleNamespace
from urllib import error, request

import pytest

from fa_agentes import (
    ClienteFalso,
    Comunicador,
    MotivoAbstencao,
    Origem,
    Orquestrador,
    Persona,
    Pesquisador,
    contradiz_motor,
    obter_orquestrador,
    openrouter,
    provedor_llm_servico,
    verificar_linguagem,
)
from fa_contratos import Achado, Categoria, Citacao, Fatura, ItemFatura, Nivel
from fa_rag import DocumentoNormativo, EmbedderHash, IndiceHibrido

DATA = date(2024, 5, 10)


def _doc(
    id_: str, texto: str, disp: str, inicio: date, fim: date | None = None
) -> DocumentoNormativo:
    c = Citacao(
        ato="REN ANEEL nº 1.000/2021",
        dispositivo=disp,
        vigencia_inicio=inicio,
        vigencia_fim=fim,
        url="https://exemplo.invalid/ato",
    )
    return DocumentoNormativo(id=id_, titulo=disp, texto=texto, citacao=c, subgrupos=("B1",))


PRAZO = _doc(
    "ren1000-art-318",
    "A distribuidora deve emitir a fatura de energia elétrica com antecedência mínima de "
    "5 dias úteis em relação ao vencimento.",
    "art. 318",
    date(2022, 1, 3),
)
TOTAL = _doc(
    "ren1000-art-327",
    "A fatura de energia elétrica deve conter o valor total devido e a data de vencimento, "
    "e a soma dos valores das linhas da fatura deve corresponder ao valor total devido.",
    "art. 327",
    date(2022, 1, 3),
)
PERGUNTA = "Qual o prazo para a distribuidora emitir a fatura de energia?"
TEXTO_OK = "A fatura deve ser emitida com antecedência mínima de 5 dias úteis do vencimento."


def _indice() -> IndiceHibrido:
    return IndiceHibrido([PRAZO, TOTAL])


def _llm(*afirmacoes: tuple[str, list[str]]) -> ClienteFalso:
    corpo = {"afirmacoes": [{"texto": t, "fontes": f} for t, f in afirmacoes]}
    return ClienteFalso(resposta=json.dumps(corpo, ensure_ascii=False))


def _fatura(total: str) -> Fatura:
    return Fatura(
        distribuidora="Distribuidora Sintética",
        mes_referencia=DATA,
        leitura_anterior=Decimal("100"),
        leitura_atual=Decimal("150"),
        consumo_kwh=Decimal("50"),
        itens=[ItemFatura(descricao="Energia", valor=Decimal("40"))],
        total=Decimal(total),
    )


def _motor(f: Fatura) -> list[Achado]:
    soma = sum((i.valor for i in f.itens), start=Decimal("0"))
    return [
        Achado(
            item="Total da fatura",
            nivel=Nivel.A,
            descricao=(
                "A soma das linhas confere com o total informado."
                if soma == f.total
                else "A soma das linhas não confere com o total informado."
            ),
            valor_esperado=soma,
            valor_cobrado=f.total,
        )
    ]


# --------------------------------------------------------------------- Pesquisador


def test_pesquisador_entrega_dispositivo_vigente_com_citacao() -> None:
    ev = Pesquisador(_indice()).buscar_com_citacao(PERGUNTA, data_referencia=DATA)
    assert ev.dispositivos[0].id == "ren1000-art-318"
    assert not ev.abstencao and not ev.resposta_extrativa.abstencao
    assert ev.resposta_extrativa.citacoes[0].dispositivo == "art. 318"


def test_pesquisador_distingue_fora_de_vigencia_de_fora_do_corpus() -> None:
    p = Pesquisador(_indice())
    antes = p.buscar_com_citacao(PERGUNTA, data_referencia=date(2021, 6, 1))
    assert antes.abstencao and antes.motivo_abstencao == MotivoAbstencao.FORA_DE_VIGENCIA
    fora = p.buscar_com_citacao("Qual a alíquota da CIP no DF?", data_referencia=DATA)
    assert fora.abstencao and fora.motivo_abstencao == MotivoAbstencao.FORA_DO_CORPUS


# --------------------------------------------------------------------- Orquestrador (pergunta)


def test_rascunho_aprovado_pelo_auditor_e_entregue() -> None:
    orq = Orquestrador(_indice(), _llm((TEXTO_OK, ["ren1000-art-318"])))
    r = orq.responder_pergunta(PERGUNTA, data_referencia=DATA)
    assert r.origem == Origem.ANALISTA_AUDITADO and not r.abstencao
    assert [p.agente for p in r.rastro] == ["Pesquisador", "Analista", "Auditor", "Comunicador"]
    assert "art. 318" in r.mensagem.texto


@pytest.mark.parametrize("modelo", ["openrouter/free", "organizador/modelo-de-teste:free"])
def test_openrouter_envia_trecho_publico_e_usa_cache(
    monkeypatch: pytest.MonkeyPatch, modelo: str
) -> None:
    corpos: list[dict[str, object]] = []

    def abrir(req: request.Request, timeout: float) -> io.BytesIO:
        assert req.full_url == "https://openrouter.ai/api/v1/chat/completions"
        assert req.unredirected_hdrs["Authorization"] == "Bearer chave-de-teste"
        assert timeout == 9
        assert isinstance(req.data, bytes)
        corpos.append(json.loads(req.data))
        conteudo = json.dumps({"resumo": TEXTO_OK})
        return io.BytesIO(json.dumps({"choices": [{"message": {"content": conteudo}}]}).encode())

    monkeypatch.setattr(request, "build_opener", lambda _: SimpleNamespace(open=abrir))
    redator = openrouter.RedatorCorpusOpenRouter("chave-de-teste", [PRAZO, TOTAL], modelo=modelo)
    orq = Orquestrador(_indice(), _llm(), motor=_motor, redator_publico=redator)
    orq.analisar_fatura(_fatura("55"))
    orq.responder_sobre_fatura("Por que o total diverge?", _fatura("55"))
    assert corpos == []
    assert redator.resumir("identificador-fora-do-corpus") == ""

    pergunta = f"{PERGUNTA} MarcadorPrivado"
    for _ in range(2):
        resposta = orq.responder_pergunta(pergunta, data_referencia=DATA)
        assert resposta.origem == Origem.ANALISTA_AUDITADO
        assert resposta.resposta.citacoes[0] == PRAZO.citacao
    assert len(corpos) == 1
    corpo = corpos[0]
    assert corpo["model"] == modelo
    assert corpo["max_tokens"] == 768
    assert corpo["reasoning"] == {"effort": "low", "exclude": True}
    assert corpo["provider"] == {
        "data_collection": "deny",
        "require_parameters": True,
        "max_price": {"prompt": 0, "completion": 0, "request": 0, "image": 0},
    }
    assert corpo["messages"] == [
        {"role": "system", "content": openrouter._SISTEMA},
        {"role": "user", "content": PRAZO.texto},
    ]
    assert "MarcadorPrivado" not in str(corpo) and DATA.isoformat() not in str(corpo)


@pytest.mark.parametrize("falha", [429, 404, None])
def test_openrouter_indisponivel_cai_no_extrativo(
    monkeypatch: pytest.MonkeyPatch, falha: int | None
) -> None:
    chamadas: list[str] = []

    def falhar(chave: str, trecho: str, modelo: str) -> str:
        chamadas.append(trecho)
        if falha is None:
            raise TimeoutError
        raise error.HTTPError("https://openrouter.ai/", falha, "teste", Message(), None)

    monkeypatch.setattr(openrouter, "_pedir_resumo", falhar)
    redator = openrouter.RedatorCorpusOpenRouter("chave-de-teste", [PRAZO, TOTAL])
    orq = Orquestrador(_indice(), _llm(), redator_publico=redator)
    for _ in range(2):
        resposta = orq.responder_pergunta(PERGUNTA, data_referencia=DATA)
        assert resposta.origem == Origem.PESQUISADOR_EXTRATIVO
        assert resposta.resposta.citacoes[0] == PRAZO.citacao
    assert chamadas == [PRAZO.texto]


def test_openrouter_rascunho_truncado_nao_pausa_outros_dispositivos(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def abrir(req: request.Request, timeout: float) -> io.BytesIO:
        escolha = next(respostas)
        return io.BytesIO(json.dumps({"choices": [escolha]}).encode())

    respostas = iter(
        [
            {"finish_reason": "length", "message": {"content": '{"resumo":"incompleto'}},
            {"finish_reason": "stop", "message": {"content": json.dumps({"resumo": TEXTO_OK})}},
        ]
    )
    monkeypatch.setattr(request, "build_opener", lambda _: SimpleNamespace(open=abrir))
    redator = openrouter.RedatorCorpusOpenRouter("chave-de-teste", [PRAZO, TOTAL])
    assert redator.resumir(PRAZO.id) == ""
    assert redator.resumir(TOTAL.id) == TEXTO_OK


@pytest.mark.parametrize(
    ("ambiente", "configurado", "esperado"),
    [
        ("local", "", "falso"),
        ("producao", "", "falso"),
        ("producao", "openrouter", "openrouter"),
        ("producao", " falso ", "falso"),
        ("local", "ollama", "ollama"),
    ],
)
def test_seleciona_provedor_do_servico(
    monkeypatch: pytest.MonkeyPatch, ambiente: str, configurado: str, esperado: str
) -> None:
    monkeypatch.setenv("FA_AMBIENTE", ambiente)
    monkeypatch.setenv("FA_LLM_PROVEDOR", configurado)
    assert provedor_llm_servico() == esperado


@pytest.mark.parametrize("modelo", ["", "organizador/modelo-de-teste:free"])
def test_producao_seleciona_redator_openrouter(
    monkeypatch: pytest.MonkeyPatch, modelo: str
) -> None:
    monkeypatch.setenv("FA_AMBIENTE", "producao")
    monkeypatch.setenv("FA_LLM_PROVEDOR", "openrouter")
    monkeypatch.setenv("OPENROUTER_API_KEY", "chave-de-teste")
    monkeypatch.setenv("FA_OPENROUTER_MODELO", modelo)
    monkeypatch.setenv("FA_RAG_EMBEDDER", "ollama:bge-m3")
    obter_orquestrador.cache_clear()
    try:
        orq = obter_orquestrador()
        assert isinstance(orq.analista.cliente, ClienteFalso)
        assert orq.analista.redator_publico is not None
        assert orq.analista.redator_publico.modelo == (modelo or "openrouter/free")
    finally:
        obter_orquestrador.cache_clear()


def test_openrouter_sem_chave_mantem_indice_local(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FA_AMBIENTE", "producao")
    monkeypatch.setenv("FA_LLM_PROVEDOR", "openrouter")
    monkeypatch.setenv("FA_RAG_EMBEDDER", "ollama:bge-m3")
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    obter_orquestrador.cache_clear()
    try:
        orq = obter_orquestrador()
        assert orq.analista.redator_publico is None
        assert isinstance(orq.analista.cliente, ClienteFalso)
    finally:
        obter_orquestrador.cache_clear()


@pytest.mark.parametrize(
    ("provedor", "provedor_gerador", "usa_redator_publico"),
    [("ollama", "ollama", False), ("openrouter", "falso", True)],
)
def test_perfil_seleciona_o_provedor_de_redacao(
    monkeypatch: pytest.MonkeyPatch,
    provedor: str,
    provedor_gerador: str,
    usa_redator_publico: bool,
) -> None:
    monkeypatch.setenv("FA_LLM_PROVEDOR", provedor)
    monkeypatch.setenv("FA_RAG_EMBEDDER", "hash")
    monkeypatch.delenv("FA_RAG_ARQUIVO_VETORES", raising=False)
    monkeypatch.setenv("OPENROUTER_API_KEY", "chave-de-teste")
    obter_orquestrador.cache_clear()
    try:
        analista = obter_orquestrador().analista
        assert analista.cliente.provedor == provedor_gerador
        usa_openrouter = isinstance(analista.redator_publico, openrouter.RedatorCorpusOpenRouter)
        assert usa_openrouter is usa_redator_publico
    finally:
        obter_orquestrador.cache_clear()


@pytest.mark.parametrize("provedor", ["ollama", "openrouter"])
def test_runtime_reabre_o_indice_vetorial(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, provedor: str
) -> None:
    arquivo = tmp_path / "rag" / "vetores.json"
    monkeypatch.setenv("FA_LLM_PROVEDOR", provedor)
    monkeypatch.setenv("FA_RAG_EMBEDDER", "hash")
    monkeypatch.setenv("FA_RAG_ARQUIVO_VETORES", str(arquivo))
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    obter_orquestrador.cache_clear()
    try:
        pesquisador = obter_orquestrador().pesquisador
        consulta = "Os 120 kWh cobrados conferem?"
        data_referencia = date(2026, 11, 9)
        antes = pesquisador.buscar_com_citacao(consulta, data_referencia=data_referencia)
        assert antes.resposta_extrativa.citacoes
        assert arquivo.is_file()

        obter_orquestrador.cache_clear()
        embed = EmbedderHash.embed

        def apenas_consulta(self: EmbedderHash, textos: Sequence[str]) -> list[list[float]]:
            assert len(textos) == 1, "o corpus já indexado não deve gerar embeddings de novo"
            return embed(self, textos)

        monkeypatch.setattr(EmbedderHash, "embed", apenas_consulta)
        reaberto = obter_orquestrador().pesquisador
        assert reaberto is not pesquisador
        depois = reaberto.buscar_com_citacao(consulta, data_referencia=data_referencia)
        assert depois.resposta_extrativa.citacoes == antes.resposta_extrativa.citacoes
    finally:
        obter_orquestrador.cache_clear()


def test_rascunho_barrado_cai_na_resposta_extrativa_e_nao_abstem() -> None:
    orq = Orquestrador(_indice(), _llm(("O prazo é de 10 dias úteis.", ["ren1000-art-318"])))
    r = orq.responder_pergunta(PERGUNTA, data_referencia=DATA)
    assert r.origem == Origem.PESQUISADOR_EXTRATIVO and not r.abstencao
    assert any(p.motivo.value == "sem_suporte" for p in r.problemas)
    assert "fallback" in [p.acao for p in r.rastro]
    assert "10 dias" not in r.mensagem.texto


def test_citacao_inventada_tambem_cai_no_extrativo() -> None:
    orq = Orquestrador(_indice(), _llm((TEXTO_OK, ["ren1000-art-999"])))
    r = orq.responder_pergunta(PERGUNTA, data_referencia=DATA)
    assert r.origem == Origem.PESQUISADOR_EXTRATIVO
    assert r.resposta.citacoes[0].dispositivo == "art. 318"


def test_sem_evidencia_abstem_sem_chamar_o_llm() -> None:
    llm = _llm((TEXTO_OK, ["ren1000-art-318"]))
    r = Orquestrador(_indice(), llm).responder_pergunta(PERGUNTA, data_referencia=date(2021, 6, 1))
    assert r.origem == Origem.ABSTENCAO and r.abstencao
    assert llm.chamadas == []
    assert [p.agente for p in r.rastro] == ["Pesquisador", "Comunicador"]


@pytest.mark.parametrize("persona", list(Persona))
def test_comunicador_adapta_sem_numero_novo_nem_linguagem_proibida(persona: Persona) -> None:
    orq = Orquestrador(_indice(), _llm((TEXTO_OK, ["ren1000-art-318"])))
    r = orq.responder_pergunta(PERGUNTA, data_referencia=DATA, persona=persona)
    assert r.mensagem.adaptada and r.mensagem.persona is persona
    assert verificar_linguagem(r.mensagem.texto) == []


def test_comunicador_recusa_adaptacao_que_acrescenta_numero() -> None:
    c = Comunicador()
    msg = c._conferir(Persona.CELINA, "São 7 dias.", {"5"}, "original", ())
    assert not msg.adaptada and msg.texto == "original" and "7" in msg.motivo


# --------------------------------------------------------------------- Orquestrador (fatura)


def test_fatura_que_confere_nao_aciona_os_agentes() -> None:
    llm = _llm()
    res = Orquestrador(_indice(), llm, motor=_motor).analisar_fatura(_fatura("40"))
    assert res.veredito == "confere" and res.explicacoes == ()
    assert llm.chamadas == []


def test_fatura_divergente_recebe_norma_e_minuta_sem_mudar_o_veredito() -> None:
    texto = "A soma dos valores das linhas da fatura deve corresponder ao valor total devido."
    orq = Orquestrador(_indice(), _llm((texto, ["ren1000-art-327"])), motor=_motor)
    data_antes = date.today()
    res = orq.analisar_fatura(_fatura("55"), persona=Persona.MARCIA)
    assert res.veredito == "diverge_A"
    assert res.origens["Total da fatura"] == Origem.ANALISTA_AUDITADO
    explic = res.explicacoes[0]
    assert explic.nivel is Nivel.C and explic.citacoes[0].dispositivo == "art. 327"
    assert explic.categoria is Categoria.VERIFICACAO_NECESSARIA
    assert explic.registro is not None
    assert explic.registro.regra_aplicada == "C: fundamentação normativa auditada (RF-12/RF-15)"
    assert explic.registro.data_consulta is not None
    assert data_antes <= explic.registro.data_consulta <= date.today()
    assert explic.registro.limitacoes
    assert "Minuta de pedido de esclarecimento" in res.mensagem.texto
    assert "40" in res.mensagem.texto and "55" in res.mensagem.texto


def test_auditor_barra_texto_que_contradiz_o_motor() -> None:
    achado = _motor(_fatura("55"))[0]
    assert contradiz_motor("O total confere com a soma das linhas.", achado)
    assert not contradiz_motor("O total não confere com a soma das linhas.", achado)
    orq = Orquestrador(
        _indice(),
        _llm(
            ("A soma das linhas da fatura confere com o valor total devido.", ["ren1000-art-327"])
        ),
        motor=_motor,
    )
    res = orq.analisar_fatura(_fatura("55"))
    assert res.origens["Total da fatura"] == Origem.PESQUISADOR_EXTRATIVO
    assert res.veredito == "diverge_A"
    registro = res.explicacoes[0].registro
    assert registro is not None
    assert registro.regra_aplicada == "C: resposta extrativa do corpus normativo (T5)"


def test_fatura_sem_norma_vigente_registra_abstencao() -> None:
    fatura = _fatura("55").model_copy(update={"mes_referencia": date(2021, 6, 1)})
    orq = Orquestrador(_indice(), _llm(), motor=_motor)
    data_antes = date.today()
    resultado = orq.analisar_fatura(fatura)

    explicacao = resultado.explicacoes[0]
    assert resultado.origens[explicacao.item] == Origem.ABSTENCAO
    assert explicacao.abstencao and explicacao.nivel is Nivel.C and not explicacao.citacoes
    assert explicacao.categoria is Categoria.DADOS_INSUFICIENTES
    assert explicacao.registro is not None
    assert explicacao.registro.regra_aplicada == "C: abstenção normativa"
    assert explicacao.registro.data_consulta is not None
    assert data_antes <= explicacao.registro.data_consulta <= date.today()
    assert explicacao.registro.limitacoes


def test_orquestrador_sem_motor_exige_achados() -> None:
    with pytest.raises(ValueError, match="motor"):
        Orquestrador(_indice(), _llm()).analisar_fatura(_fatura("40"))


DOBRO = _doc(
    "ren1000-art-323::p2",
    "A distribuidora deve fazer a devolução em dobro do valor pago a maior pelo consumidor.",
    "art. 323, § 2º",
    date(2022, 1, 3),
)


def test_fallback_transcreve_trecho_literal_com_termo_da_norma_entre_aspas() -> None:
    """Exceção do RF-15 (18/11/2026): citação literal entre aspas, com a referência, é permitida."""
    indice = IndiceHibrido([DOBRO])
    pergunta = "O que a distribuidora deve fazer com o valor pago a maior pelo consumidor?"
    for persona in Persona:
        r = Orquestrador(indice, _llm()).responder_pergunta(
            pergunta, data_referencia=DATA, persona=persona
        )
        assert r.origem == Origem.PESQUISADOR_EXTRATIVO and not r.abstencao
        assert "“" in r.resposta.texto and "devolução em dobro" in r.resposta.texto
        assert verificar_linguagem(r.resposta.texto, permitir_citacao_literal=True) == []
        assert verificar_linguagem(r.mensagem.texto, permitir_citacao_literal=True) == []
        assert r.resposta.citacoes[0].dispositivo == "art. 323, § 2º"


@pytest.mark.parametrize(
    ("conclusao", "codigo"),
    [
        ("Possível cobrança indevida.", "N2/qualificacao_ambigua"),
        ("A sua cobrança configura fraude.", "N3/qualificacao_juridica"),
    ],
)
def test_rf15_conserva_t5_e_rastro_ao_barrar_o_rascunho(conclusao: str, codigo: str) -> None:
    pergunta = "O que a distribuidora deve fazer com o valor pago a maior pelo consumidor?"
    fonte = DOBRO.citacao
    citacao = f"{fonte.ato}, {fonte.dispositivo}: “{DOBRO.texto}”"
    indice = IndiceHibrido([DOBRO])
    gerador = _llm((f"{citacao}\n{conclusao}", [DOBRO.id]))
    resultado = Orquestrador(indice, gerador).responder_pergunta(pergunta, data_referencia=DATA)
    assert resultado.origem == Origem.PESQUISADOR_EXTRATIVO
    assert DOBRO.texto in resultado.resposta.texto and DOBRO.texto in resultado.mensagem.texto
    assert conclusao not in resultado.resposta.texto and conclusao not in resultado.mensagem.texto
    assert any(codigo in passo.detalhe for passo in resultado.rastro if passo.agente == "Auditor")


def test_auditor_aceita_apenas_transcricao_fiel_da_fonte_vigente() -> None:
    pergunta = "O que a distribuidora deve fazer com o valor pago a maior pelo consumidor?"
    fonte = DOBRO.citacao
    referencia = f"{fonte.ato}, {fonte.dispositivo}"
    indice = IndiceHibrido([DOBRO])
    for trecho, origem in (
        (DOBRO.texto, Origem.ANALISTA_AUDITADO),
        ("A distribuidora agiu de má-fé.", Origem.PESQUISADOR_EXTRATIVO),
    ):
        gerador = _llm((f"{referencia}: “{trecho}”", [DOBRO.id]))
        resultado = Orquestrador(indice, gerador).responder_pergunta(pergunta, data_referencia=DATA)
        assert resultado.origem == origem
        assert resultado.trechos_literais and DOBRO.texto in resultado.mensagem.texto


def test_termo_vedado_fora_das_aspas_continua_bloqueado() -> None:
    assert verificar_linguagem("Cabe devolução em dobro.", permitir_citacao_literal=True)
    assert verificar_linguagem("“devolução em dobro”")  # sem a exceção ligada, bloqueia
    assert verificar_linguagem(
        "O texto diz “devolução em dobro”, logo é ilegal.", permitir_citacao_literal=True
    )


def test_comunicador_nunca_devolve_original_com_termo_vedado() -> None:
    c = DOBRO.citacao
    msg = Comunicador().comunicar_resposta(
        Persona.CELINA,
        pergunta="Valor pago a maior?",
        afirmacoes=[("Cabe devolução em dobro do valor pago a maior.", (c,))],
        texto_original="Cabe devolução em dobro do valor pago a maior.",
        abstencao=False,
    )
    assert not msg.adaptada and "linguagem proibida" in msg.motivo
    assert verificar_linguagem(msg.texto) == [] and "art. 323" in msg.texto


def test_comunicador_sem_afirmacao_trata_como_abstencao() -> None:
    msg = Comunicador().comunicar_resposta(
        Persona.RAFAEL, pergunta="?", afirmacoes=[], texto_original="", abstencao=False
    )
    assert "absteve" in msg.texto


def test_itens_alem_do_limite_ficam_registrados_no_rastro() -> None:
    achados = _motor(_fatura("55")) * 2
    achados = [achados[0], achados[0].model_copy(update={"item": "Outro total"})]
    res = Orquestrador(_indice(), _llm()).analisar_fatura(
        _fatura("55"), achados_motor=achados, max_itens=1
    )
    assert any(p.acao == "limite" and "Outro total" in p.detalhe for p in res.rastro)


def test_pergunta_da_fatura_separa_achado_do_motor_da_redacao() -> None:
    pergunta = "O total da fatura deve corresponder à soma dos valores das linhas?"
    norma = "a soma dos valores das linhas da fatura deve corresponder ao valor total devido."
    cliente = _llm((norma, [TOTAL.id]))
    orq = Orquestrador(_indice(), cliente, motor=_motor)

    resultado = orq.responder_sobre_fatura(pergunta, _fatura("55"))

    assert resultado.origem == Origem.ANALISTA_AUDITADO
    assert resultado.achados_motor[0].valor_cobrado == Decimal("55")
    [(sistema, prompt)] = cliente.chamadas
    assert "exclusivamente no campo fontes" in sistema
    assert "REN ANEEL" not in prompt
    assert pergunta in prompt
    assert norma in prompt
    assert "A soma das linhas não confere com o total informado." not in prompt
    assert "Valor informado na fatura" not in prompt


def test_responder_sobre_fatura_abstem_quando_faltam_leituras() -> None:
    fatura = Fatura(
        distribuidora="Distribuidora Sintética",
        mes_referencia=date(2026, 3, 1),
        consumo_kwh=Decimal("50"),
        total=Decimal("40"),
    )
    orq = Orquestrador(IndiceHibrido([]), ClienteFalso())
    r = orq.responder_sobre_fatura("O consumo confere?", fatura, achados_motor=[])
    assert r.abstencao and r.motivo_abstencao == "dados_insuficientes"
    assert "leitura_anterior" in r.resposta.texto
    assert not verificar_linguagem(r.resposta.texto)


def test_responder_sobre_fatura_abstem_em_pergunta_fora_de_escopo_309() -> None:
    """Issue #309: pergunta fora de escopo com fatura confirmada também se abstém."""
    fatura = Fatura(
        distribuidora="Neoenergia Brasília",
        mes_referencia=date(2026, 6, 1),
        leitura_anterior=Decimal("100.000"),
        leitura_atual=Decimal("230.000"),
        consumo_kwh=Decimal("120.00"),
        itens=[ItemFatura(descricao="Energia", valor=Decimal("100.00"))],
        total=Decimal("100.00"),
    )
    achado_consumo = Achado(
        item="Consumo medido",
        nivel=Nivel.A,
        descricao=(
            "O consumo calculado pelas leituras e constantes difere do valor informado. "
            "Confira se o documento informa troca de medidor ou outro critério de faturamento."
        ),
        valor_esperado=Decimal("130.0000000"),
        valor_cobrado=Decimal("120.00"),
    )
    orq = Orquestrador(IndiceHibrido.do_corpus(), ClienteFalso())

    fora = orq.responder_sobre_fatura(
        "Posso trocar de distribuidora de energia?",
        fatura,
        achados_motor=[achado_consumo],
    )
    assert fora.abstencao is True
    assert fora.origem == Origem.ABSTENCAO
    assert fora.resposta.citacoes == ()
    assert fora.achados_motor == (achado_consumo,)

    consumo = orq.responder_sobre_fatura(
        "O consumo informado confere com as leituras do medidor?",
        fatura,
        achados_motor=[achado_consumo],
    )
    assert not consumo.abstencao
    assert all("PRODIST" not in c.ato for c in consumo.resposta.citacoes)
    assert "130.0000000" not in consumo.resposta.texto
    assert "(calculado: 130.00; informado: 120.00)" in consumo.resposta.texto
