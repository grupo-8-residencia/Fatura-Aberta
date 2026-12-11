import { expect, test } from "@playwright/test";

test("Voltar e Avançar restauram as telas e preservam a conferência nesta sessão", async ({ page }) => {
  const nav = page.getByRole("navigation", { name: "Navegação principal" });
  await page.goto("/");
  await page.getByRole("button", { name: "Começar", exact: true }).click();
  await page.getByRole("button", { name: "Usar exemplo fictício" }).click();
  await page.getByRole("button", { name: "Confirmar e conferir" }).click();
  await expect(page).toHaveURL(/\/\?tela=conferencia$/);
  const cartoes = page.locator(".decision-card");
  await expect(cartoes.first()).toBeVisible();
  const quantidade = await cartoes.count();
  const historico = nav.getByRole("button", { name: "Histórico" });
  await historico.click();
  await expect(page).toHaveURL(/\/\?tela=historico$/);
  await historico.click();
  await nav.getByRole("button", { name: "Ajuda" }).click();
  await expect(page).toHaveURL(/\/\?tela=ajuda$/);
  await page.goBack();
  await expect(historico).toHaveAttribute("aria-current", "page");
  await expect(page.getByRole("main")).toBeFocused();
  await page.goBack();
  await expect(cartoes).toHaveCount(quantidade);
  await expect(page.getByRole("heading", { name: "Conferência", exact: true })).toBeFocused();
  await page.goForward();
  await expect(historico).toHaveAttribute("aria-current", "page");
  await page.goForward();
  await expect(nav.getByRole("button", { name: "Ajuda" })).toHaveAttribute("aria-current", "page");

  await nav.getByRole("button", { name: "Conferência" }).click();
  await page.reload();
  await expect(nav.getByRole("button", { name: "Conferência" })).toHaveAttribute("aria-current", "page");
  await expect(page.getByRole("heading", { name: "Nenhuma conferência ainda" })).toBeVisible();
  await expect(cartoes).toHaveCount(0);
});
