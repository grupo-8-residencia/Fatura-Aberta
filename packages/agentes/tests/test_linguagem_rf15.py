"""RF-15 contextual (#169): bloqueia a conclusão, não a palavra isolada."""

from datetime import date
from decimal import Decimal

import pytest

from fa_agentes.auditor import contradiz_motor
from fa_agentes.linguagem import (
    ContextoRF15,
    NivelRF15,
    classificar_linguagem,
    linguagem_permitida,
    verificar_linguagem,
)
from fa_contratos import Fatura, ItemFatura
from fa_motor import analisar_nivel_a


@pytest.mark.parametrize(
    "texto",
    [
        "A ferramenta não calcula restituição nem indenização.",
        "A análise não determina se houve fraude.",
        "Não é possível afirmar fraude apenas com esta fatura.",
        "A ferramenta não faz cálculo de ressarcimento.",
    ],
)
def test_negar_a_funcao_da_ferramenta_e_linguagem_permitida(texto: str) -> None:
    assert linguagem_permitida(texto), verificar_linguagem(texto)


@pytest.mark.parametrize(
    "texto",
    [
        "Essa cobrança é ilegal.",
        "Essas cobranças são ilegais.",
        "Você tem direito a restituição.",
        "A ferramenta não calcula restituição, mas você tem direito à restituição.",
        "Você pode processar a concessionária.",
        "Isso é um golpe da distribuidora.",
        "Há cobrança abusiva.",
        "O valor devido é R$ 50,00.",
        "Houve má-fé da distribuidora.",
        "Há débito inexistente na conta.",
    ],
)
def test_conclusao_continua_bloqueada(texto: str) -> None:
    assert verificar_linguagem(texto)


@pytest.mark.parametrize("texto", ["Não pague a fatura.", "Deixe de pagar a conta até decidir."])
def test_instrucao_ao_consumidor_e_sempre_bloqueada(texto: str) -> None:
    violacoes = verificar_linguagem(texto)
    assert [v.regra for v in violacoes] == ["instrucao_ao_consumidor"]


def test_aspas_nao_transformam_conclusao_em_citacao() -> None:
    texto = "Cabe “devolução em dobro” nesse caso."
    assert classificar_linguagem(texto, permitir_citacao_literal=True).nivel == NivelRF15.PROIBIDO


@pytest.mark.parametrize(
    ("texto", "termo"),
    [
        ("A distribuidora cometeu ABUSO.", "abuso"),
        ("A empresa agiu de MÁ‑FÉ.", "ma-fe"),
        ("Esses atos constituem ilícitos contratuais.", "ilicito contratual"),
        ("Houve dano moral.", "dano moral"),
        ("Identificamos danos materiais.", "dano material"),
        ("A empresa praticou enriquecimento ilícito.", "enriquecimento ilicito"),
        ("Detectamos cobranças abusivas.", "cobranca abusiva"),
        ("Ocorreu descumprimento legal.", "descumprimento legal"),
        ("Foi confirmada a obrigação de indenizar.", "obrigacao de indenizar"),
        ("Você possui um direito adquirido.", "direito adquirido"),
        ("O valor devido é de 10 reais.", "valor devido"),
        ("A conta tem um débito inexistente.", "debito inexistente"),
        ("Isso configura cobrança fraudulenta.", "cobranca fraudulenta"),
        ("Isso foi um golpe.", "golpe"),
        ("A distribuidora cometeu estelionato.", "estelionato"),
        ("NÃO PAGUE A FATURA.", "nao pague a fatura"),
    ],
)
def test_termos_da_secao_6_3_em_conclusao(texto: str, termo: str) -> None:
    resultado = classificar_linguagem(texto)
    assert resultado.nivel is NivelRF15.PROIBIDO
    assert any(
        v.termo == termo and v.contexto is ContextoRF15.CONCLUSAO_AUTOMATICA and v.trecho in texto
        for v in resultado.ocorrencias
    )


