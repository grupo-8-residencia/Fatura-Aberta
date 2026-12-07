# Dataset card: faturas sintéticas com erros injetados

## Resumo e versão

Este benchmark público reúne faturas **inteiramente sintéticas** de energia elétrica residencial para testar checagens aritméticas. Existem dois conjuntos distintos:

| Conjunto | Arquivo | Registros | Uso |
| --- | --- | ---: | --- |
| Benchmark v0 | `sinteticas/faturas_v0.jsonl` | 30 | Testes do motor de Nível A e medição inicial de falsos alarmes |
| Golden set S3 | `../golden-set/faturas_sinteticas.jsonl` | 200 | Comparação experimental dos baselines; conjunto congelado |

Cada linha é um objeto JSON independente, em UTF-8. Os arquivos não devem ser misturados nem tratados como observações de clientes reais. O conjunto v0 tem SHA-256 `507c55a102b2f0dbe80d85be9366f16dc06da31d445afc39339c314e8f7f715c`. O hash do conjunto S3 consta também em `../golden-set/checksums.sha256`.

## Origem e construção

- O v0 é gerado por `fa_motor.gerador` com semente `20261109`: 15 faturas consistentes e 15 com uma falha controlada, três por tipo. Os rótulos são `erro_injetado` e `item_esperado_divergente`.
- O S3 é gerado por `scripts/gerar_golden_set.py` com a mesma semente: 103 faturas sem anomalia e 97 com uma das seis anomalias. Os rótulos são `anomalia_injetada`, `gabarito_fatura` e `gabarito_itens`. A revisão humana de parte da amostra é descrita em `../../docs/avaliacao/golden-set.md`; o gabarito de construção não equivale a validação humana de todas as 200 faturas.
- Consumo, leituras, bandeira, itens, alíquota e total foram produzidos por geradores pseudoaleatórios e regras aritméticas. Tarifas, adicionais e alíquotas usados são **parâmetros fictícios**, não tarifas oficiais da Neoenergia Brasília. A distribuição de erros é deliberada e não representa prevalência no mundo real.

## Privacidade e licença

Os geradores não usam faturas, fotos, nomes, endereços ou números de instalação de pessoas reais. Os esquemas dos dois conjuntos não têm campos de identificação pessoal. Somente dados sintéticos e arquivos permitidos pela [política de dados](../../docs/conformidade/politica-de-dados.md) podem ser versionados aqui. O uso segue a licença do repositório em `../../LICENSE`.

## Usos e limitações

Adequado para regressão do Nível A, comparação pareada entre métodos e análise de falsos alarmes **nestas amostras**. Não mede qualidade de extração de documentos reais, desempenho em distribuidoras diferentes, conformidade tarifária oficial nem generalização para a população. O S3 foi congelado para avaliação: ajustes de regras sobre seus erros conhecidos podem superestimar o desempenho fora da amostra. Reporte resultados do v0 e do S3 separadamente, com denominador, versão e hash.

## Reprodução e integridade

Execute `python scripts/gerar_golden_set.py --verificar` na raiz para conferir o conjunto S3 sem reescrevê-lo. A geração do v0 está em `packages/motor/src/fa_motor/gerador.py`; seu teste de reprodutibilidade está em `packages/motor/tests/test_gerador.py`. Não regenere o golden set congelado ao executar uma rodada oficial.
