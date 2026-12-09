"""Orquestrador do sistema multiagentes (S4): Pesquisador → Analista → Auditor → Comunicador.

Duas tarefas:

- ``responder_pergunta``: pergunta regulatória com data de referência;
- ``analisar_fatura``: o motor determinístico decide o veredito de cada item; para os itens que
  divergem ou ficam sem dados, os agentes buscam e explicam a norma aplicável.

Política T5 ("LLM como redator restrito"): a decisão nunca é do LLM. O Pesquisador decide se há
evidência; o motor decide o veredito; o Analista só redige; o Auditor aprova ou barra. Se o
Auditor barrar o rascunho, o usuário recebe a resposta extrativa do Pesquisador (trechos
literais), em vez de abstenção, e o rastro registra o porquê. Assim o fluxo nunca responde menos
do que o RAG extrativo (T2), que foi o vencedor da S3.

Cada passo vira um ``Passo`` no ``rastro``: é o registro da colaboração entre os agentes, usado
na demonstração, na API e na documentação.
"""

from __future__ import annotations

import re
import time
import unicodedata
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import date
from typing import Literal

from fa_agentes.analista import AnalistaNormativo, RelatorioAnalise, consulta_do_achado
from fa_agentes.auditor import Auditor, Problema, achado_normativo, divergente
from fa_agentes.comunicador import Comunicador, Mensagem, Persona, texto_so_referencias
from fa_agentes.linguagem import trechos_normativos, verificar_linguagem
from fa_agentes.llm import ClienteLLM
from fa_agentes.observabilidade import registrar_evento
from fa_agentes.openrouter import RedatorCorpusOpenRouter
from fa_agentes.pesquisador import Evidencias, Pesquisador
from fa_contratos import Achado, Citacao, Fatura, Nivel
from fa_rag import IndiceHibrido
from fa_rag.prazos import em_execucao_agentes, verificar_prazo_agentes
from fa_rag.sintese import LIMIAR_PADRAO, Resposta

Motor = Callable[[Fatura], list[Achado]]


class Origem:
    """De onde veio a resposta entregue ao usuário."""

    ANALISTA_AUDITADO = "analista_auditado"
    PESQUISADOR_EXTRATIVO = "pesquisador_extrativo"
    ABSTENCAO = "abstencao"


@dataclass(frozen=True, slots=True)
class Passo:
    agente: str
    acao: str
    detalhe: str
    duracao_s: float


@dataclass(slots=True)
class _PassoEmCurso:
    origem: Literal["llm", "fallback_t5"]
    detalhe: list[str] = field(default_factory=list)
    timeout: bool = False

    def append(self, detalhe: str) -> None:
        self.detalhe.append(detalhe)


@dataclass(slots=True)
class Rastro:
    passos: list[Passo] = field(default_factory=list)
    llm_expirou: bool = False

    @contextmanager
    def passo(
        self, agente: str, acao: str, *, origem: Literal["llm", "fallback_t5"] = "fallback_t5"
    ) -> Iterator[_PassoEmCurso]:
        """Mede o passo e publica somente metadados técnicos."""
        atual = _PassoEmCurso(origem)
        inicio = time.perf_counter()
        falha = ""
        try:
            verificar_prazo_agentes()
            yield atual
        except Exception as erro:
            falha = type(erro).__name__
            atual.timeout = isinstance(erro, TimeoutError)
            raise
        finally:
            duracao = time.perf_counter() - inicio
            registrar_evento(
                "agente",
                agente=agente,
                acao=acao,
                status="erro" if falha else "ok",
                erro=falha,
                duracao_ms=round(duracao * 1000, 2),
                origem=atual.origem,
                timeout=atual.timeout,
            )
            self.passos.append(Passo(agente, acao, "; ".join(atual.detalhe), round(duracao, 4)))


@dataclass(frozen=True, slots=True)
class RespostaPergunta:
    pergunta: str
    data_referencia: date
    resposta: Resposta
    origem: str
    afirmacoes: tuple[tuple[str, tuple[Citacao, ...]], ...]
    problemas: tuple[Problema, ...]
    motivo_abstencao: str
    mensagem: Mensagem
    rastro: tuple[Passo, ...]
    trechos_literais: tuple[str, ...] = ()

    @property
    def abstencao(self) -> bool:
        return self.resposta.abstencao


