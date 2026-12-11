import { expect, test } from "@playwright/test";
import axeCore from "axe-core";
import { readFile } from "node:fs/promises";
import path from "node:path";

const pdf = path.resolve(process.cwd(), "../../docs/assets/demo-s5/fatura-sintetica-demo.pdf");

test.describe("Revisão da leitura de foto", () => {
  test.use({ serviceWorkers: "block" });

  test("orienta a somar as cobranças quando a foto chega sem itens", async ({ page }) => {
    await page.route("**/api/extrair-foto", (route) => route.fulfill({
      json: { candidata: { mes_referencia: "06/2026", itens: [] }, motivo: "campos_pendentes" },
    }));
    await page.goto("/");
    await page.getByRole("button", { name: "Começar", exact: true }).click();
    const foto = path.resolve(process.cwd(), "../../dados/benchmark/sinteticas/fotos/foto-01.jpg");
    await page.locator("#arquivo-fatura").setInputFiles(foto);
    await page.getByRole("checkbox", { name: /concordo com o processamento/i }).check();
    await page.getByRole("button", { name: "Enviar arquivo para leitura" }).click();
    await expect(page.locator("#confirmacao-titulo")).toBeFocused();
    const adicionar = page.getByRole("button", { name: "Adicionar item" });
    await expect(adicionar).toBeVisible();
    await expect(adicionar).toHaveAccessibleDescription(/leitura da foto.*descrição e o valor/);
    await adicionar.focus();
    await page.keyboard.press("Enter");
    await page.getByLabel("Descrição", { exact: true }).fill("Iluminação pública");
    await page.getByLabel("Valor (R$)", { exact: true }).fill("12,34");
    await expect(page.getByText(/Soma dos itens:.*12,34/)).toBeVisible();
    await expect(page.getByText(/A leitura da foto não identificou as cobranças/)).toHaveCount(0);
  });
});

test("acessa as checagens e opera os filtros recolhidos pelo teclado no celular", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await page.getByRole("button", { name: "Começar", exact: true }).click();
  await page.getByRole("button", { name: "Usar exemplo fictício" }).click();
  await page.getByRole("button", { name: "Confirmar e conferir" }).click();
  const filtros = page.getByRole("button", { name: "Buscar e filtrar" });
  const busca = page.getByRole("searchbox", { name: "Buscar nas checagens" });
  await expect(filtros).toHaveAttribute("aria-expanded", "false");
  await expect(busca).toBeHidden();
  await filtros.press("Enter");
  await filtros.press("Tab");
  await expect(busca).toBeFocused();
  const titulo = page.locator(".decision-card h3").first();
  const termo = await titulo.innerText();
  await busca.fill(termo);
  const ativos = page.getByRole("button", { name: "Busca e filtros ativos" });
  await ativos.press("Space");
  await expect(busca).toBeHidden();
  await expect(page.locator(".decisions-section > .aviso-conformidade")).toBeVisible();
  const limites = page.getByRole("button", { name: "Entender os níveis A, B e C" });
  await limites.press("Enter");
  await expect(page.locator(".level-legend")).toBeVisible();
  await limites.press("Enter");
  const atalho = page.getByRole("link", { name: /Ver checagens/ });
  await atalho.press("Enter");
  await expect(page.locator("#decisoes-titulo")).toBeFocused();
  await expect(page.locator(".decisions-section > .aviso-conformidade")).toBeInViewport({ ratio: 1 });
  await expect(titulo).toBeInViewport({ ratio: 1 });
  expect(await titulo.evaluate((elemento) => {
    const caixa = elemento.getBoundingClientRect();
    return elemento.contains(document.elementFromPoint(caixa.left + caixa.width / 2, caixa.top + caixa.height / 2));
  })).toBe(true);
  await page.setViewportSize({ width: 1440, height: 900 });
  await expect(atalho).toBeHidden();
  await expect(busca).toBeVisible();
  await expect(busca).toHaveValue(termo);
  await expect(page.locator(".level-legend")).toBeVisible();
});

