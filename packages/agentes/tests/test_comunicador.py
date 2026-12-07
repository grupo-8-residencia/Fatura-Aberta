"""Comunicação da ausência de divergências e da abstenção (Pergunta 07)."""

from decimal import Decimal

import pytest

from fa_agentes import Comunicador, Persona
from fa_contratos import Achado, Nivel

CONFERIDO = Achado(
    item="Total da fatura",
    nivel=Nivel.A,
    descricao="A soma dos itens coincide com o total informado.",
    valor_esperado=Decimal("15"),
    valor_cobrado=Decimal("15"),
)
SEM_DADOS = Achado(
    item="Consumo medido",
    nivel=Nivel.A,
    descricao="Falta a leitura anterior para conferir o consumo.",
    abstencao=True,
)


@pytest.mark.parametrize("persona", tuple(Persona))
@pytest.mark.parametrize("achados", [(), (CONFERIDO,), (SEM_DADOS,), (CONFERIDO, SEM_DADOS)])
def test_ausencia_de_divergencia_nao_chancela_a_fatura(
    persona: Persona, achados: tuple[Achado, ...]
) -> None:
    msg = Comunicador().comunicar_fatura(persona, achados_motor=achados, explicacoes=())

    assert "a sua conta está certa" not in msg.texto.casefold()
    assert msg.adaptada
    if SEM_DADOS in achados:
        assert SEM_DADOS.descricao in msg.texto
    if persona is Persona.CELINA:
        if CONFERIDO in achados:
            assert "nos itens conferidos" in msg.texto
            assert "apenas as checagens realizadas" in msg.texto
        else:
            assert "Não foi possível concluir a conferência" in msg.texto
            assert "Não encontramos divergências" not in msg.texto
