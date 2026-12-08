import { expect, test } from "@playwright/test";

test("o pacote contém manifesto, ícones e service worker", async ({ request }) => {
  const resposta = await request.get("/manifest.webmanifest");
  expect(resposta.ok()).toBeTruthy();
  const manifesto = await resposta.json();
  expect(manifesto).toMatchObject({ id: "/", display: "standalone", start_url: "/", scope: "/", lang: "pt-BR" });
  expect(manifesto.icons).toEqual(expect.arrayContaining([
    expect.objectContaining({ sizes: "192x192", purpose: "any" }),
    expect.objectContaining({ sizes: "512x512", purpose: "any" }),
    expect.objectContaining({ sizes: "512x512", purpose: "maskable" }),
  ]));
  for (const { src, type } of [...manifesto.icons, ...(manifesto.screenshots ?? [])]) {
    const recurso = await request.get(src);
    expect(recurso.status(), src).toBe(200);
    expect(recurso.headers()["content-type"], src).toContain(type);
  }
  const sw = await request.get("/sw.js");
  expect(sw.headers()["content-type"]).toMatch(/javascript/);
  expect(sw.headers()["cache-control"]).toContain("no-cache");
  expect(await sw.text()).toContain("ATIVAR_ATUALIZACAO");
  const versao = await request.get("/pwa-build.js");
  expect(versao.status()).toBe(200);
  expect(await versao.text()).toMatch(/FATURA_BUILD = "[a-f0-9]{20}"/);
});

test("primeira reabertura offline apresenta uma tela útil e não guarda API", async ({ page, context, browserName }) => {
  await page.goto("/");
  await page.waitForFunction(() => Boolean(navigator.serviceWorker.controller));
  if (browserName === "webkit") {
    await expect(page.getByText(/Adicionar à Tela de Início/)).toBeVisible();
  }

  if (browserName === "chromium") {
    const sessao = await context.newCDPSession(page);
    const instalacao = await sessao.send("Page.getInstallabilityErrors");
    expect(instalacao.installabilityErrors).toEqual([]);
  }

  expect((await page.evaluate(async () => fetch("/api/saude").then(r => r.status)))).toBe(200);
  const guardados = await page.evaluate(async () => {
    const grupos = await Promise.all((await caches.keys()).map(async (nome) =>
      (await (await caches.open(nome)).keys()).map((request) => new URL(request.url).pathname)
    ));
    return grupos.flat();
  });
  expect(guardados).toContain("/offline.html");
  expect(guardados).not.toContain("/api/saude");

  await context.setOffline(true);
  await page.reload({ waitUntil: "domcontentloaded" });
  await expect(page.getByRole("heading", { name: "Você está offline" })).toBeVisible();
  await context.setOffline(false);
  await page.getByRole("link", { name: "Tentar novamente" }).click();
  await expect(page.getByRole("button", { name: "Começar", exact: true })).toBeVisible();

  if (browserName === "webkit") {
    await page.addInitScript(() => {
      Object.defineProperty(navigator, "standalone", { value: true, configurable: true });
    });
    await page.reload();
    await page.getByRole("button", { name: "Começar", exact: true }).click();
    await expect(page.getByText(/Adicionar à Tela de Início/)).toHaveCount(0);
  }
});

test("nova versão espera o usuário atualizar", async ({ page }, info) => {
  const { createServer } = await import("node:http");
  const destino = info.project.use.baseURL!;
  let rastreio = "test-versao-1";
  const site = createServer(async (pedido, resposta) => {
    if (pedido.url === "/pwa-build.js") {
      resposta.writeHead(200, { "Content-Type": "application/javascript", "Cache-Control": "no-store" });
      resposta.end(`self.FATURA_BUILD = ${JSON.stringify(rastreio)};`);
      return;
    }

    try {
      const url = new URL(pedido.url ?? "/", destino);
      if (url.origin !== new URL(destino).origin) {
        resposta.writeHead(400).end();
        return;
      }
      const recurso = await fetch(url);
      const cabecalhos = new Headers(recurso.headers);
      cabecalhos.delete("content-encoding");
      cabecalhos.delete("content-length");
      resposta.writeHead(recurso.status, Object.fromEntries(cabecalhos));
      resposta.end(Buffer.from(await recurso.arrayBuffer()));
    } catch {
      resposta.writeHead(502).end();
    }
  });
  await new Promise<void>((resolve, reject) => {
    site.once("error", reject);
    site.listen(0, "127.0.0.1", resolve);
  });
  try {
    const endereco = site.address();
    if (!endereco || typeof endereco === "string") throw new Error("Servidor local sem porta HTTP.");
    await page.goto(`http://127.0.0.1:${endereco.port}/`);
    await page.getByRole("button", { name: "Começar", exact: true }).click();
    await page.getByRole("button", { name: "Digitar os dados" }).click();
    await page.locator("#mesReferencia").fill("07/2026");
    await expect(page.locator("#mesReferencia")).toHaveValue("07/2026");
    await page.waitForFunction(() => Boolean(navigator.serviceWorker.controller));

    rastreio = "test-versao-2";
    await page.evaluate(async () => (await navigator.serviceWorker.ready).update().then(() => undefined));
    const botao = page.getByRole("button", { name: "Atualizar agora" });
    await expect(botao).toBeVisible();
    await expect(page.locator("#mesReferencia")).toHaveValue("07/2026");
    expect(await page.evaluate(() => caches.keys())).toEqual(expect.arrayContaining([
      "fatura-aberta-test-versao-1", "fatura-aberta-test-versao-2",
    ]));

    const recarregou = page.waitForEvent("load");
    await botao.click();
    await recarregou;
    await expect(botao).toHaveCount(0);
    const sobreviventes = await page.evaluate(() => caches.keys());
    expect(sobreviventes).toContain("fatura-aberta-test-versao-2");
    expect(sobreviventes).not.toContain("fatura-aberta-test-versao-1");
  } finally {
    await page.close();
    site.closeAllConnections();
    site.close();
  }
});
