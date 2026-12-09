# fa-contratos

Contratos Pydantic v2 compartilhados por todas as frentes: `Fatura`, `ItemFatura`, `Achado` (com nível A/B/C) e `Citacao`.

- Os modelos são imutáveis e rejeitam campos desconhecidos.
- `Fatura` **não tem** campos de dados pessoais (nome, endereço, instalação) de propósito.
- Toda mudança aqui usa a label `contrato` e exige **2 aprovações** (ver `CONTRIBUTING.md`).
- Congelamento da v1: issue da Sprint 2.

## Campos de conferência

- `ItemFatura.tarifa` representa o preço unitário usado no valor da linha. A comparação com a ANEEL usa `tarifa_sem_tributos`, quando a fatura informa essa coluna.
- `Fatura.base_icms`, `aliquota_icms` e `valor_icms` representam a tabela de tributos. Esses campos ficam fora da soma das linhas faturadas.
- `Fatura.medidores` representa a leitura anterior, leitura atual e constante de cada medidor. O número de identificação do aparelho fica fora do contrato. Na ausência da lista, as duas leituras do formato anterior representam um único medidor.
- `Fatura.historico_consumo` contém até 13 pares de mês e consumo em **kWh** impressos na própria fatura enviada, em ordem cronológica crescente. Cada `mes_referencia` é o primeiro dia do mês, anterior ao mês da fatura e sem duplicação; `consumo_kwh` fica entre 0 e 1.000.000, com até três casas decimais. Uma lista vazia significa que não há pares legíveis confirmados; faturas antigas sem o campo continuam válidas.
- `historico_consumo_parcial=true` significa que a tabela impressa foi encontrada, mas ao menos um par estava ilegível ou incompleto. A tabela ausente usa lista vazia e `false`. Nenhum mês é calculado ou obtido de outras faturas. Nome, endereço e número da instalação não entram no histórico.
- A comparação regulatória exige confirmação do grupo B1 e da distribuidora Neoenergia Brasília.
