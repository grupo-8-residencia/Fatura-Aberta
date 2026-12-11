# Tarifas B1 — Neoenergia Brasília

Fonte: https://portalrelatorios.aneel.gov.br/luznatarifa/basestarifas

## Reproduzir
1. Abrir o relatório oficial ANEEL Luz na Tarifa / Bases Tarifárias.
2. Filtrar **Sigla = Neoenergia Brasília**, **Subgrupo = B1**, **Modalidade = Convencional**, **Classe = Residencial**, **Ano/Mês = 2026**; manter as subclasses necessárias e registrar demais filtros.
3. Na tabela, selecionar **Exportar dados → Dados resumidos → Excel (.xlsx)**. Se houver CSV disponível, ele também pode ser utilizado, mas não é obrigatório para esta entrega.
4. Salvar o arquivo em `dados/tarifas/` e atualizar `proveniencia.json` com data real da obtenção, nome do arquivo, URL e hash SHA-256.
5. Validar as colunas `Sigla`, `Resolução ANEEL`, `Início Vigência`, `Fim Vigência`, `Base Tarifária`, `Subgrupo`, `Modalidade`, `Classe`, `Subclasse`, `Unidade`, `TUSD`, `TE`.
6. Conferir a resolução, o período e a subclasse antes de usar qualquer tarifa. Os valores são em R$/MWh; para R$/kWh, dividir por 1000.

## Integridade
Em PowerShell: `Get-FileHash .\aneel_neoenergia_brasilia_b1_2026.xlsx -Algorithm SHA256`

SHA-256 do arquivo entregue: `38f66a3d805f317b6f9ec39c831af90da28f864acc77800f8c88d4ec130c16e4`

## Limitações
Este é um recorte exportado do Power BI, não o dump completo da base. A data de download foi confirmada pela responsável (29/10/2026); a consulta pode mudar ao longo do tempo. A tarifa de bandeira não foi validada neste arquivo. Não usar sem conferir vigência, subclasse e eventual regra de desconto.

## Adicional de bandeira

O arquivo `bandeira-tarifaria-acionamento.csv` é a exportação oficial da ANEEL de 10/12/2026. Abrange janeiro de 2015 a novembro de 2026. O SHA-256 dos bytes originais é `cc460bf380110a4345dda06c277b7e842d26e19ac2bd45019ce4bcd4e9ebbe7d`. O arquivo versionado usa quebras de linha LF e tem SHA-256 `af60b1a14ae28f01d1851407ee08ccf4cfd21117c5218a1f125d77497701bc39`. Os preços no arquivo estão em R$/MWh. A consulta por mês divide por 1.000 para obter R$/kWh. [Dados e dicionário da ANEEL](https://dadosabertos.aneel.gov.br/dataset/bandeiras-tarifarias)

Para dezembro de 2026, o comunicado de acionamento da ANEEL registra bandeira verde com adicional zero. Meses posteriores aguardam atualização. O preço da linha só é comparado quando há patamar explícito e tarifa unitária sem tributos em kWh. O mês impresso não determina o consumo de cada parte do ciclo e a checagem não valida o total da bandeira. [Comunicado de dezembro](https://www.gov.br/aneel/pt-br/assuntos/noticias/2026/dezembro-tera-bandeira-tarifaria-verde) · [Valores unitários da REH 3.306/2024, art. 2º](https://www2.aneel.gov.br/cedoc/reh20243306.pdf)
