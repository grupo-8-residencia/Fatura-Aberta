// Jornada local com Ollama (docs/operacao/ollama-local.md), só com dados sintéticos.
// Uso: node scripts/demo/capturar_jornada_ollama.mjs <saida> <raiz-do-repo> <rotulo> [video]
// Use localhost (não 127.0.0.1) com o next dev: o servidor de desenvolvimento bloqueia a hidratação vinda de outra origem.
import { chromium } from "playwright-core";
import fs from "node:fs";
import path from "node:path";
const [out, raiz, rotulo, comVideo] = process.argv.slice(2);
const URL = process.env.FA_WEB_URL ?? "http://localhost:3000";
const PDF = path.join(raiz, "docs/assets/demo-s5/fatura-sintetica-demo.pdf");
const PERGUNTA = "Como o consumo desta fatura deve ser ajustado se o intervalo entre leituras passar de 33 dias?";
fs.mkdirSync(out, { recursive: true });
const nav = await chromium.launch({ channel: "chrome", slowMo: comVideo ? 200 : 0 });
const ctx = await nav.newContext({ viewport: { width: 1280, height: 800 }, colorScheme: "light",
  ...(comVideo ? { recordVideo: { dir: out, size: { width: 1280, height: 800 } } } : {}) });
const p = await ctx.newPage();
const erros = []; p.on("console", (m) => m.type() === "error" && erros.push(m.text()));
const legenda = async (txt) => { if (!comVideo) return; await p.evaluate((t) => {
  let el = document.getElementById("__leg"); if (!el) { el = document.createElement("div"); el.id = "__leg";
  Object.assign(el.style, { position: "fixed", left: "50%", bottom: "24px", transform: "translateX(-50%)", zIndex: 99999,
    background: "rgba(15,40,35,.92)", color: "#fff", padding: "10px 18px", borderRadius: "10px",
    font: "600 17px system-ui, sans-serif", maxWidth: "90%", textAlign: "center", pointerEvents: "none" });
  document.body.appendChild(el); } el.textContent = t; }, txt); await p.waitForTimeout(3500); };
const tela = async (nome, cheia = false) => { await p.evaluate(() => document.getElementById("__leg")?.remove());
  await p.screenshot({ path: `${out}/${rotulo}-${nome}.png`, fullPage: cheia }); };

await p.goto(URL);
await p.getByRole("heading", { name: "Entenda sua fatura" }).waitFor({ timeout: 60000 });
await legenda("1. Aplicação rodando localmente, com o Ollama no próprio computador");
await p.getByRole("button", { name: "Começar", exact: true }).click();
await p.locator("#pdf-fatura").setInputFiles(PDF);
await p.getByRole("checkbox", { name: /concordo com o processamento/i }).check();
await legenda("2. Envia o PDF sintético e autoriza o processamento");
await p.getByRole("button", { name: "Enviar arquivo para leitura" }).click();
await p.getByText(/campos lidos do PDF/i).waitFor({ timeout: 120000 });
await p.locator("#mesReferencia").scrollIntoViewIfNeeded();
await legenda("3. Confere as leituras (1.000 e 1.120 kWh) antes da análise");
await tela("01-campos-lidos");
await p.locator("#pergunta").fill(PERGUNTA);
await p.locator("#pergunta").scrollIntoViewIfNeeded();
await legenda("4. Pergunta sobre a própria fatura");
const pr = p.waitForResponse((r) => r.url().endsWith("/perguntar") && r.request().method() === "POST", { timeout: 180000 });
const t = Date.now();
await p.getByRole("button", { name: "Confirmar e conferir" }).click();
const r = await pr; const ms = Date.now() - t;
const corpo = await r.json();
const cartao = p.getByRole("region", { name: "Resposta à sua pergunta" });
await cartao.waitFor({ timeout: 60000 });
await cartao.scrollIntoViewIfNeeded();
await legenda("5. Motor (120 kWh), RAG e Ollama: fundamentação redigida e aprovada pelo Auditor");
await tela("02-resposta-pergunta");
await cartao.screenshot({ path: `${out}/${rotulo}-03-cartao-resposta.png` });
await tela("04-resultado-completo", true);
const resumo = { rotulo, status: r.status(), request_id: r.headers()["x-request-id"], ms, modo: corpo.modo, origem: corpo.origem,
  abstencao: corpo.abstencao, citacoes: (corpo.citacoes ?? []).map((c) => `${c.ato ?? ""} ${c.dispositivo ?? ""}`.trim()),
  texto_cartao: await cartao.innerText(), erros_console: erros.length };
fs.writeFileSync(`${out}/${rotulo}-resposta-perguntar.json`, JSON.stringify(corpo, null, 2));
fs.writeFileSync(`${out}/${rotulo}-resumo.json`, JSON.stringify(resumo, null, 2));
console.log(JSON.stringify(resumo, null, 1));
const v = p.video(); await ctx.close(); if (v) fs.renameSync(await v.path(), `${out}/${rotulo}-jornada.webm`);
await nav.close();
