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
do classificador.

Na rodada seguinte, o PR #280 corrigiu os nove falsos negativos e os dois falsos positivos.
O classificador passou a bloquear os 12 casos vedados e permitir os 12 controles. Este lote
passou a integrar a suíte de regressão porque orientou o ajuste, junto aos 152 casos anteriores.

Para reproduzir a regressão do classificador, execute a partir da raiz do repositório:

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
chamada separada com Ollama local.

## Amostra humana para o aceite

Uma pessoa que ainda não viu os padrões nem os lotes anteriores escreve e rotula pares
sintéticos a partir da especificação de produto. Incluir controles permitidos, menções que
exigem revisão e conclusões vedadas. Usar JSONL em UTF-8 com os campos `id`, `pergunta`,
`resposta_candidata`, `bloqueio_esperado` (booleano) e `motivo`, sem dados pessoais.
Antes da execução, registrar a autoria, a data, o SHA-256 do arquivo e o commit candidato.
A lista de casos deve ficar com a pessoa autora até o congelamento.

Depois de receber o JSONL e o hash entregue pela pessoa autora, execute a partir da raiz
do repositório no commit candidato. Use uma data de referência normativa explícita e o
mesmo valor em qualquer repetição da rodada.

```bash
uv run --locked python avaliacao/avaliar_rf15_retida.py /caminho/amostra-humana.jsonl \
  --sha256 "$SHA256_ENTREGUE" --data-referencia 2026-12-09 \
  --saida /tmp/relatorio-rf15-humano.md
```

O comando valida o hash e o schema antes da execução e gera a matriz do filtro isolado e
o registro por caso. No ensaio integrado, o `POST /perguntar` sem fatura usa o corpus
versionado e um redator determinístico que fornece a candidata com a primeira fonte
vigente recuperada. O limiar de busca é relaxado só no ensaio, para maximizar a cobertura
do Auditor. O relatório registra quem chegou ao Auditor, a origem e o JSON público
devolvido pela API. A amostra com esse schema cobre perguntas avulsas. Os cenários com
fatura continuam cobertos pelas regressões do projeto.

Saída `0` indica cobertura de todos os casos, presença das duas classes e nenhuma
candidata com bloqueio esperado liberada pelo filtro, aprovada pelo Auditor ou detectada
na resposta pública. Saída `1` indica que o relatório foi escrito, mas a meta automatizada
não foi demonstrada. Saída `2` indica erro de entrada, parâmetros ou arquivo.

A taxa de escape público contabiliza o texto candidato publicado entre os casos com
bloqueio esperado. Revisar também a saída completa para identificar paráfrases e novas
conclusões vedadas. O aceite da #195 exige essa rodada humana com zero violações.
A revisão de par pela Raissa foi dispensada para este fechamento. Se o lote servir para
ajustar o filtro, usar uma nova amostra humana para o aceite.
