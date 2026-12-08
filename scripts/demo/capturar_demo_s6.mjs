/**
 * Grava a jornada completa da demonstração da S6 no serviço público, só com dados sintéticos:
 * PDF + pergunta, análise (níveis A e B, agentes e RAG), registro auditável, relatório e foto.
 *
 * Use as dependências de apps/web/package-lock.json e o Chromium do Playwright.
 *   npm ci --prefix apps/web
 *   node apps/web/node_modules/playwright/cli.js install chromium
 *   node scripts/demo/capturar_demo_s6.mjs ./gravacao-s6 .
 * Variável: FA_WEB_URL (padrão https://fatura-aberta.onrender.com; use http://127.0.0.1:3000 para o Compose).
 * FA_E2E_OLLAMA=1 usa a pergunta sobre o art. 285 e exige uma resposta auditada do modelo.
 * Saída: capturas 01 a 08, jornada-s6.webm, respostas-api.json, log-demo.txt e o relatório baixado.
 */
import assert from "node:assert/strict";
import fs from "node:fs";
import { createRequire } from "node:module";
import path from "node:path";

const requerer = createRequire(new URL("../../apps/web/package.json", import.meta.url));
const { chromium } = requerer("@playwright/test");

const [out, raiz] = process.argv.slice(2);
assert.ok(out && raiz, "Informe a pasta de saída e a raiz do repositório.");
const endereco = new URL(process.env.FA_WEB_URL ?? "https://fatura-aberta.onrender.com");
assert.ok(["http:", "https:"].includes(endereco.protocol) && !endereco.username && !endereco.password,
  "Informe uma URL HTTP ou HTTPS sem credenciais.");
const base = endereco.origin;
const PDF = path.join(raiz, "docs/assets/demo-s5/fatura-sintetica-demo.pdf");
const FOTO = path.join(raiz, "dados/benchmark/sinteticas/fotos/foto-01.jpg");
const exigirOllama = process.env.FA_E2E_OLLAMA === "1";
const PERGUNTA = exigirOllama
  ? "Como o consumo desta fatura deve ser ajustado se o intervalo entre leituras passar de 33 dias?"
  : "O consumo informado confere com as leituras do medidor?";
fs.mkdirSync(out, { recursive: true });

const log = [];
const anotar = (...m) => { const l = m.join(" "); log.push(l); console.log(l); };

// 0. Acorda o serviço (plano gratuito hiberna) e registra a prontidão.
let t = Date.now();
async function consultar(rota) {
  const resposta = await fetch(base + rota, { signal: AbortSignal.timeout(120_000) });
  assert.equal(resposta.status, 200, `${rota} devolveu HTTP ${resposta.status}`);
  return resposta.json();
}

const ready = await consultar("/api/ready");
anotar("/api/ready", JSON.stringify(ready), `(${Date.now() - t} ms)`);

