"""A demonstração do sistema multiagentes roda offline e mostra os cinco cenários."""

from __future__ import annotations

import demonstrar_multiagentes as demo
import pytest


def test_demo_offline_mostra_os_quatro_agentes_e_os_cinco_cenarios(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert demo.main(["--llm", "simulado"]) == 0
    saida = capsys.readouterr().out
    for agente in ("Pesquisador", "Analista", "Auditor", "Comunicador", "Motor"):
        assert f"[{agente}" in saida
    blocos = saida.split("== ")[1:]
    assert len(blocos) == 5
    assert "Origem da resposta: analista_auditado" in blocos[0]
    assert "barrou o rascunho" in blocos[1] and "pesquisador_extrativo" in blocos[1]
    assert "Origem da resposta: abstencao" in blocos[2]
    assert "nenhum vigente na data" in blocos[3]
    assert "Veredito do motor: diverge_A" in blocos[4]
    assert "Minuta de pedido de esclarecimento" in blocos[4]


@pytest.mark.parametrize("persona", ["celina", "rafael", "marcia"])
def test_demo_aceita_uma_persona(persona: str, capsys: pytest.CaptureFixture[str]) -> None:
    assert demo.main(["--persona", persona]) == 0
    assert f"persona: {persona}" in capsys.readouterr().out


def test_saida_cp1252_passa_a_utf8_sem_perder_os_caracteres() -> None:
    import io

    bruto = io.BytesIO()
    fluxo = io.TextIOWrapper(bruto, encoding="cp1252")
    demo.garantir_saida_utf8(fluxo)
    fluxo.write("Pesquisador → Analista, informação")
    fluxo.flush()
    assert bruto.getvalue().decode("utf-8") == "Pesquisador → Analista, informação"


def test_saida_utf8_nao_e_trocada() -> None:
    import io

    fluxo = io.TextIOWrapper(io.BytesIO(), encoding="utf-8", errors="strict")
    demo.garantir_saida_utf8(fluxo)
    assert fluxo.encoding == "utf-8"


def test_demo_roda_em_console_cp1252_sem_pythonutf8() -> None:
    """Reproduz o console do Windows (cp1252) em qualquer sistema, sem PYTHONUTF8=1 (#187)."""
    import os
    import subprocess
    import sys
    from pathlib import Path

    script = Path(__file__).resolve().parents[2] / "scripts" / "demonstrar_multiagentes.py"
    ambiente = {**os.environ, "PYTHONIOENCODING": "cp1252", "PYTHONUTF8": "0"}
    r = subprocess.run(
        [sys.executable, str(script), "--persona", "celina"],
        capture_output=True,
        env=ambiente,
        timeout=120,
    )
    assert r.returncode == 0, r.stderr.decode("utf-8", "replace")[-500:]
    assert "Pesquisador → Analista" in r.stdout.decode("utf-8")
