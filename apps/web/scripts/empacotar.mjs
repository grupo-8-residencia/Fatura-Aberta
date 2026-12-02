import { createHash } from "node:crypto";
import { cp, readFile, writeFile } from "node:fs/promises";

const standalone = ".next/standalone";
await Promise.all([
  cp("public", `${standalone}/public`, { recursive: true }),
  cp(".next/static", `${standalone}/.next/static`, { recursive: true }),
]);

const buildId = (await readFile(".next/BUILD_ID", "utf8")).trim();
const worker = await readFile("public/sw.js");
const versao = createHash("sha256").update(buildId).update(worker).digest("hex").slice(0, 20);
await writeFile(
  `${standalone}/public/pwa-build.js`,
  `self.FATURA_BUILD = ${JSON.stringify(versao)};\n`,
);
