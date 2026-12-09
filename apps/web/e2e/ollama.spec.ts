import { expect, test } from "@playwright/test";
import path from "node:path";

const fatura = path.resolve(process.cwd(), "../../docs/assets/demo-s5/fatura-sintetica-demo.pdf");

test("fundamenta a pergunta da fatura com Ollama local", async ({ page }) => {
  test.skip(process.env.FA_E2E_OLLAMA !== "1", "Requer a API com Ollama local configurado");
  test.setTimeout(180_000);

  await page.goto("/");
  await page.getByRole("button", { name: "Começar", exact: true }).click();
  await page.locator("#arquivo-fatura").setInputFiles(fatura);
  await page.getByRole("checkbox", { name: /concordo com o processamento/i }).check();

  const leitura = page.waitForResponse((resposta) =>
    resposta.url().endsWith("/extrair") && resposta.request().method() === "POST"
  );
  await page.getByRole("button", { name: "Enviar arquivo para leitura" }).click();
  expect((await leitura).status()).toBe(200);
  await expect(page.getByText(/campos lidos do PDF/i)).toBeVisible();

  await page.locator("#pergunta").fill("Como o consumo desta fatura deve ser ajustado se o intervalo entre leituras passar de 33 dias?");
  const pergunta = page.waitForResponse((resposta) =>
    resposta.url().endsWith("/perguntar") && resposta.request().method() === "POST",
    { timeout: 120_000 }
  );
  await page.getByRole("button", { name: "Confirmar e conferir" }).click();
  const resposta = await pergunta;
  const requestId = await resposta.headerValue("x-request-id");
  expect(requestId).toBeTruthy();
  console.info(`request_id=${requestId}`);
  expect(resposta.status()).toBe(200);
  const { modo, origem, abstencao, citacoes } = await resposta.json();
  expect(modo).toBe("fatura");
  expect(origem).toBe("analista_auditado");
  expect(abstencao).toBe(false);
  expect(citacoes).toEqual(expect.arrayContaining([expect.objectContaining({ dispositivo: "art. 285" })]));
  const cartao = page.getByRole("region", { name: "Resposta à sua pergunta" });
  await expect(cartao).toContainText(/\b120(?:[.,]0+)?\s*kWh\b/i);
  await expect(cartao).toContainText(/Fundamentação normativa/i);
  await expect(cartao).toContainText(/(?:proporcionaliz|proporcional ao)/i);
  await expect(cartao.getByRole("link", { name: /art\. 285/i })).toBeVisible();
});
