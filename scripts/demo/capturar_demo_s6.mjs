/**
 * Grava a jornada completa da demonstração da S6 no serviço público, só com dados sintéticos:
 * PDF + pergunta, análise (níveis A e B, agentes e RAG), registro auditável, relatório e foto.
 *
 * Pré-requisito: playwright-core instalado FORA do repositório, Google Chrome e o ffmpeg do Playwright:
 *   npm install --prefix /tmp/fa-pw playwright-core && npx --prefix /tmp/fa-pw playwright-core install ffmpeg
 *   NODE_PATH=/tmp/fa-pw/node_modules node scripts/demo/capturar_demo_s6.mjs docs/assets/demo-s6/evidencias .
 * Variável: FA_WEB_URL (padrão https://fatura-aberta.onrender.com; use http://127.0.0.1:3000 para o Compose).
 * Saída: capturas 01 a 08, jornada-s6.webm, respostas-api.json, log-demo.txt e o relatório baixado.
 */
import fs from "node:fs";
import { createRequire } from "node:module";
import path from "node:path";

// ESM ignora NODE_PATH: resolve o playwright-core a partir dele (ou da pasta atual).
const requerer = createRequire(path.join(process.env.NODE_PATH || process.cwd(), "_"));
const { chromium } = requerer("playwright-core");

const [out, raiz] = process.argv.slice(2);
const URL = process.env.FA_WEB_URL ?? "https://fatura-aberta.onrender.com";
const PDF = path.join(raiz, "docs/assets/demo-s5/fatura-sintetica-demo.pdf");
const FOTO = path.join(raiz, "dados/benchmark/sinteticas/fotos/foto-01.jpg");
const PERGUNTA = "O consumo informado confere com as leituras do medidor?";
fs.mkdirSync(out, { recursive: true });

const log = [];
const anotar = (...m) => { const l = m.join(" "); log.push(l); console.log(l); };

// 0. Acorda o serviço (plano gratuito hiberna) e registra a prontidão.
let t = Date.now();
const ready = await (await fetch(`${URL}/api/ready`)).json();
anotar("/api/ready", JSON.stringify(ready), `(${Date.now() - t} ms)`);

const navegador = await chromium.launch({ channel: "chrome", slowMo: 250 });
const contexto = await navegador.newContext({
  viewport: { width: 1280, height: 800 },
  recordVideo: { dir: out, size: { width: 1280, height: 800 } },
  acceptDownloads: true,
  colorScheme: "light",
});
const p = await contexto.newPage();
const erros = [];
p.on("console", (m) => m.type() === "error" && erros.push(m.text()));
const respostas = {};
p.on("response", async (r) => {
  const rota = ["/api/extrair", "/api/analisar", "/api/perguntar"].find((x) => r.url().endsWith(x));
  if (rota && r.request().method() === "POST") {
    try {
      const chave = respostas[rota] ? `${rota} (2)` : rota;
      respostas[chave] = { status: r.status(), request_id: r.headers()["x-request-id"], corpo: await r.json() };
    } catch {}
  }
});

// Legenda sobreposta para o vídeo (sem narração).
const legenda = async (texto) => {
  await p.evaluate((txt) => {
    let el = document.getElementById("__legenda_demo");
    if (!el) {
      el = document.createElement("div");
      el.id = "__legenda_demo";
      Object.assign(el.style, { position: "fixed", left: "50%", bottom: "24px", transform: "translateX(-50%)",
        zIndex: 99999, background: "rgba(15,40,35,.92)", color: "#fff", padding: "10px 18px", borderRadius: "10px",
        font: "600 17px system-ui, sans-serif", maxWidth: "90%", textAlign: "center", pointerEvents: "none" });
      document.body.appendChild(el);
    }
    el.textContent = txt;
  }, texto);
  await p.waitForTimeout(3500);
};
const semLegenda = () => p.evaluate(() => document.getElementById("__legenda_demo")?.remove());
const tela = async (nome, cheia = false) => { await semLegenda(); await p.screenshot({ path: `${out}/${nome}.png`, fullPage: cheia }); };

await p.goto(URL);
await p.getByRole("heading", { name: "Entenda sua fatura" }).waitFor({ timeout: 60000 });
await tela("01-inicio");
await legenda("1. A pessoa abre o Fatura Aberta no navegador (serviço público no Render)");
await p.getByRole("button", { name: "Começar", exact: true }).click();

await legenda("2. Envia o PDF da fatura (sintético) e autoriza o processamento");
await p.locator("#pdf-fatura").setInputFiles(PDF);
await p.getByRole("checkbox", { name: /concordo com o processamento/i }).check();
t = Date.now();
await p.getByRole("button", { name: "Enviar arquivo para leitura" }).click();
await p.getByText(/campos lidos do PDF/i).waitFor({ timeout: 120000 });
anotar("extração do PDF:", Date.now() - t, "ms");
await p.locator("#mesReferencia").scrollIntoViewIfNeeded();
await legenda("3. A extração preenche os campos; a pessoa confere e corrige antes da análise");
await tela("02-campos-lidos", true);

