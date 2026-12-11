"""A demonstração isolada do Auditor expõe o motivo da rejeição antes do fallback."""

import demonstrar_agentes as demo
import pytest


def test_decisoes_do_auditor_nos_quatro_cenarios(capsys: pytest.CaptureFixture[str]) -> None:
    assert demo.main(["--llm", "simulado"]) == 0
    primeiro, erro, fora, antigo = capsys.readouterr().out.split("\n== ")[1:]
    assert "Decisão do Auditor: aprovada" in primeiro
    assert "ren1000-art-289" in primeiro
    assert "Reprovada pelo Auditor (sem_suporte)" in erro
    assert "Decisão do Auditor: abstenção" in erro
    for bloco in (fora, antigo):
        assert "Chamadas ao Analista simulado: 0" in bloco
        assert "Decisão do Auditor: abstenção" in bloco


def test_juiz_exige_modelo_local(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc:
        demo.main(["--com-juiz"])
    assert exc.value.code == 2
    assert "--com-juiz exige --llm ollama" in capsys.readouterr().err
