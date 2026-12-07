"""Valida os prazos independentes e o cancelamento do HTTP local do Ollama."""

import asyncio
import json

import httpx2
import pytest

import fa_agentes
import fa_api.main as api_main
from fa_agentes import ClienteOllama, Orquestrador
from fa_contratos import Achado, Fatura
from fa_rag import EmbedderHash, IndiceHibrido

_FATURA = {
    "distribuidora": "Distribuidora Sintética",
    "mes_referencia": "2026-03-01",
    "leitura_anterior": "100",
    "leitura_atual": "150",
    "consumo_kwh": "50",
    "itens": [{"descricao": "Energia", "valor": "40"}],
    "total": "55",
}


def test_fila_expira_sem_executar_e_nao_reduz_o_prazo_de_execucao(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def cenario() -> None:
        vagas = asyncio.Semaphore(0)
        monkeypatch.setattr(api_main, "_VAGAS_AGENTES", vagas)
        monkeypatch.setattr(api_main, "TEMPO_MAXIMO_AGENTES_SEGUNDOS", 0.1)
        monkeypatch.setattr(api_main, "TEMPO_MAXIMO_FILA_AGENTES_SEGUNDOS", 0.01)
        fatura = Fatura.model_validate(_FATURA)
        chamadas = 0

        async def executar(_: Fatura) -> list[Achado]:
            nonlocal chamadas
            chamadas += 1
            await asyncio.sleep(0.01)
            return []

        _, _, status = await api_main._executar_agentes(fatura, executar)
        assert status == "tempo_esgotado"
        assert chamadas == 0

        monkeypatch.setattr(api_main, "TEMPO_MAXIMO_FILA_AGENTES_SEGUNDOS", 0.5)
        tarefa = asyncio.create_task(api_main._executar_agentes(fatura, executar))
        await asyncio.sleep(0.15)  # a fila aguarda mais que o orçamento de execução
        assert not tarefa.done()
        vagas.release()
        _, _, status = await tarefa
        assert status == "concluido"
        assert chamadas == 1

    asyncio.run(cenario())


def test_prazo_externo_cancela_trabalho_e_devolve_a_vaga(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def cenario() -> None:
        vagas = asyncio.Semaphore(1)
        monkeypatch.setattr(api_main, "_VAGAS_AGENTES", vagas)
        cancelada = asyncio.Event()

        async def lenta() -> None:
            try:
                await asyncio.Event().wait()
            finally:
                cancelada.set()

        with pytest.raises(TimeoutError):
            await api_main._com_vaga(lenta, 0.02)
        assert cancelada.is_set() and not vagas.locked()

    asyncio.run(cenario())


def test_ollama_lento_fecha_http_aciona_t5_e_libera_proxima_analise(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def cenario() -> None:
        vagas = asyncio.Semaphore(1)
        monkeypatch.setattr(api_main, "_VAGAS_AGENTES", vagas)
        monkeypatch.setattr(api_main, "TEMPO_MAXIMO_AGENTES_SEGUNDOS", 0.8)
        monkeypatch.setattr(api_main, "TEMPO_MAXIMO_FILA_AGENTES_SEGUNDOS", 0.05)
        desconectou = asyncio.Event()
        chats = 0

        async def ollama(leitor: asyncio.StreamReader, escritor: asyncio.StreamWriter) -> None:
            nonlocal chats
            try:
                cabecalho = (await leitor.readuntil(b"\r\n\r\n")).decode("ascii")
                dados: dict[str, object]
                if cabecalho.startswith("GET /api/tags "):
                    dados = {"models": [{"name": "teste", "digest": "digest-de-teste"}]}
                else:
                    assert cabecalho.startswith("POST /api/chat ")
                    cabecalhos = dict(
                        linha.lower().split(": ", 1)
                        for linha in cabecalho.strip().split("\r\n")[1:]
                    )
                    await leitor.readexactly(int(cabecalhos["content-length"]))
                    chats += 1
                    if chats == 1:
                        # O servidor aguarda a desconexão do cliente, sem responder ao HTTP.
                        assert await leitor.read() == b""
                        desconectou.set()
                        return
                    dados = {"message": {"content": '{"afirmacoes": []}'}}
                corpo = json.dumps(dados).encode()
                escritor.write(
                    f"HTTP/1.1 200 OK\r\nContent-Length: {len(corpo)}\r\n\r\n".encode() + corpo
                )
                await escritor.drain()
            finally:
                escritor.close()
                await escritor.wait_closed()

        async with await asyncio.start_server(ollama, "127.0.0.1") as servidor:
            assert servidor.sockets
            porta = servidor.sockets[0].getsockname()[1]
            indice = IndiceHibrido.do_corpus(embedder=EmbedderHash())
            gerador = ClienteOllama(modelo="teste", url=f"http://127.0.0.1:{porta}", timeout_s=600)
            monkeypatch.setattr(
                fa_agentes, "obter_orquestrador", lambda: Orquestrador(indice, gerador)
            )
            transporte = httpx2.ASGITransport(app=api_main.app)
            async with httpx2.AsyncClient(transport=transporte, base_url="http://teste") as cliente:
                # A resposta deve chegar no orçamento da API mesmo com 600 s no cliente.
                async with asyncio.timeout(1.6):
                    primeira = await cliente.post("/analisar", json=_FATURA)
                    await desconectou.wait()
                assert not vagas.locked()
                segunda = await cliente.post("/analisar", json=_FATURA)
            for resposta in (primeira, segunda):
                assert resposta.status_code == 200
                corpo = resposta.json()
                assert corpo["agentes"] == "concluido"
                assert any(a["nivel"] == "A" for a in corpo["achados"])
                assert any(a["nivel"] == "C" and a["citacoes"] for a in corpo["achados"])
            assert primeira.json() == segunda.json()
            assert chats == 2

    asyncio.run(cenario())
