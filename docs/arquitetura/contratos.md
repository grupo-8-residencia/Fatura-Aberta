# Contratos

Os contratos ficam em `packages/contratos` (Pydantic v2) e são o idioma comum entre as frentes. Os modelos são **imutáveis** e **rejeitam campos desconhecidos**.

!!! warning "Mudança de contrato"
    Toda mudança em `packages/contratos/` usa a label `contrato` e exige **2 aprovações**. A linha `contratos-v1` foi congelada na Sprint 2 (`1.0.0`, `S2-01`) e estendida de forma retrocompatível na Sprint 5 (`1.1.0`, `#169` / `#193`).

## Modelos

```mermaid
classDiagram
    class Fatura {
        distribuidora
        grupo_tarifario
        mes_referencia
        leitura_anterior
        leitura_atual
        consumo_kwh
        bandeira
        aliquota_icms
        base_icms
        valor_icms
        total
    }
    class Medidor {
        leitura_anterior
        leitura_atual
        constante
    }
    class ItemFatura {
        descricao
        quantidade
        unidade
        tarifa
        tarifa_sem_tributos
        valor
    }
    class Achado {
        item
        nivel
        descricao
        valor_esperado
        valor_cobrado
        abstencao
        categoria
        registro
    }
    class Citacao {
        ato
        dispositivo
        vigencia_inicio
        vigencia_fim
        url
    }
    class RegistroAuditavel {
        regra_aplicada
        calculo
        data_consulta
        limitacoes
    }
    Fatura "1" --> "*" Medidor : medidores
    Fatura "1" --> "*" ItemFatura : itens
    Achado "1" --> "*" Citacao : citacoes
    Achado "1" --> "0..1" RegistroAuditavel : registro
```

!!! nivel-a "Nível e categoria"
    `Achado.nivel` é um enum com exatamente `A`, `B` e `C`. `Achado.categoria` (`Categoria`) classifica o resultado nas cinco categorias da análise jurídico-regulatória: `compativel`, `divergencia_identificada`, `verificacao_necessaria`, `dados_insuficientes` e `fora_do_escopo`. Quando omitida na construção do `Achado`, é preenchida automaticamente por `categoria_derivada()`.

`Fatura.medidores` agrupa as leituras e a constante de cada medidor. Quando a lista está vazia, as duas leituras do formato anterior podem representar um único medidor. `ItemFatura.tarifa` registra o preço unitário cobrado. A comparação com a referência da ANEEL usa `ItemFatura.tarifa_sem_tributos`, quando informada. `Fatura.base_icms`, `aliquota_icms` e `valor_icms` representam a tabela de tributos e ficam fora da soma dos itens cobrados.

## Privacidade

`Fatura` **não tem** campos para nome, endereço ou número da instalação. Esses dados são descartados na extração (F4) e não trafegam entre as frentes.

## Decisões de congelamento e evolução (`contratos-v1`)

1. **Versão do contrato:** `fa_contratos.__version__ == "1.1.0"` e `CONTRATO_VERSAO == "contratos-v1"` (extensão retrocompatível sobre a `1.0.0` congelada em `S2-01`).
2. **Categoria e registro auditável (`1.1.0`, `#169` / `#193`):** `Achado` ganhou dois campos opcionais e retrocompatíveis: `categoria` (`Categoria`, derivada por `categoria_derivada()` quando ausente) e `registro` (`RegistroAuditavel | None`, com `regra_aplicada`, `calculo`, `data_consulta` e `limitacoes`). Nenhum campo anterior foi renomeado ou removido.
3. **Obrigatoriedade de citação no Nível B (`RF-09/10/11` e `RNF-04`):** Todo `Achado` com `nivel=Nivel.B` e `abstencao=False` exige ao menos uma `Citacao` em `Achado.citacoes`. A validação é imposta diretamente no modelo Pydantic (`_nivel_b_exige_citacao_oficial`).
4. **Representação da tabela tarifária oficial:** A fonte e o período de validade da tabela tarifária oficial da ANEEL são representados por `Citacao` (`ato` identificando a Resolução Homologatória da ANEEL, `dispositivo` indicando a tabela/anexo tarifário B1, `vigencia_inicio`, `vigencia_fim` e `url` oficial).
5. **Imutabilidade e rejeição de campos extras:** Todos os contratos herdam de `ModeloBase` (`extra="forbid"`, `frozen=True`), garantindo que erros de digitação ou campos de dados pessoais sejam rejeitados imediatamente na fronteira entre as frentes (`F2`, `F3`, `F4`, `F5` e `F6`).