const navegador = await chromium.launch({ slowMo: 250 });
try {
  const contexto = await navegador.newContext({
    viewport: { width: 1280, height: 800 },
    recordVideo: { dir: out, size: { width: 1280, height: 800 } },
    acceptDownloads: true,
    colorScheme: "light",
  });
  const p = await contexto.newPage();
  let errosConsole = 0;
  let errosPagina = 0;
  p.on("console", (mensagem) => { if (mensagem.type() === "error") errosConsole++; });
  p.on("pageerror", () => { errosPagina++; });
  const respostas = {};
  async function capturarPost(rota) {
    const resposta = await p.waitForResponse(
      (res) => res.url() === base + rota && res.request().method() === "POST",
      { timeout: 300_000 },
    );
    assert.equal(resposta.status(), 200, `${rota} devolveu HTTP ${resposta.status()}`);
    const id = resposta.headers()["x-request-id"];
    assert.ok(id, `Falta X-Request-ID em ${rota}`);
    const corpo = await resposta.json();
    respostas[rota] = { status: resposta.status(), request_id: id, corpo };
    return corpo;
  }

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

  await p.goto(base);
  await p.getByRole("heading", { name: "Entenda sua fatura" }).waitFor({ timeout: 60000 });
  await tela("01-inicio");
  await legenda("1. A pessoa abre o Fatura Aberta no navegador");
  await p.getByRole("button", { name: "Começar", exact: true }).click();

  await legenda("2. Envia o PDF da fatura (sintético) e autoriza o processamento");
  await p.locator("#arquivo-fatura").setInputFiles(PDF);
  await p.getByRole("checkbox", { name: /concordo com o processamento/i }).check();
  t = Date.now();
  const [pdf] = await Promise.all([
    capturarPost("/api/extrair"),
    p.getByRole("button", { name: "Enviar arquivo para leitura" }).click(),
  ]);
  assert.equal(Number(pdf.fatura?.consumo_kwh), 120, "O PDF sintético deve informar 120 kWh");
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
  const [analise, pergunta] = await Promise.all([
    capturarPost("/api/analisar"),
    capturarPost("/api/perguntar"),
    p.getByRole("button", { name: "Confirmar e conferir" }).click(),
  ]);
  assert.equal(analise.agentes, "concluido", "A etapa de agentes da análise deve concluir");
  for (const nivel of ["A", "B"]) {
    assert.ok(analise.achados?.some((achado) => achado.nivel === nivel), `Faltam achados de nível ${nivel}`);
  }
  assert.equal(pergunta.modo, "fatura");
  assert.equal(pergunta.abstencao, false);
  assert.ok(pergunta.resposta?.trim() && pergunta.citacoes?.some((c) => c.ato && c.dispositivo && c.vigencia_inicio),
    "A resposta da demonstração deve citar uma norma vigente");
  assert.ok(["analista_auditado", "pesquisador_extrativo"].includes(pergunta.origem), "Origem inesperada");
  if (exigirOllama) {
    assert.equal(pergunta.origem, "analista_auditado", "O Auditor precisa aprovar a resposta do modelo");
    assert.ok(pergunta.citacoes.some((c) => c.dispositivo === "art. 285"), "Faltou a fonte da regra de leitura");
  }
  for (const agente of ["Motor", "Pesquisador", "Analista", "Auditor", "Comunicador"]) {
    assert.ok(pergunta.rastro?.some((passo) => passo.agente === agente), `Falta ${agente} no rastro`);
  }
  await p.getByRole("heading", { name: "Cartões de decisão" }).waitFor({ timeout: 120000 });
  anotar("análise + agentes:", Date.now() - t, "ms");
  await p.waitForTimeout(800);
  await legenda("5. Motor de regras (nível A), tabela ANEEL (nível B) e agentes com RAG respondem juntos");
  await tela("04-resultado-completo", true);

  const resp = p.getByRole("heading", { name: "Resposta à sua pergunta" });
  await resp.waitFor();
  await resp.scrollIntoViewIfNeeded();
  const origem = pergunta.origem === "analista_auditado" ? "redação aprovada pelo Auditor" : "trechos extraídos do corpus";
  await legenda(`6. Resposta com citação da norma vigente: ${origem}`);
  await tela("05-resposta-pergunta");

  await p.getByRole("button", { name: /^Nível B \(/ }).click();
  await p.getByRole("heading", { name: "Cartões de decisão" }).scrollIntoViewIfNeeded();
  await legenda("7. Cada cartão traz categoria, nível de evidência e fonte oficial com data");
  await tela("06-filtro-nivel-b");
  await p.getByRole("button", { name: /^Todos \(/ }).click();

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
  await p.getByText("Mais ações", { exact: true }).click();
  await p.getByRole("button", { name: "Editar dados" }).click();
  // Depois da primeira leitura, o envio fica recolhido para dar espaço aos campos.
  await p.getByText("Trocar o arquivo ou a forma de envio").click();
  const foto = p.locator("#arquivo-fatura");
  await foto.scrollIntoViewIfNeeded();
  await legenda("10. A pessoa envia uma foto sintética para leitura");
  await foto.setInputFiles(FOTO);
  await p.getByRole("checkbox", { name: /concordo com o processamento/i }).check();
  t = Date.now();
  const [leituraFoto] = await Promise.all([
    capturarPost("/api/extrair-foto"),
    p.getByRole("button", { name: "Enviar arquivo para leitura" }).click(),
  ]);
  assert.ok(leituraFoto.fatura || leituraFoto.candidata, "A foto deve retornar campos para conferência");
  await p.getByText(/campos lidos da foto/i).waitFor({ timeout: 120_000 });
  anotar("leitura da foto:", Date.now() - t, "ms");
  await legenda("11. Os campos lidos da foto voltam para confirmação, como no PDF");
  await tela("08-foto-campos-lidos", true);

  await legenda("Fim: jornada completa com dados sintéticos, do envio à resposta final");
  const video = p.video();
  await contexto.close();
  assert.ok(video, "A captura deve produzir um vídeo");
  fs.renameSync(await video.path(), `${out}/jornada-s6.webm`);

  const metricas = await consultar("/api/metricas");
  const resumo = Object.fromEntries(Object.entries(respostas).map(([k, v]) => [k, {
    status: v.status, request_id: v.request_id, agentes: v.corpo?.agentes, origem: v.corpo?.origem, aviso: v.corpo?.aviso,
    achados: v.corpo?.achados?.length ?? v.corpo?.achados_motor?.length,
    niveis: (v.corpo?.achados ?? []).reduce((a, x) => ((a[x.nivel] = (a[x.nivel] || 0) + 1), a), {}),
  }]));
  fs.writeFileSync(`${out}/respostas-api.json`, JSON.stringify(respostas, null, 2));
  anotar("resumo das chamadas:", JSON.stringify(resumo, null, 1));
  anotar("/api/metricas:", JSON.stringify(metricas));
  anotar("erros no console:", errosConsole, "erros da página:", errosPagina);
  fs.writeFileSync(`${out}/log-demo.txt`, `${new Date().toISOString()} ${base}\n${log.join("\n")}\n`);
  assert.equal(errosConsole + errosPagina, 0, "O navegador registrou erros durante a jornada");
} finally {
  await navegador.close();
}
