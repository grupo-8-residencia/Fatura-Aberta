/* global importScripts, self, caches */
importScripts("/pwa-build.js");

const prefixo = "fatura-aberta-";
const nomeCache = prefixo + self.FATURA_BUILD;
const paginaOffline = "/offline.html";
const recursosPublicos = new Set([
  paginaOffline,
  "/offline.css",
  "/manifest.webmanifest",
  "/icones/192.png",
  "/icones/512.png",
  "/icones/maskable-512.png",
  "/icones/180.png",
]);

self.addEventListener("install", (evento) => {
  evento.waitUntil(
    caches.open(nomeCache).then((cache) => cache.addAll([...recursosPublicos])),
  );
});

self.addEventListener("activate", (evento) => {
  evento.waitUntil((async () => {
    const nomes = await caches.keys();
    await Promise.all(nomes.filter((nome) =>
      nome.startsWith(prefixo) && nome !== nomeCache
    ).map((nome) => caches.delete(nome)));
    await self.clients.claim();
  })());
});

self.addEventListener("message", (evento) => {
  if (evento.data === "ATIVAR_ATUALIZACAO") {
    evento.waitUntil(self.skipWaiting());
  }
});

async function navegar(request) {
  try {
    return await fetch(request);
  } catch {
    const cache = await caches.open(nomeCache);
    return (await cache.match(paginaOffline)) ?? Response.error();
  }
}

async function recursoPublico(request) {
  const cache = await caches.open(nomeCache);
  const salvo = await cache.match(request);
  if (salvo) return salvo;

  const resposta = await fetch(request);
  if (resposta.ok && !resposta.redirected && resposta.type === "basic" &&
      !/\b(?:private|no-store)\b/i.test(resposta.headers.get("Cache-Control") ?? "")) {
    try {
      await cache.put(request, resposta.clone());
    } catch {
      // A resposta da rede continua disponível se o armazenamento estiver cheio.
    }
  }
  return resposta;
}

self.addEventListener("fetch", (evento) => {
  const { request } = evento;
  const url = new URL(request.url);
  if (request.method !== "GET" || url.origin !== self.location.origin ||
      url.pathname === "/api" || url.pathname.startsWith("/api/")) return;

  if (request.mode === "navigate") {
    evento.respondWith(navegar(request));
  } else if (!url.search && (recursosPublicos.has(url.pathname) ||
    url.pathname.startsWith("/_next/static/"))) {
    evento.respondWith(recursoPublico(request));
  }
});
