import { expect, test } from "@playwright/test";
import axeCore from "axe-core";
import { readFile } from "node:fs/promises";
import path from "node:path";

const pdf = path.resolve(process.cwd(), "../../docs/assets/demo-s5/fatura-sintetica-demo.pdf");

test("confere PDF, responde, exporta e limpa a sessão", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Começar", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Resumo" })).toBeVisible();
  await expect(page.getByText("Nenhuma fatura enviada ainda. Comece com PDF, foto ou digitação.")).toBeVisible();
  await page.locator("#arquivo-fatura").setInputFiles(pdf);
  const enviar = page.getByRole("button", { name: "Enviar arquivo para leitura" });
  await expect(enviar).toBeDisabled();
  await page.getByRole("checkbox", { name: /concordo com o processamento/i }).check();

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
