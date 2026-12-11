"""Demonstra a decisão do Auditor sobre o rascunho do Analista nos quatro cenários da S4."""

from __future__ import annotations

import argparse
import os
import sys

from demonstrar_multiagentes import CENARIOS, analista_simulado, garantir_saida_utf8

from fa_agentes import AnalistaNormativo, Auditor, ClienteFalso, ClienteLLM, criar_cliente
from fa_rag import IndiceHibrido


def main(argv: list[str] | None = None) -> int:
    garantir_saida_utf8()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--llm", choices=("simulado", "ollama"), default="simulado")
    parser.add_argument("--com-juiz", action="store_true", help="usa o juiz local com Ollama")
    args = parser.parse_args(argv)
    if args.com_juiz and args.llm != "ollama":
        parser.error("--com-juiz exige --llm ollama")

    indice = IndiceHibrido.do_corpus()
    ambiente = {**os.environ, "FA_LLM_PROVEDOR": "ollama"}
    gerador = criar_cliente("gerador", ambiente) if args.llm == "ollama" else None
    auditor = Auditor(criar_cliente("juiz", ambiente) if args.com_juiz else None)
    print(f"Demonstração Analista e Auditor | LLM {args.llm}")
    for cenario in CENARIOS:
        cliente: ClienteLLM = gerador or ClienteFalso(
            resposta=analista_simulado(cenario.comportamento, cenario.fonte)
        )
        relatorio = AnalistaNormativo(indice, cliente).analisar(
            cenario.pergunta, data_referencia=cenario.data_referencia
        )
        resultado = auditor.auditar(relatorio)
        print(f"\n== {cenario.rotulo} ({cenario.data_referencia.isoformat()})")
        print(cenario.pergunta)
        for afirmacao in relatorio.afirmacoes:
            print(f"Proposta do Analista [{', '.join(afirmacao.ids_fontes)}] {afirmacao.texto}")
        for problema in resultado.problemas:
            print(f"Reprovada pelo Auditor ({problema.motivo.value}): {problema.detalhe}")
        if isinstance(cliente, ClienteFalso):
            print(f"Chamadas ao Analista simulado: {len(cliente.chamadas)}")
        print("Decisão do Auditor:", "abstenção" if resultado.abstencao else "aprovada")
        print(resultado.resposta.texto)
    return 0


if __name__ == "__main__":
    sys.exit(main())