test("confere PDF, responde, exporta e limpa a sessão", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Começar", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Resumo" })).toBeVisible();
  await expect(page.getByText("Nenhuma fatura enviada ainda. Comece com PDF, foto ou digitação.")).toBeVisible();
  await page.locator("#arquivo-fatura").setInputFiles(pdf);
  const enviar = page.getByRole("button", { name: "Enviar arquivo para leitura" });
  await expect(enviar).toBeEnabled();
  await enviar.click();
  await expect(page.getByRole("alert").filter({ hasText: "marque antes a caixa" })).toBeVisible();
  const concordancia = page.getByRole("checkbox", { name: /concordo com o processamento/i });
  await expect(concordancia).toBeFocused();
  await concordancia.check();
  await expect(page.getByText("marque antes a caixa")).toHaveCount(0);

  const extraido = page.waitForResponse((response) =>
    response.url().endsWith("/extrair") && response.request().method() === "POST"
  );
  await enviar.click();
  expect((await extraido).status()).toBe(200);
  await expect(page.getByText(/campos lidos do PDF/i)).toBeVisible();
  await expect(page.locator("#mesReferencia")).toHaveValue("06/2026");
  await expect(page.locator("#bandeira")).toHaveValue("Amarela");
  const dadosDaFatura = page.getByRole("region", { name: "Dados da fatura", exact: true });
  await expect(dadosDaFatura).toContainText("06/2026");
  await expect(dadosDaFatura.locator(".tariff-flag--amarela")).toContainText("Amarela");
  await expect(page.locator("#aliquotaIcms")).toHaveValue("12,00");
  await page.locator("#pergunta").fill("O consumo informado confere com as leituras do medidor?");
  const rede = page.waitForResponse((response) =>
    response.url().endsWith("/analisar") && response.request().method() === "POST"
  );
  await page.getByRole("button", { name: "Confirmar e conferir" }).click();
  const resposta = await rede;
  expect(resposta.status()).toBe(200);
  const enviada = resposta.request().postDataJSON();
  expect(enviada.bandeira).toBe("Amarela");
  expect(enviada.aliquota_icms).toBe("0.12");
  expect(Number(enviada.itens.find((item: { descricao: string }) =>
    /tusd/i.test(item.descricao)
  ).quantidade)).toBe(120);

  await expect(page.getByRole("heading", { name: "Cartões de decisão" })).toBeVisible();
  await expect(page.getByText("Resultado disponível para esta fatura.")).toBeVisible();
  await expect(page.locator(".summary-card-total")).toContainText("130,40");
  await expect(page.getByRole("heading", { name: "Resposta à sua pergunta" })).toBeVisible();
  expect(await page.locator(".decision-card").count()).toBeGreaterThan(2);

  await page.evaluate(axeCore.source);
  const inspecionarAcessibilidade = () => page.evaluate(async () => {
    const { axe } = window as Window & { axe?: typeof axeCore };
    if (!axe) throw new Error("Axe não foi carregado.");
    const resultado = await axe.run(document, {
      runOnly: { type: "tag", values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"] },
    });
    return resultado.violations.map(({ id, nodes }) => ({ id, elementos: nodes.map(({ target }) => target) }));
  });
  const blocosDeTexto = ".agent-explanation, .decision-guidance, .pergunta-resumo, .pergunta-norma > summary, .item-row";
  for (const tema of ["light", "dark"] as const) {
    const temaAtual = await page.locator("html").getAttribute("data-theme");
    if (temaAtual !== tema) {
      await page.getByRole("button", { name: "Modo escuro" }).click();
    }
    for (const width of [320, 390, 1440]) {
      await page.setViewportSize({ width, height: width === 1440 ? 900 : 844 });
      expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
      const problemas = await page.locator(blocosDeTexto).evaluateAll((elementos) =>
        elementos.flatMap((elemento) => {
          const caixa = elemento.getBoundingClientRect();
          const estilo = getComputedStyle(elemento);
          const semRespiro = Number.parseFloat(estilo.paddingInlineStart) < 8
            && Number.parseFloat(estilo.marginInlineStart) < 8;
          const foraDaTela = caixa.left < -0.5 || caixa.right > window.innerWidth + 0.5;
          return semRespiro || foraDaTela || elemento.scrollWidth > elemento.clientWidth + 1
            ? [elemento.className]
            : [];
        })
      );
      expect(problemas, `blocos de texto em ${width}px no tema ${tema}`).toEqual([]);
    }
    expect(await inspecionarAcessibilidade(), `axe no tema ${tema}`).toEqual([]);
  }
  await page.getByRole("button", { name: "Modo escuro" }).click();

  await page.getByRole("button", { name: /^Nível B \(/ }).click();
  const cartaoNivelB = page.locator(".decision-card", { hasText: "Tarifa TUSD+TE" });
  await expect(cartaoNivelB).toBeVisible();
  await expect(cartaoNivelB.locator(".level-badge--b")).toBeVisible();
  await expect(cartaoNivelB).toContainText(/REH/i);
  await expect(cartaoNivelB).toContainText("2026-10-29");
  await expect(page.locator(".decision-card", { hasText: "Bandeira tarifária" })).toBeVisible();
  await page.getByRole("button", { name: /^Todos \(/ }).click();

  const download = page.waitForEvent("download");
  await page.getByRole("button", { name: "Baixar relatório" }).click();
  const arquivo = await download;
  expect(arquivo.suggestedFilename()).toMatch(/relat.rio|fatura/i);
  const relatorio = await readFile(await arquivo.path(), "utf8");
  expect(relatorio).toContain("130,40");
  expect(relatorio).toContain("06/2026");
  expect(relatorio).toMatch(/\bANEEL\b/i);
  expect(relatorio).toMatch(/Cálculo:/i);
  await page.setViewportSize({ width: 320, height: 568 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(320);
  const detalhes = await page.locator(".decision-registro summary").first().boundingBox();
  expect(detalhes?.height).toBeGreaterThanOrEqual(44);

  await expect(page.getByRole("button", { name: "Limpar dados" })).toBeHidden();
  const menu = page.locator(".actions-menu");
  const maisAcoes = menu.locator("summary");
  const painel = menu.locator(".actions-menu-panel");
  const editarDados = menu.getByRole("button", { name: "Editar dados" });
  await maisAcoes.press("Enter");
  await expect(editarDados).toBeVisible();
  for (const width of [320, 360, 390, 414, 479, 480, 481]) {
    await page.setViewportSize({ width, height: 568 });
    const caixa = await painel.boundingBox();
    if (!caixa) throw new Error(`Painel de ações invisível em ${width} px.`);
    expect(caixa.x, `borda esquerda em ${width} px`).toBeGreaterThanOrEqual(0);
    expect(caixa.x + caixa.width, `borda direita em ${width} px`).toBeLessThanOrEqual(width);
  }
  await page.setViewportSize({ width: 320, height: 568 });
  await editarDados.focus();
  await page.keyboard.press("Escape");
  await expect(menu).not.toHaveAttribute("open", "");
  await expect(maisAcoes).toBeFocused();
  await maisAcoes.click();
  await page.evaluate(axeCore.source);
  const violacoes = await page.evaluate(async () => {
    const { axe } = window as Window & { axe?: typeof axeCore };
    if (!axe) throw new Error("Axe não foi carregado.");
    const resultado = await axe.run(document, {
      runOnly: { type: "tag", values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"] },
    });
    return resultado.violations.map(({ id }) => id);
  });
  expect(violacoes).toEqual([]);
  await page.getByRole("button", { name: "Limpar dados" }).click();
  await page.getByRole("button", { name: "Limpar", exact: true }).click();
  await page.getByRole("navigation").getByRole("button", { name: "Conferência" }).click();
  await expect(page.getByText(/fatura de 06\/2026/i)).toHaveCount(0);
  await expect(page.locator(".decision-card")).toHaveCount(0);
});

test("formulário responde a telas estreitas, paisagem e teclado", async ({ browser }, info) => {
  const context = await browser.newContext({ baseURL: info.project.use.baseURL, colorScheme: "light" });
  try {
    const page = await context.newPage();
    await page.goto("/");
    await page.getByRole("button", { name: "Começar", exact: true }).click();

    for (const [width, height] of [[320, 568], [568, 320], [390, 844], [768, 1024],
      [1024, 768], [1440, 900], [1920, 1080], [2560, 1440]]) {
      await page.setViewportSize({ width, height });
      expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
    }

    await page.setViewportSize({ width: 320, height: 568 });
    const guia = page.getByRole("button", { name: "Termos da fatura" });
    await guia.click();
    await expect(page.getByRole("button", { name: "Fechar", exact: true })).toBeFocused();
    await page.keyboard.press("Escape");
    await expect(guia).toBeFocused();

    await page.evaluate(axeCore.source);
    const inspecionarAcessibilidade = () => page.evaluate(async () => {
      const { axe } = window as Window & { axe?: typeof axeCore };
      if (!axe) throw new Error("Axe não foi carregado.");
      const resultado = await axe.run(document, {
        runOnly: { type: "tag", values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"] },
      });
      return resultado.violations.map(({ id, nodes }) => ({ id, elementos: nodes.map(({ target }) => target) }));
    });
    expect(await inspecionarAcessibilidade()).toEqual([]);
    await page.getByRole("button", { name: "Modo escuro" }).click();
    expect(await inspecionarAcessibilidade()).toEqual([]);
  } finally {
    await context.close();
  }
});

test("recolhe seções preenchidas e reabre a seção com erro", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Começar", exact: true }).click();
  await page.getByRole("button", { name: "Usar exemplo fictício" }).click();
  await page.getByRole("checkbox", { name: /concordo com o processamento/i }).check();
  const itens = page.locator(".form-section", { has: page.getByText(/Itens cobrados \(/) });
  await expect(itens).toHaveJSProperty("open", false);
  await itens.locator("summary").click();
  await itens.locator('input[id$="-descricao"]').first().fill("");
  await itens.locator("summary").click();
  await page.getByRole("button", { name: "Confirmar e conferir" }).click();
  await expect(itens).toHaveJSProperty("open", true);
  await expect(itens.locator('input[id$="-descricao"]').first()).toBeFocused();
});

test("começar a digitar ao fechar as boas-vindas mantém o foco no formulário", async ({ page }) => {
  await page.goto("/");
  const comecar = page.getByRole("button", { name: "Começar", exact: true });
  await comecar.waitFor();
  const manteveFoco = await comecar.evaluate(async (botao) => {
    (botao as HTMLButtonElement).click();
    const digitar = [...document.querySelectorAll("button")].find((b) => b.textContent?.trim() === "Digitar os dados");
    if (!digitar) return false;
    digitar.focus();
    await new Promise<void>((concluir) => requestAnimationFrame(() => concluir()));
    return document.activeElement === digitar;
  });
  expect(manteveFoco).toBe(true);
  await page.getByRole("button", { name: "Digitar os dados" }).click();
  await page.locator("#mesReferencia").fill("07/2026");
  await expect(page.locator("#mesReferencia")).toHaveValue("07/2026");
});

test("mostra erros de várias seções no mesmo envio", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Começar", exact: true }).click();
  await page.getByRole("button", { name: "Usar exemplo fictício" }).click();
  await page.getByRole("checkbox", { name: /concordo com o processamento/i }).check();
  const tributos = page.locator(".form-section", { has: page.getByText("Tributos informados na fatura") });
  const itens = page.locator(".form-section", { has: page.getByText(/Itens cobrados \(/) });
  await tributos.locator("summary").click();
  await page.locator("#aliquotaIcms").fill("abc");
  await tributos.locator("summary").click();
  await itens.locator("summary").click();
  await itens.locator('input[id$="-descricao"]').first().fill("");
  await itens.locator("summary").click();
  await page.getByRole("button", { name: "Confirmar e conferir" }).click();
  await expect(tributos).toHaveJSProperty("open", true);
  await expect(itens).toHaveJSProperty("open", true);
  await expect(page.locator("#aliquotaIcms")).toBeFocused();
  await expect(page.locator(".field-error", { hasText: "Informe a descrição do item 1." })).toBeVisible();
  const resumo = page.locator(".error-summary");
  await expect(resumo).toContainText("Revise 2 campos antes de continuar");
  await resumo.getByRole("link", { name: "Informe a descrição do item 1." }).click();
  await expect(itens.locator('input[id$="-descricao"]').first()).toBeFocused();
});

test("passa no axe (WCAG 2.2 AA) no início, na confirmação, offline e no tema escuro", async ({ page, context }) => {
  const inspecionar = async () => {
    await page.evaluate(axeCore.source);
    return page.evaluate(async () => {
      const { axe } = window as Window & { axe?: typeof axeCore };
      if (!axe) throw new Error("Axe não foi carregado.");
      const resultado = await axe.run(document, {
        runOnly: { type: "tag", values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"] },
      });
      return resultado.violations.map(({ id, nodes }) => ({ id, elementos: nodes.map(({ target }) => target) }));
    });
  };
  await page.goto("/");
  expect(await inspecionar()).toEqual([]);
  await page.getByRole("button", { name: "Começar", exact: true }).click();
  expect(await inspecionar()).toEqual([]);

  // Sem consentimento e com campos vazios: o foco vai ao consentimento e o resumo lista os erros.
  await page.getByRole("button", { name: "Digitar os dados" }).click();
  await page.getByRole("button", { name: "Confirmar e conferir" }).click();
  await expect(page.locator("#consentimento")).toBeFocused();
  await expect(page.locator(".error-summary")).toBeVisible();
  expect(await inspecionar()).toEqual([]);

  await context.setOffline(true);
  await expect(page.getByText(/Você está offline\./)).toBeVisible();
  await expect(page.getByRole("button", { name: "Confirmar e conferir" })).toBeDisabled();
  expect(await inspecionar()).toEqual([]);
  await context.setOffline(false);

  await page.getByRole("button", { name: "Modo escuro" }).click();
  await expect(page.getByRole("button", { name: "Modo escuro" })).toHaveAttribute("aria-pressed", "true");
  expect(await inspecionar()).toEqual([]);

  // 1.4.12: com o espaçamento de texto ampliado, nada transborda na largura de 320 px.
  await page.setViewportSize({ width: 320, height: 568 });
  await page.addStyleTag({ content: "* { line-height: 1.5 !important; letter-spacing: 0.12em !important;" +
    " word-spacing: 0.16em !important; } p { margin-bottom: 2em !important; }" });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(320);
});

test("corrige as leituras do primeiro medidor e confere itens na unidade digitada", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Começar", exact: true }).click();
  await page.getByRole("button", { name: "Digitar os dados" }).click();
  await page.getByRole("checkbox", { name: /concordo com o processamento/i }).check();
  await page.locator("#distribuidora").fill("Neoenergia Brasília");
  await page.locator("#grupoTarifario").fill("B1");
  await page.locator("#mesReferencia").fill("06/2026");
  await page.locator("#consumo").fill("120");
  await page.locator("#total").fill("30,00");
  await page.getByRole("button", { name: "Adicionar medidor" }).click();
  await page.locator("#medidor-0-constante").fill("1");
  await page.getByRole("button", { name: "Adicionar item" }).click();
  await page.locator("#item-1-descricao").fill("Serviço");
  await page.locator("#item-1-unidade").fill("dias");
  await page.locator("#item-1-quantidade").fill("3");
  await page.locator("#item-1-tarifa").fill("10,00");
  await page.locator("#item-1-valor").fill("30,00");

  const confirmar = page.getByRole("button", { name: "Confirmar e conferir" });
  await confirmar.click();
  const anterior = page.getByRole("textbox", { name: "Leitura anterior do medidor 1" });
  const atual = page.getByRole("textbox", { name: "Leitura atual do medidor 1" });
  await expect(anterior).toBeFocused();
  await expect(atual).toHaveAttribute("aria-invalid", "true");
  await expect(anterior).toHaveAccessibleDescription(/informe o número/i);
  await anterior.fill("100");
  await atual.fill("220");
  const analise = page.waitForResponse((r) => r.url().endsWith("/analisar") && r.request().method() === "POST");
  await confirmar.click();
  const resposta = await analise;
  expect(resposta.status()).toBe(200);
  expect(resposta.request().postDataJSON().medidores).toEqual([
    { leitura_anterior: "100", leitura_atual: "220", constante: "1" },
  ]);
  await expect(page.getByRole("heading", { name: "Cartões de decisão" })).toBeVisible();
  await expect(page.locator(".bill-item", { hasText: "Serviço" })).toContainText("3 dias × R$ 10,00");
});

test("imprime só o relatório estruturado, sem botões nem navegação", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Começar", exact: true }).click();
  await page.getByRole("button", { name: "Usar exemplo fictício" }).click();
  await page.getByRole("checkbox", { name: /concordo com o processamento/i }).check();
  await page.getByRole("button", { name: "Confirmar e conferir" }).click();
  const relatorio = page.locator(".relatorio-impressao");
  await expect(relatorio).toHaveCount(1);
  await expect(relatorio).toBeHidden();
  await page.emulateMedia({ media: "print" });
  await expect(relatorio).toBeVisible();
  await expect(relatorio.getByRole("heading", { name: "Relatório de Conferência — Fatura de Energia" })).toBeVisible();
  await expect(relatorio.locator(".rel-achado").first()).toBeVisible();
  await expect(page.locator("button:visible")).toHaveCount(0);
  await expect(page.locator("nav:visible")).toHaveCount(0);
});
