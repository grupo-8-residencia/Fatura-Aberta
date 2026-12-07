"""Sistema multiagentes do Fatura Aberta (F5): Pesquisador, Analista, Auditor e Comunicador."""

import asyncio
import os
from collections.abc import Sequence
from functools import lru_cache
from pathlib import Path

from fa_agentes.analista import (
    Afirmacao,
    AnalistaNormativo,
    RelatorioAnalise,
    consulta_do_achado,
)
from fa_agentes.auditor import (
    Auditor,
    Motivo,
    Problema,
    ResultadoAuditoria,
    contradiz_motor,
    divergente,
    para_achado,
)
from fa_agentes.comunicador import Comunicador, Mensagem, Persona
from fa_agentes.linguagem import (
    ClassificacaoRF15,
    ContextoRF15,
    NivelRF15,
    Violacao,
    classificar_linguagem,
    linguagem_permitida,
    verificar_linguagem,
)
from fa_agentes.llm import (
    ClienteFalso,
    ClienteLLM,
    ClienteOllama,
    RespostaLLM,
    criar_cliente,
    criar_cliente_servico,
    metadados_rodada,
)
from fa_agentes.openrouter import RedatorCorpusOpenRouter
from fa_agentes.orquestrador import (
    Origem,
    Orquestrador,
    Passo,
    RespostaFaturaPergunta,
    RespostaPergunta,
    ResultadoFatura,
)
from fa_agentes.pesquisador import Evidencias, MotivoAbstencao, Pesquisador
from fa_agentes.pipeline import responder_com_auditoria
from fa_contratos import Achado, Fatura
from fa_rag import EmbedderHash, IndiceHibrido

__version__ = "0.1.0"
FRENTE = "F5"


@lru_cache(maxsize=1)
def obter_orquestrador() -> Orquestrador:
    """Inicializa o corpus e o perfil de geração uma vez por processo."""
    caminho = os.environ.get("FA_RAG_ARQUIVO_VETORES")
    arquivo_vetores = Path(caminho) if caminho else None
    if os.environ.get("FA_LLM_PROVEDOR", "falso").lower() == "openrouter":
        # A recuperação fica local mesmo com configuração antiga de embeddings via Ollama.
        indice = IndiceHibrido.do_corpus(embedder=EmbedderHash(), arquivo_vetores=arquivo_vetores)
        chave = os.environ.get("OPENROUTER_API_KEY", "").strip()
        redator = RedatorCorpusOpenRouter(chave, indice.documentos) if chave else None
        return Orquestrador(indice, ClienteFalso(registrar_chamadas=False), redator_publico=redator)

    indice = IndiceHibrido.do_corpus(arquivo_vetores=arquivo_vetores)
    return Orquestrador(indice, criar_cliente_servico(os.environ))


async def analisar_com_agentes(
    fatura: Fatura, achados_motor: Sequence[Achado] | None = None
) -> list[Achado]:
    """Explica, com norma citada, os itens que o motor marcou como divergentes ou sem dados.

    Não altera o nível A: devolve só achados de nível C (explicação com norma citada ou abstenção).
    O nível B (tabela da ANEEL) não é gerado aqui. Sem os achados do motor não há o que explicar.
    """
    if not achados_motor:
        return []
    resultado = await asyncio.to_thread(
        obter_orquestrador().analisar_fatura, fatura, achados_motor=list(achados_motor)
    )
    return list(resultado.explicacoes)


__all__ = [
    "Comunicador",
    "Evidencias",
    "Mensagem",
    "MotivoAbstencao",
    "Orquestrador",
    "Origem",
    "Passo",
    "Persona",
    "Pesquisador",
    "RespostaFaturaPergunta",
    "RespostaPergunta",
    "ResultadoFatura",
    "contradiz_motor",
    "divergente",
    "obter_orquestrador",
    "Afirmacao",
    "AnalistaNormativo",
    "Auditor",
    "Motivo",
    "Problema",
    "RelatorioAnalise",
    "ResultadoAuditoria",
    "consulta_do_achado",
    "para_achado",
    "responder_com_auditoria",
    "ClienteFalso",
    "ClienteLLM",
    "ClienteOllama",
    "ClassificacaoRF15",
    "ContextoRF15",
    "NivelRF15",
    "FRENTE",
    "RespostaLLM",
    "Violacao",
    "analisar_com_agentes",
    "classificar_linguagem",
    "criar_cliente",
    "linguagem_permitida",
    "metadados_rodada",
    "verificar_linguagem",
]