await p.locator("#pergunta").fill(PERGUNTA);
await p.locator("#pergunta").scrollIntoViewIfNeeded();
await legenda("4. Faz uma pergunta em linguagem natural junto com a fatura");
await tela("03-pergunta");

t = Date.now();
await p.getByRole("button", { name: "Confirmar e conferir" }).click();
await p.getByRole("heading", { name: "Cartões de decisão" }).waitFor({ timeout: 120000 });
anotar("análise + agentes:", Date.now() - t, "ms");
await p.waitForTimeout(800);
await legenda("5. Motor de regras (nível A), tabela ANEEL (nível B) e agentes com RAG respondem juntos");
await tela("04-resultado-completo", true);

const resp = p.getByRole("heading", { name: "Resposta à sua pergunta" });
if (await resp.count()) {
  await resp.scrollIntoViewIfNeeded();
  await legenda("6. Resposta dos agentes, auditada e com citação da norma vigente");
  await tela("05-resposta-pergunta");
}

await p.getByRole("button", { name: "Nível B", exact: true }).click();
await p.getByRole("heading", { name: "Cartões de decisão" }).scrollIntoViewIfNeeded();
await legenda("7. Cada cartão traz categoria, nível de evidência e fonte oficial com data");
await tela("06-filtro-nivel-b");
await p.getByRole("button", { name: "Todos", exact: true }).click();

const registro = p.locator(".decision-registro summary").first();
await registro.scrollIntoViewIfNeeded();
await registro.click();
await legenda("8. O registro da conferência mostra regra, cálculo, data da consulta e limitações");
await tela("07-registro-auditavel");

const download = p.waitForEvent("download");
await p.getByRole("button", { name: "Baixar relatório" }).click();
const arquivo = await download;
await arquivo.saveAs(`${out}/relatorio-baixado.txt`);
await legenda("9. O relatório pode ser baixado para pedir esclarecimento à distribuidora");

// Segunda modalidade: foto.
await p.getByRole("button", { name: "Editar dados" }).click().catch(() => {});
const foto = p.locator("#foto-fatura");
if (await foto.count()) {
  await foto.scrollIntoViewIfNeeded();
  await legenda("10. Também aceita foto da fatura: o OCR lê a imagem dentro do serviço");
  await foto.setInputFiles(FOTO);
  const cb = p.getByRole("checkbox", { name: /concordo com o processamento/i });
  if (!(await cb.isChecked())) await cb.check();
  t = Date.now();
  await p.getByRole("button", { name: "Enviar arquivo para leitura" }).click();
  await p.getByRole("button", { name: "Cancelar leitura" }).waitFor({ state: "visible", timeout: 10000 }).catch(() => {});
  await p.getByRole("button", { name: "Cancelar leitura" }).waitFor({ state: "detached", timeout: 300000 });
  const msg = await p.locator('.fluxo-arquivos [role="status"], .fluxo-arquivos [role="alert"]').allInnerTexts();
  anotar("mensagem após a foto:", JSON.stringify(msg));
  anotar("leitura da foto:", Date.now() - t, "ms");
  await p.waitForTimeout(800);
  await legenda("11. Os campos lidos da foto voltam para confirmação, como no PDF");
  await tela("08-foto-campos-lidos", true);
}

await legenda("Fim: jornada completa com dados sintéticos, do envio à resposta final");
const video = p.video();
await contexto.close();
if (video) fs.renameSync(await video.path(), `${out}/jornada-s6.webm`);
await navegador.close();

const metricas = await (await fetch(`${URL}/api/metricas`)).json();
const resumo = Object.fromEntries(Object.entries(respostas).map(([k, v]) => [k, {
  status: v.status, request_id: v.request_id, agentes: v.corpo?.agentes, origem: v.corpo?.origem, aviso: v.corpo?.aviso,
  achados: v.corpo?.achados?.length ?? v.corpo?.achados_motor?.length,
  niveis: (v.corpo?.achados ?? []).reduce((a, x) => ((a[x.nivel] = (a[x.nivel] || 0) + 1), a), {}),
}]));
fs.writeFileSync(`${out}/respostas-api.json`, JSON.stringify(respostas, null, 2));
anotar("resumo das chamadas:", JSON.stringify(resumo, null, 1));
anotar("/api/metricas:", JSON.stringify(metricas));
anotar("erros no console:", erros.length, JSON.stringify(erros.slice(0, 3)));
fs.writeFileSync(`${out}/log-demo.txt`, `${new Date().toISOString()} ${URL}\n${log.join("\n")}\n`);