@dataclass(frozen=True, slots=True)
class ResultadoFatura:
    veredito: str
    achados_motor: tuple[Achado, ...]
    explicacoes: tuple[Achado, ...]
    origens: dict[str, str]
    mensagem: Mensagem
    rastro: tuple[Passo, ...]
    motivos_auditor: dict[str, tuple[str, ...]] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class RespostaFaturaPergunta:
    """Resposta única para uma pergunta em texto sobre uma fatura confirmada."""

    pergunta: str
    resposta: Resposta
    origem: str
    achados_motor: tuple[Achado, ...]
    achados_relevantes: tuple[Achado, ...]
    campos_usados: dict[str, str]
    motivo_abstencao: str
    mensagem: Mensagem
    rastro: tuple[Passo, ...]
    trechos_literais: tuple[str, ...] = ()

    @property
    def abstencao(self) -> bool:
        return self.resposta.abstencao


MOTIVO_DADOS_INSUFICIENTES = "dados_insuficientes"

# Palavras da pergunta -> item do motor a que se referem (comparação sem acento, minúscula).
_TEMAS_ITEM: dict[str, tuple[str, ...]] = {
    "Consumo medido": ("consumo", "leitura", "leituras", "medidor", "kwh"),
    "Total da fatura": ("total", "soma", "somam", "pagar", "valor"),
    "ICMS": ("icms", "imposto", "aliquota"),
    "Parcela até 80 kWh": ("80", "parcela", "isencao", "faixa"),
    "Linha": ("linha", "linhas", "item", "itens", "duplicada", "duplicado", "cobrada"),
}
_TEMAS_CONSUMO = frozenset(_TEMAS_ITEM["Consumo medido"]) - {"kwh"}
_TERMOS_CONFERENCIA_GERAL = frozenset(
    {
        "confere",
        "conferem",
        "erro",
        "erros",
        "diverge",
        "divergem",
        "divergencia",
        "divergencias",
        "certa",
        "certo",
        "correta",
        "correto",
        "calculo",
        "calculado",
    }
)


def _sem_acento(texto: str) -> str:
    base = unicodedata.normalize("NFKD", texto)
    return "".join(c for c in base if not unicodedata.combining(c)).lower()