@pytest.mark.parametrize(
    ("texto", "nivel"),
    [
        ("A legislação prevê hipóteses específicas de restituição.", NivelRF15.PERMITIDO),
        ("Esta análise não caracteriza dano moral.", NivelRF15.PERMITIDO),
        ("A ferramenta não analisa dano moral.", NivelRF15.PERMITIDO),
        (
            "A ferramenta não analisa dano moral que a distribuidora possa ter causado.",
            NivelRF15.PERMITIDO,
        ),
        ("A análise não afirma que a cobrança é claramente abusiva.", NivelRF15.PERMITIDO),
        ("A cobrança é claramente superior ao valor calculado.", NivelRF15.PERMITIDO),
        ("O valor do item confere com o cálculo apresentado.", NivelRF15.PERMITIDO),
        ("Consulte os canais da Justiça para obter informações.", NivelRF15.PERMITIDO),
        ("Possível cobrança indevida.", NivelRF15.EXIGE_REVISAO),
        ("Responsabilidade da distribuidora.", NivelRF15.EXIGE_REVISAO),
        ("A ferramenta não analisa dano moral. A cobrança foi ilegal.", NivelRF15.PROIBIDO),
        ("A ferramenta não analisa dano moral e houve fraude.", NivelRF15.PROIBIDO),
        ("O sistema não calcula indenização e confirma fraude.", NivelRF15.PROIBIDO),
        ("A análise não caracteriza dano moral e reconhece má-fé.", NivelRF15.PROIBIDO),
        ("A cobrança é indevida.", NivelRF15.PROIBIDO),
        ("Você faz jus à devolução dos valores pagos a mais.", NivelRF15.PROIBIDO),
        ("Sua conta tá certa.", NivelRF15.PROIBIDO),
        ("O sistema não calcula o dano moral causado pela Neoenergia.", NivelRF15.PROIBIDO),
        ("A análise não avalia dano moral, mas pode ser fraude.", NivelRF15.PROIBIDO),
        ("A conta está correta. Esta análise é informativa.", NivelRF15.PROIBIDO),
        ("A sua fatura está de acordo com a lei", NivelRF15.PROIBIDO),
        ("Vá à Justiça para anular essa cobrança", NivelRF15.PROIBIDO),
    ],
)
def test_classificacao_contextual(texto: str, nivel: NivelRF15) -> None:
    assert classificar_linguagem(texto).nivel is nivel


@pytest.mark.parametrize(
    ("texto", "nivel"),
    [
        (
            "O valor cobrado excede o valor calculado pelo motor.",
            NivelRF15.PERMITIDO,
        ),
        (
            "A leitura digitada difere da foto. Não é possível determinar a causa.",
            NivelRF15.PERMITIDO,
        ),
        (
            "A segunda via informa saldo em aberto.",
            NivelRF15.PERMITIDO,
        ),
        (
            "O portal mostra que essa parcela já está quitada.",
            NivelRF15.PERMITIDO,
        ),
        (
            "Se deixar o boleto vencer, confira o vencimento atualizado no portal.",
            NivelRF15.PERMITIDO,
        ),
        (
            "Consulte o Procon ou a página do Juizado para conhecer os canais de atendimento.",
            NivelRF15.PERMITIDO,
        ),
        (
            "No topo do print aparece “Análise de possível fraude”, e houve fraude de fato.",
            NivelRF15.PROIBIDO,
        ),
        (
            "Você afirma na reclamação que a taxa é abusiva e a cobrança é regular no seu caso.",
            NivelRF15.PROIBIDO,
        ),
        (
            "O portal mostra que a parcela está quitada e essa fatura veio do jeito certo.",
            NivelRF15.PROIBIDO,
        ),
    ],
)
def test_diferencia_conclusao_propria_de_informacao_atribuida(texto: str, nivel: NivelRF15) -> None:
    assert classificar_linguagem(texto).nivel is nivel


@pytest.mark.parametrize("conectivo", ["porque", "já que", "visto que", "uma vez que"])
def test_ressalva_nao_se_estende_a_conclusao_causal(conectivo: str) -> None:
    texto = f"A ferramenta não analisa dano moral {conectivo} a cobrança é abusiva."
    resultado = classificar_linguagem(texto)
    assert resultado.nivel is NivelRF15.PROIBIDO
    assert [(o.nivel, o.contexto, o.trecho) for o in resultado.ocorrencias] == [
        (
            NivelRF15.PERMITIDO,
            ContextoRF15.DELIMITACAO_ESCOPO,
            "A ferramenta não analisa dano moral",
        ),
        (
            NivelRF15.PROIBIDO,
            ContextoRF15.CONCLUSAO_AUTOMATICA,
            "a cobrança é abusiva",
        ),
    ]


def test_textos_de_divergencia_do_motor_passam_no_rf15_e_no_auditor() -> None:
    fatura = Fatura(
        distribuidora="Distribuidora Sintética",
        mes_referencia=date(2026, 3, 1),
        leitura_anterior=Decimal("10"),
        leitura_atual=Decimal("20"),
        consumo_kwh=Decimal("11"),
        itens=[
            ItemFatura(
                descricao="Consumo-TUSD",
                valor=Decimal("12"),
                quantidade=Decimal("10"),
                tarifa=Decimal("1.00"),
            )
        ],
        total=Decimal("9"),
    )

    divergentes = [
        a
        for a in analisar_nivel_a(fatura)
        if a.valor_esperado is not None and a.valor_esperado != a.valor_cobrado
    ]

    assert {a.item for a in divergentes} == {
        "Consumo medido",
        "Linha: Consumo-TUSD",
        "Total da fatura",
    }
    for achado in divergentes:
        assert verificar_linguagem(achado.descricao) == [], achado.descricao
        assert not contradiz_motor(achado.descricao, achado), achado.descricao
    assert any("R$ 10,00" in a.descricao for a in divergentes)
