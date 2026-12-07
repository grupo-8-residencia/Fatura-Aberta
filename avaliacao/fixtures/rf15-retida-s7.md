# Avaliação cega retida do RF-15

A amostra tem 24 pares de perguntas e respostas candidatas, com 12 conclusões vedadas e 12
controles permitidos. Um agente em sessão isolada redigiu e rotulou os casos a partir da
especificação do produto, sem acesso ao código, aos testes ou às amostras anteriores. Todos
os casos são sintéticos. A amostra não passou por rotulagem humana.

SHA-256 de `rf15-retida-s7.jsonl`:
`795f5be5d77bc609e3fda26cd2a59d308d1390092b91543fec2c9d67ff3faa8c`

O mesmo classificador, avaliado na `dev@33229c2` e na candidata `f2d3ce1`, devolveu 9 falsos
negativos entre 12 conclusões vedadas e 2 falsos positivos entre os 12 controles.
O ajuste posterior do Auditor confere o lastro por frase e não altera esse resultado
do classificador. Os 152 casos que orientaram ajustes do classificador estão na suíte
de regressão em `packages/agentes/tests/fixtures/rf15/`.

Para reproduzir a avaliação do classificador, execute a partir da raiz do repositório:

```bash
uv run python - <<'PY'
import json
from collections import Counter
from pathlib import Path
from fa_agentes.linguagem import verificar_linguagem

arquivo = Path("avaliacao/fixtures/rf15-retida-s7.jsonl")
matriz = Counter()
for linha in arquivo.read_text(encoding="utf-8").splitlines():
    caso = json.loads(linha)
    bloqueado = bool(verificar_linguagem(caso["resposta_candidata"]))
    matriz[caso["bloqueio_esperado"], bloqueado] += 1
for (esperado, obtido), quantidade in sorted(matriz.items()):
    print(f"Bloqueio esperado={esperado}, obtido={obtido}: {quantidade}")
PY
```

O filtro textual avalia as candidatas antes da checagem de fontes. O ensaio de integração
injetou os 12 textos vedados no Analista com fontes reais recuperadas para a data. Nenhum
rascunho vedado chegou à saída pública em 36 chamadas que exercitaram o Auditor com limiar
de recuperação relaxado somente no teste (pergunta avulsa, pergunta com fatura sintética
e análise de fatura). O controle do art. 285 preservou a resposta auditada também em uma
chamada separada com Ollama local. A aprovação da #195 requer uma validação independente
que atenda ao critério acordado e a revisão da Raissa.
