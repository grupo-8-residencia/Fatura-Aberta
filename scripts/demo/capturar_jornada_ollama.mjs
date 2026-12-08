/**
 * Grava a jornada local com Ollama usando a fatura sintética da demonstração.
 * Uso: node scripts/demo/capturar_jornada_ollama.mjs <saida> <raiz-do-repo> <rotulo> [video]
 */
import assert from "node:assert/strict";
import fs from "node:fs";
import { createRequire } from "node:module";
import path from "node:path";

const requerer = createRequire(new URL("../../apps/web/package.json", import.meta.url));
const { chromium } = requerer("@playwright/test");

const [saida, raiz, rotulo, comVideo] = process.argv.slice(2);
assert.ok(saida && raiz && rotulo, "Informe a pasta de saída, a raiz do repositório e o rótulo.");
const endereco = process.env.FA_WEB_URL ?? "http://localhost:3000";
const pdf = path.join(raiz, "docs/assets/demo-s5/fatura-sintetica-demo.pdf");
const pergunta = "Como o consumo desta fatura deve ser ajustado se o intervalo entre leituras passar de 33 dias?";
fs.mkdirSync(saida, { recursive: true });

const navegador = await chromium.launch({ slowMo: comVideo ? 200 : 0 });
try {
  const tamanho = { width: 1280, height: 800 };
  const contexto = await navegador.newContext({
    viewport: tamanho,
    colorScheme: "light",
    ...(comVideo ? { recordVideo: { dir: saida, size: tamanho } } : {}),
  });
  const pagina = await contexto.newPage();
  let errosConsole = 0;
  pagina.on("console", (mensagem) => {
    if (mensagem.type() === "error") errosConsole++;
  });

  const legenda = async (texto) => {
    if (!comVideo) return;
    await pagina.evaluate((mensagem) => {
      let elemento = document.getElementById("__legenda_ollama");
      if (!elemento) {
        elemento = document.createElement("div");
        elemento.id = "__legenda_ollama";
        Object.assign(elemento.style, {
          position: "fixed", left: "50%", bottom: "24px", transform: "translateX(-50%)",
          zIndex: 99999, background: "rgba(15,40,35,.92)", color: "#fff", padding: "10px 18px",
          borderRadius: "10px", font: "600 17px system-ui, sans-serif", maxWidth: "90%",
          textAlign: "center", pointerEvents: "none",
        });
        document.body.appendChild(elemento);
      }
      elemento.textContent = mensagem;
    }, texto);
    await pagina.waitForTimeout(3500);
  };
  const caminho = (nome) => path.join(saida, `${rotulo}-${nome}`);
  const tela = async (nome, inteira = false) => {
    await pagina.evaluate(() => document.getElementById("__legenda_ollama")?.remove());
    await pagina.screenshot({ path: caminho(`${nome}.png`), fullPage: inteira });
  };

  await pagina.goto(endereco);
  await pagina.getByRole("heading", { name: "Entenda sua fatura" }).waitFor({ timeout: 60_000 });
  await legenda("1. Aplicação rodando localmente, com o Ollama no próprio computador");
  await pagina.getByRole("button", { name: "Começar", exact: true }).click();
  await pagina.locator("#pdf-fatura").setInputFiles(pdf);
  await pagina.getByRole("checkbox", { name: /concordo com o processamento/i }).check();
  await legenda("2. Envia o PDF sintético e autoriza o processamento");
  await pagina.getByRole("button", { name: "Enviar arquivo para leitura" }).click();
  await pagina.getByText(/campos lidos do PDF/i).waitFor({ timeout: 120_000 });
  await pagina.locator("#mesReferencia").scrollIntoViewIfNeeded();
  await legenda("3. Confere as leituras (1.000 e 1.120 kWh) antes da análise");
  await tela("01-campos-lidos");
  await pagina.locator("#pergunta").fill(pergunta);
  await pagina.locator("#pergunta").scrollIntoViewIfNeeded();
  await legenda("4. Pergunta sobre a própria fatura");

  const inicio = Date.now();
  const [resposta] = await Promise.all([
    pagina.waitForResponse(
      (r) => r.url().endsWith("/perguntar") && r.request().method() === "POST",
      { timeout: 180_000 },
    ),
    pagina.getByRole("button", { name: "Confirmar e conferir" }).click(),
  ]);
  const ms = Date.now() - inicio;
  assert.equal(resposta.status(), 200, "/perguntar precisa devolver HTTP 200");
  const requestId = await resposta.headerValue("x-request-id");
  assert.ok(requestId, "Falta X-Request-ID em /perguntar");
  const corpo = await resposta.json();
  assert.equal(corpo.modo, "fatura", "A resposta deve considerar a fatura");
  assert.equal(corpo.origem, "analista_auditado", "A gravação exige uma resposta aprovada pelo Auditor");
  assert.equal(corpo.abstencao, false, "A resposta da demonstração não pode ser uma abstenção");
  assert.ok(corpo.citacoes?.some((c) => c.ato && c.dispositivo === "art. 285" && c.vigencia_inicio),
    "A fundamentação da demonstração deve citar o art. 285 com sua vigência");

  const cartao = pagina.getByRole("region", { name: "Resposta à sua pergunta" });
  await cartao.waitFor({ timeout: 60_000 });
  await cartao.scrollIntoViewIfNeeded();
  await legenda("5. Motor (120 kWh), RAG e Ollama: fundamentação redigida e aprovada pelo Auditor");
  await tela("02-resposta-pergunta");
  await cartao.screenshot({ path: caminho("03-cartao-resposta.png") });
  await tela("04-resultado-completo", true);

  const resumo = {
    rotulo, status: resposta.status(), request_id: requestId, ms, modo: corpo.modo, origem: corpo.origem,
    abstencao: corpo.abstencao,
    citacoes: corpo.citacoes.map((c) => `${c.ato ?? ""} ${c.dispositivo ?? ""}`.trim()),
    texto_cartao: await cartao.innerText(), erros_console: errosConsole,
  };
  fs.writeFileSync(caminho("resposta-perguntar.json"), JSON.stringify(corpo, null, 2));
  fs.writeFileSync(caminho("resumo.json"), JSON.stringify(resumo, null, 2));
  console.log(JSON.stringify(resumo, null, 1));

  const video = pagina.video();
  await contexto.close();
  if (video) fs.renameSync(await video.path(), caminho("jornada.webm"));
} finally {
  await navegador.close();
}
