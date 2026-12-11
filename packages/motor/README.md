# fa-motor

Motor de regras e evidências (F3): checagens determinísticas de nível A e de nível B.

Responsável e par de revisão: ver `docs/frentes/` e `.github/CODEOWNERS`.

- O nível A usa as leituras e as constantes dos medidores declarados. Quando falta uma leitura ou ela indica possível troca ou virada do medidor, o resultado explica a abstenção. O ICMS usa a base, a alíquota e o valor da tabela de tributos, sem acrescê-los ao total da fatura.
- O nível B da API compara as tarifas de aplicação sem tributos com a referência oficial do período, para Neoenergia Brasília B1. A revisão provisória entrou em vigor em 22/10/2026. O mês de referência sozinho não identifica o corte de vigência de uma conta. A conferência de bandeira compara o preço unitário sem tributos da linha com o acionamento oficial do mês. Apurações de total e de rateio exigem datas e consumo por período. [Revisão de Brasília](https://www.gov.br/aneel/pt-br/assuntos/noticias/2026/revisao-tarifaria-periodica-da-neoenergia-brasilia-e-aprovada-pela-aneel) · [Bandeiras tarifárias](https://www.gov.br/aneel/pt-br/assuntos/tarifas/bandeiras-tarifarias)
