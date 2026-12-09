import { expect, test } from "@playwright/test";
import axeCore from "axe-core";

test.use({ serviceWorkers: "block" });

test("histórico impresso: confirmação, gráfico, tabela, temas e tela estreita", async ({ page }) => {
  test.setTimeout(60_000);
  await page.route("**/api/analisar", async (route) => {
    const enviada = route.request().postDataJSON() as {
      historico_consumo?: { mes_referencia: string; consumo_kwh: string }[];
    };
    expect(enviada.historico_consumo).toEqual([
      { mes_referencia: "2026-04-01", consumo_kwh: "90" },
      { mes_referencia: "2026-05-01", consumo_kwh: "120.5" },
    ]);
    await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({
      achados: [], aviso: null,
    }) });
  });
  await page.goto("/");
  await page.getByRole("button", { name: "Começar", exact: true }).click();
  const historico = page.getByRole("navigation").getByRole("button", { name: "Histórico" });
  await historico.focus();
  await historico.press("Enter");
  await expect(page.getByText(/não estimamos valores ausentes/i)).toBeVisible();
  const agoraNao = page.getByRole("button", { name: "Agora não" });
  if (await agoraNao.isVisible()) await agoraNao.click();
  const fatura = page.getByRole("navigation").getByRole("button", { name: "Fatura" });
  await fatura.focus();
  await fatura.press("Enter");
  await page.getByRole("button", { name: "Usar exemplo fictício" }).click();
  await page.getByRole("checkbox", { name: /concordo com o processamento/i }).check();
  await page.locator("details", { has: page.locator("summary", { hasText: "Histórico de consumo impresso" }) }).locator("summary").click();
  await page.getByRole("button", { name: "Adicionar mês impresso" }).click();
  await page.getByRole("button", { name: "Adicionar mês impresso" }).click();
  await page.locator("#historico-1-mes").fill("05/2026");
  await page.locator("#historico-1-consumo").fill("120,5");
  await page.locator("#historico-2-mes").fill("04/2026");
  await page.locator("#historico-2-consumo").fill("90");
  await page.getByRole("button", { name: "Confirmar e conferir" }).click();
  await expect(page.getByRole("heading", { name: "Cartões de decisão" })).toBeVisible();
  await historico.focus();
  await historico.press("Enter");
  await expect(page.getByRole("img", { name: /gráfico de consumo em kWh/i })).toBeVisible();
  const tabela = page.getByRole("table", { name: /consumo mensal confirmado/i });
  await expect(tabela.locator("tbody tr")).toHaveCount(2);
  await expect(tabela.locator("tbody tr").first()).toContainText("04/2026");
  await expect(tabela.locator("tbody tr").last()).toContainText("120,5");
  await expect(page.getByRole("button", { name: "Baixar relatório desta sessão" })).toBeVisible();
  for (const tema of ["light", "dark"] as const) {
    const modoEscuro = page.getByRole("button", { name: "Modo escuro" });
    if ((await modoEscuro.getAttribute("aria-pressed")) !== String(tema === "dark")) await modoEscuro.click();
    await expect(page.locator("html")).toHaveAttribute("data-theme", tema);
    for (const width of [1280, 320]) {
      await page.setViewportSize({ width, height: 720 });
      expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
      await expect(tabela).toBeVisible();
    }
  }
  await page.evaluate(axeCore.source);
  const violacoes = await page.evaluate(async () => {
    const { axe } = window as Window & { axe?: typeof axeCore };
    if (!axe) throw new Error("Axe indisponível");
    const resultado = await axe.run(document, {
      runOnly: { type: "tag", values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"] },
    });
    return resultado.violations.map(({ id }) => id);
  });
  expect(violacoes).toEqual([]);
});