def _palavras(texto: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", _sem_acento(texto)))


def _brl(valor: object) -> str:
    return f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _decimal_limpo(valor: object) -> str:
    """Formata Decimal removendo zeros artificiais além da segunda casa decimal."""
    texto = f"{valor:f}" if hasattr(valor, "as_tuple") else str(valor)
    if "." not in texto:
        return texto
    inteiro, frac = texto.split(".", 1)
    if len(frac) <= 2:
        return texto
    enxuto = frac.rstrip("0")
    if len(enxuto) < 2:
        enxuto = frac[:2]
    return f"{inteiro}.{enxuto}" if enxuto else inteiro


def _campos_da_fatura(fatura: Fatura) -> dict[str, str]:
    campos = {
        "mes_referencia": f"{fatura.mes_referencia:%m/%Y}",
        "consumo_kwh": f"{fatura.consumo_kwh:f}",
        "total": f"{fatura.total:f}",
    }
    if fatura.medidores:
        campos["quantidade_medidores"] = str(len(fatura.medidores))
        if len(fatura.medidores) == 1:
            medidor = fatura.medidores[0]
            campos["leitura_anterior"] = f"{medidor.leitura_anterior:f}"
            campos["leitura_atual"] = f"{medidor.leitura_atual:f}"
            campos["constante_medidor"] = f"{medidor.constante:f}"
    else:
        if fatura.leitura_anterior is not None:
            campos["leitura_anterior"] = f"{fatura.leitura_anterior:f}"
        if fatura.leitura_atual is not None:
            campos["leitura_atual"] = f"{fatura.leitura_atual:f}"
    if fatura.bandeira:
        campos["bandeira"] = fatura.bandeira
    if fatura.aliquota_icms is not None:
        campos["aliquota_icms"] = f"{fatura.aliquota_icms:f}"
    if fatura.base_icms is not None:
        campos["base_icms"] = f"{fatura.base_icms:f}"
    if fatura.valor_icms is not None:
        campos["valor_icms"] = f"{fatura.valor_icms:f}"
    return campos


def _itens_tarifarios(pergunta: str, palavras: set[str]) -> set[str]:
    itens: set[str] = set()
    if palavras & {"bandeira", "bandeiras"}:
        itens.add("Bandeira tarifária")
    # TE também é um pronome em português. Aceita a sigla ou um termo tarifário explícito.
    if (
        "tusd" in palavras
        or re.search(r"\bTE\b", pergunta)
        or (palavras & {"tarifa", "tarifas"} and not itens and "social" not in palavras)
    ):
        itens.add("Tarifa TUSD+TE")
    return itens


def _relevantes(palavras: set[str], achados: Sequence[Achado]) -> list[Achado]:
    """Achados internos da fatura que tratam dos termos da pergunta."""
    alvo = {item for item, termos in _TEMAS_ITEM.items() if palavras & set(termos)}
    achou = [a for a in achados if any(a.item.startswith(t) for t in alvo)]
    if achou:
        return achou
    pendentes = [a for a in achados if divergente(a) or a.abstencao]
    return pendentes or list(achados)


def _afirmacoes_extrativas(r: Resposta) -> tuple[tuple[str, tuple[Citacao, ...]], ...]:
    """Cada linha "- ato, dispositivo: “trecho”" da resposta extrativa vira uma afirmação."""
    saida: list[tuple[str, tuple[Citacao, ...]]] = []
    linhas = [x for x in r.texto.splitlines() if x.startswith("- ")]
    for linha, c in zip(linhas, r.citacoes, strict=False):
        trecho = linha.split(": ", 1)[1] if ": " in linha else linha[2:]
        saida.append((trecho.strip(), (c,)))
    return tuple(saida)


class Orquestrador:
    """Coordena os quatro agentes; o motor determinístico entra como dependência injetada."""

    def __init__(
        self,
        indice: IndiceHibrido,
        gerador: ClienteLLM,
        *,
        juiz: ClienteLLM | None = None,
        motor: Motor | None = None,
        limiar: float = LIMIAR_PADRAO,
        top_k: int = 5,
        redator_publico: RedatorCorpusOpenRouter | None = None,
    ) -> None:
        self.pesquisador = Pesquisador(indice, limiar=limiar, top_k=top_k)
        self.analista = AnalistaNormativo(
            indice, gerador, limiar=limiar, top_k=top_k, redator_publico=redator_publico
        )
        self.auditor = Auditor(juiz)
        self.comunicador = Comunicador()
        self.motor = motor

    # ------------------------------------------------------------------ núcleo

    def _resolver(
        self,
        consulta: str,
        data_referencia: date,
        rastro: Rastro,
        achado: Achado | None = None,
        *,
        resumir_norma_publica: bool = False,
        pergunta_fatura: str | None = None,
    ) -> tuple[
        Resposta, str, tuple[tuple[str, tuple[Citacao, ...]], ...], tuple[Problema, ...], Evidencias
    ]:
        with rastro.passo("Pesquisador", "buscar_com_citacao") as d:
            ev = self.pesquisador.buscar_com_citacao(consulta, data_referencia=data_referencia)
            registrar_evento(
                "rag",
                ids_fontes=[doc.id for doc in ev.dispositivos],
                abstencao=ev.abstencao,
                motivo=ev.motivo_abstencao,
            )
            d.append(f"{len(ev.dispositivos)} dispositivo(s) vigente(s)")
            if ev.dispositivos:
                d.append(
                    ", ".join(
                        f"{x.id} ({s})" for x, s in zip(ev.dispositivos, ev.scores, strict=True)
                    )
                )
            else:
                d.append(f"abstenção: {ev.motivo_abstencao}")
        if ev.abstencao:
            return ev.resposta_extrativa, Origem.ABSTENCAO, (), (), ev
        usa_redator_publico = (
            resumir_norma_publica and self.analista.redator_publico is not None and achado is None
        )
        usa_llm = not rastro.llm_expirou and (
            self.analista.cliente.provedor != "falso" or usa_redator_publico
        )
        with rastro.passo("Analista", "redigir", origem="llm" if usa_llm else "fallback_t5") as d:
            relatorio = None
            if not rastro.llm_expirou:
                try:
                    relatorio = self.analista.redigir(
                        ev,
                        achado=achado,
                        resumir_norma_publica=resumir_norma_publica,
                        pergunta_fatura=pergunta_fatura,
                    )
                except TimeoutError:
                    if not em_execucao_agentes():
                        raise
                    rastro.llm_expirou = True
                    d.timeout = True
                    d.origem = "fallback_t5"
                    d.append("tempo esgotado na redação; segue a síntese extrativa")
            if relatorio is None:
                relatorio = RelatorioAnalise(ev.consulta, ev.data_referencia, ev.dispositivos, ())
            if usa_redator_publico and not relatorio.afirmacoes:
                d.origem = "fallback_t5"
            d.append(f"{len(relatorio.afirmacoes)} afirmação(ões) proposta(s)")
        with rastro.passo(
            "Auditor", "auditar", origem="llm" if self.auditor.juiz is not None else "fallback_t5"
        ) as d:
            auditoria = self.auditor.auditar(relatorio, achado=achado)
            if auditoria.abstencao:
                motivos = sorted({p.motivo.value for p in auditoria.problemas}) or ["sem afirmação"]
                d.append(f"barrou o rascunho: {', '.join(motivos)}")
                regras = {
                    f"N{p.rf15.nivel.value}/{p.rf15.regra}" for p in auditoria.problemas if p.rf15
                }
                if regras:
                    d.append(f"RF-15: {', '.join(sorted(regras))}")
            else:
                d.append(f"aprovou {len(auditoria.afirmacoes_aprovadas)} afirmação(ões)")
        if not auditoria.abstencao:
            afirm = tuple((a.texto, a.citacoes) for a in auditoria.afirmacoes_aprovadas)
            return auditoria.resposta, Origem.ANALISTA_AUDITADO, afirm, auditoria.problemas, ev
        extr = ev.resposta_extrativa
        literais = trechos_normativos(extr.texto, ev.dispositivos)
        bloqueios = verificar_linguagem(extr.texto, trechos_literais=literais)
        if bloqueios:
            # Fallback dentro do T5 quando o trecho não pode ser certificado como literal.
            extr = Resposta(
                texto_so_referencias(extr.citacoes), extr.citacoes, False, extr.ids_fontes
            )
            nota = (
                "usa a referência do Pesquisador sem transcrever (RF-15: "
                + ", ".join(sorted({v.regra for v in bloqueios}))
                + ")"
            )
        else:
            nota = "usa a resposta extrativa do Pesquisador"
        rastro.passos.append(Passo("Orquestrador", "fallback", nota, 0.0))
        return (
            extr,
            Origem.PESQUISADOR_EXTRATIVO,
            _afirmacoes_extrativas(extr),
            auditoria.problemas,
            ev,
        )

    # ------------------------------------------------------------------ tarefas

    def responder_pergunta(
        self, pergunta: str, *, data_referencia: date, persona: Persona | str = Persona.MARCIA
    ) -> RespostaPergunta:
        rastro = Rastro()
        resposta, origem, afirm, problemas, ev = self._resolver(
            pergunta, data_referencia, rastro, resumir_norma_publica=True
        )
        literais = trechos_normativos(resposta.texto, ev.dispositivos)
        with rastro.passo("Comunicador", f"adaptar para {Persona(persona).value}") as d:
            msg = self.comunicador.comunicar_resposta(
                persona,
                pergunta=pergunta,
                afirmacoes=afirm,
                texto_original=resposta.texto,
                abstencao=resposta.abstencao,
                motivo_abstencao=ev.motivo_abstencao,
                data_referencia=data_referencia,
                trechos_literais=literais,
            )
            d.append("adaptada" if msg.adaptada else f"sem adaptação ({msg.motivo})")
        return RespostaPergunta(
            pergunta, data_referencia, resposta, origem, afirm, problemas,
            ev.motivo_abstencao, msg, tuple(rastro.passos), literais,
        )  # fmt: skip

    def analisar_fatura(
        self,
        fatura: Fatura,
        *,
        persona: Persona | str = Persona.MARCIA,
        max_itens: int = 3,
        achados_motor: Sequence[Achado] | None = None,
    ) -> ResultadoFatura:
        """Motor decide; agentes explicam até ``max_itens`` itens divergentes ou sem dados."""
        rastro = Rastro()
        if achados_motor is None:
            if self.motor is None:
                raise ValueError("Orquestrador sem motor: informe motor= ou achados_motor=")
            with rastro.passo("Motor", "analisar_nivel_a") as d:
                achados_motor = self.motor(fatura)
                d.append(f"{len(achados_motor)} achado(s)")
        achados = tuple(achados_motor)
        veredito = "diverge_A" if any(divergente(a) for a in achados) else "confere"
        rastro.passos.append(Passo("Motor", "veredito", veredito, 0.0))
        candidatos = [a for a in achados if divergente(a) or a.abstencao]
        alvo = candidatos[:max_itens]
        if len(candidatos) > max_itens:
            sem = ", ".join(a.item for a in candidatos[max_itens:])
            rastro.passos.append(
                Passo("Orquestrador", "limite", f"sem explicação (limite {max_itens}): {sem}", 0.0)
            )
        explicacoes: list[Achado] = []
        origens: dict[str, str] = {}
        motivos: dict[str, tuple[str, ...]] = {}
        for a in alvo:
            data_consulta = date.today()
            resposta, origem, _, problemas, ev = self._resolver(
                consulta_do_achado(a), fatura.mes_referencia, rastro, achado=a
            )
            origens[a.item] = origem
            motivos[a.item] = tuple(sorted({p.motivo.value for p in problemas}))
            descricao = (
                "Sem dispositivo vigente no corpus que trate deste item "
                f"({ev.motivo_abstencao}); cabe pedido de esclarecimento."
                if resposta.abstencao
                else None
            )
            regra_extrativa = (
                "C: resposta extrativa do corpus normativo (T5)"
                if origem == Origem.PESQUISADOR_EXTRATIVO
                else None
            )
            explicacoes.append(
                achado_normativo(
                    a.item,
                    resposta,
                    data_consulta=data_consulta,
                    regra_aplicada=regra_extrativa,
                    descricao=descricao,
                )
            )
        with rastro.passo("Comunicador", f"adaptar para {Persona(persona).value}") as d:
            msg = self.comunicador.comunicar_fatura(
                persona, achados_motor=achados, explicacoes=explicacoes
            )
            d.append("adaptada" if msg.adaptada else f"sem adaptação ({msg.motivo})")
        return ResultadoFatura(
            veredito, achados, tuple(explicacoes), origens, msg, tuple(rastro.passos), motivos
        )

    def responder_sobre_fatura(
        self,
        pergunta: str,
        fatura: Fatura,
        *,
        achados_motor: Sequence[Achado] | None = None,
        persona: Persona | str = Persona.MARCIA,
    ) -> RespostaFaturaPergunta:
        """Uma só análise: campos confirmados da fatura + achados do motor + pergunta em texto.

        O motor decide os fatos; a norma citada vem do fluxo Pesquisador → Analista → Auditor; e
        se faltar dado para sustentar a resposta, o sistema se abstém dizendo o que falta.
        """
        persona = Persona(persona)
        rastro = Rastro()
        if achados_motor is None:
            if self.motor is None:
                raise ValueError("Orquestrador sem motor: informe motor= ou achados_motor=")
            with rastro.passo("Motor", "analisar_nivel_a") as d:
                achados_motor = self.motor(fatura)
                d.append(f"{len(achados_motor)} achado(s)")
        achados = tuple(achados_motor)
        nivel_a = [a for a in achados if a.nivel == Nivel.A]
        nivel_b = [a for a in achados if a.nivel == Nivel.B]
        if not rastro.passos:
            rastro.passos.append(
                Passo("Motor", "analisar_nivel_a", f"{len(nivel_a)} achado(s)", 0.0)
            )
        if nivel_b:
            rastro.passos.append(
                Passo("Motor", "analisar_nivel_b", f"{len(nivel_b)} achado(s)", 0.0)
            )
        veredito = "diverge_A" if any(divergente(a) for a in nivel_a) else "confere"
        rastro.passos.append(Passo("Motor", "veredito", veredito, 0.0))
        campos = _campos_da_fatura(fatura)
        palavras = _palavras(pergunta)
        itens_tarifarios = _itens_tarifarios(pergunta, palavras)
        tem_tema_fatura = (
            bool(itens_tarifarios)
            or any(palavras & set(termos) for termos in _TEMAS_ITEM.values())
            or bool(palavras & _TERMOS_CONFERENCIA_GERAL)
        )
        if itens_tarifarios:
            relevantes = [a for a in nivel_b if a.item in itens_tarifarios]
        else:
            relevantes = _relevantes(palavras, nivel_a)
        rastro.passos.append(
            Passo("Orquestrador", "selecionar", ", ".join(a.item for a in relevantes), 0.0)
        )

        faltam: list[str] = []
        fontes_tabela = tuple(
            dict.fromkeys(
                c
                for a in relevantes
                if a.nivel == Nivel.B
                for c in a.citacoes
                if c.vigente_em(fatura.mes_referencia)
            )
        )
        if not itens_tarifarios and palavras & _TEMAS_CONSUMO and not fatura.medidores:
            faltam = [
                nome
                for nome in ("leitura_anterior", "leitura_atual")
                if getattr(fatura, nome) is None
            ]
        sem_dados = tem_tema_fatura and (bool(faltam) or all(a.abstencao for a in relevantes))
        if sem_dados:
            detalhes = [f"{a.item}: {a.descricao}" for a in relevantes if a.abstencao]
            if faltam:
                detalhes.insert(0, f"campos ausentes na fatura confirmada: {', '.join(faltam)}")
            if itens_tarifarios:
                motivo = "conferencia_tarifaria_inconclusiva"
                texto = (
                    " ".join(detalhes)
                    or "Não há conferência tarifária disponível para esta fatura."
                )
            else:
                motivo = MOTIVO_DADOS_INSUFICIENTES
                texto = (
                    "Dados insuficientes para responder com segurança. "
                    + " ".join(detalhes)
                    + " Confirme ou complete esses campos e envie a pergunta de novo."
                )
            rastro.passos.append(Passo("Orquestrador", "abstencao", motivo, 0.0))
            resp = Resposta(texto, fontes_tabela, True)
            msg = Mensagem(persona, texto, fontes_tabela, adaptada=False, motivo=motivo)
            return RespostaFaturaPergunta(
                pergunta, resp, Origem.ABSTENCAO, achados, tuple(relevantes), campos,
                motivo, msg, tuple(rastro.passos),
            )  # fmt: skip

        if tem_tema_fatura:
            principal = next((a for a in relevantes if divergente(a)), relevantes[0])
            consulta_norma = f"{pergunta}. {consulta_do_achado(principal)}"
            achado_consulta: Achado | None = principal
        else:
            consulta_norma = pergunta
            achado_consulta = None

        norma, origem, _, _, ev = self._resolver(
            consulta_norma,
            fatura.mes_referencia,
            rastro,
            achado=achado_consulta,
            pergunta_fatura=pergunta,
        )
        if not tem_tema_fatura and norma.abstencao:
            rastro.passos.append(Passo("Orquestrador", "abstencao", ev.motivo_abstencao, 0.0))
            msg = Mensagem(
                persona,
                norma.texto,
                (),
                adaptada=False,
                motivo=ev.motivo_abstencao,
            )
            return RespostaFaturaPergunta(
                pergunta, norma, Origem.ABSTENCAO, achados, (), campos,
                ev.motivo_abstencao, msg, tuple(rastro.passos),
            )  # fmt: skip
        eco = (
            pergunta
            if not verificar_linguagem(pergunta)
            else "[omitida: contém termo fora da linguagem permitida]"
        )
        linhas = [
            f"Pergunta recebida: “{eco}”",
            "Dados da fatura confirmada: "
            f"mês {campos['mes_referencia']}, consumo {_decimal_limpo(fatura.consumo_kwh)} kWh, "
            f"total R$ {_brl(fatura.total)}.",
            "Conferência do motor determinístico:",
        ]
        for a in relevantes:
            extra = ""
            if a.valor_esperado is not None and a.valor_cobrado is not None:
                esp = _decimal_limpo(a.valor_esperado)
                cob = _decimal_limpo(a.valor_cobrado)
                extra = f" (calculado: {esp}; informado: {cob})"
            linhas.append(f"- {a.item}: {a.descricao}{extra}")
        abstem_norma = norma.abstencao
        if abstem_norma:
            linhas.append(
                "Fundamentação normativa: sem dispositivo vigente no corpus para este ponto "
                f"({ev.motivo_abstencao}); cabe pedido de esclarecimento à distribuidora."
            )
        else:
            linhas.append(f"Fundamentação normativa:\n{norma.texto}")
        texto = "\n".join(linhas)
        citacoes = tuple(dict.fromkeys((*fontes_tabela, *norma.citacoes)))
        resp = Resposta(texto, citacoes, False, norma.ids_fontes)
        with rastro.passo("Comunicador", f"compor para {persona.value}") as d:
            msg = Mensagem(persona, texto, citacoes, adaptada=False, motivo="")
            d.append("resposta combinada: fatura confirmada + motor + norma")
        return RespostaFaturaPergunta(
            pergunta, resp, origem, achados, tuple(relevantes), campos,
            ev.motivo_abstencao if abstem_norma else "", msg, tuple(rastro.passos),
            trechos_normativos(norma.texto, ev.dispositivos),
        )  # fmt: skip
