"""Layout da fatura da Neoenergia Brasília (B1), com os rótulos vistos em faturas reais.

Os padrões abaixo foram conferidos em um PDF real com texto (2ª via, 08/2026). As demais faturas
da amostra são fotos e dependem da leitura por imagem (#40). Pontos do layout que o parser trata:

- o valor vem *abaixo* do rótulo (`REF:MÊS/ANO` e depois `08/2026`);
- no topo, "LEITURA ANTERIOR/ATUAL" são datas; as leituras do medidor estão na tabela do rodapé,
  numa ou mais linhas "Energia Ativa";
- crédito aparece com o sinal no fim (`0,88-`);
- a classificação ("B1 RESIDENCIAL") e a distribuidora identificam se a fatura está no escopo.

Sem amostra anterior a maio/2026 na coleta de faturas reais (F1), o parser opera com o layout
único Neoenergia B1 (a partir de maio/2026). Caso faturas anteriores sejam adicionadas em coletas
futuras, um novo Layout poderá ser registrado aqui.
"""

import re
from dataclasses import dataclass
from datetime import date

CORTE_NOVO_LAYOUT = date(2026, 5, 1)

_NUM = r"[\d.]+,\d+"
_COR_BANDEIRA = (
    r"(?:verde|amarela|escassez[ \t]+h[íi]drica|"
    r"vermelha(?:[ \t]+(?:patamar[ \t]+|p[ \t]*)?[12](?![.,]?\d))?"
    r"(?![ \t]+(?:patamar\b|p[ \t]*\d)))\b"
)

# O mês de referência é lido antes de escolher o layout, então o padrão é comum.
MES_REFERENCIA = re.compile(r"(?i)REF:?\s*M[ÊE]S\s*/\s*ANO\s*(\d{1,2})/(\d{4})")


@dataclass(frozen=True)
class Layout:
    """Expressões que localizam cada campo do contrato `Fatura`. Nenhuma captura dado pessoal."""

    nome: str
    grupo: re.Pattern[str]
    medidor: re.Pattern[str]
    bandeira: re.Pattern[str]
    bandeira_item: re.Pattern[str]
    icms: re.Pattern[str]
    total: re.Pattern[str]


LAYOUT_NEOENERGIA_B1 = Layout(
    nome="neoenergia-b1",
    grupo=re.compile(r"(?i)CLASSIFICA[ÇC][ÃA]O:\s*(B\d)\b"),
    # Grupos: leitura anterior, leitura atual, constante do medidor, consumo (kWh).
    medidor=re.compile(
        rf"(?im)^[ \t]*\d+[ \t]+Energia[ \t]+Ativa\b[^\n\d]*?({_NUM})[ \t]+({_NUM})"
        rf"[ \t]+(\d+(?:,\d+)?)[ \t]+({_NUM})[ \t]*$"
    ),
    bandeira=re.compile(rf"(?i)bandeira\s+em\s+vigor\s+[ée]\s+a\s+({_COR_BANDEIRA})"),
    # O grupo pode ficar vazio se a cobrança existir, mas a modalidade estiver ilegível.
    bandeira_item=re.compile(
        rf"(?im)^[ \t]*Acr[ée]s(?:cimo)?\.?[ \t]*(?:de[ \t]+)?Band(?:eira)?\b\.?"
        rf"(?:[ \t]+({_COR_BANDEIRA}))?"
    ),
    # Linha da tabela de tributos: "ICMS  <base>  <alíquota %>  <valor>".
    icms=re.compile(rf"(?m)^[ \t]*ICMS[ \t]+({_NUM})[ \t]+(\d+,\d+)[ \t]+({_NUM})[ \t]*$"),
    total=re.compile(rf"(?i)TOTAL\s+A\s+PAGAR\s*R?\$?\s*({_NUM})"),
)


def escolher_layout(mes_referencia: date) -> Layout:
    """Layout para o mês de referência.

    Opera com o layout único Neoenergia B1 (a partir de maio/2026).
    """
    return LAYOUT_NEOENERGIA_B1
