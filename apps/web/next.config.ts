import type { NextConfig } from "next";

const apiInterna = (process.env.FA_PROXY_API_URL || "http://127.0.0.1:8000").replace(/\/$/, "");
const apiPublica = process.env.NEXT_PUBLIC_API_URL;
const origemApi = apiPublica?.startsWith("https://") ? new URL(apiPublica).origin : "";
const desenvolvimento = process.env.NODE_ENV === "development" && !process.env.VITEST;
const origensDesenvolvimento = desenvolvimento
  ? [
      "127.0.0.1",
      "localhost",
      ...(process.env.FIGMA && process.env.FIGMA_PUBLIC_URL
        ? [new URL(process.env.FIGMA_PUBLIC_URL).hostname]
        : []),
    ]
  : undefined;
const politica = [
  "default-src 'self'",
  "base-uri 'none'",
  "object-src 'none'",
  "frame-ancestors 'none'",
  "form-action 'self'",
  "img-src 'self' data: blob:",
  "worker-src 'self'",
  "style-src 'self' 'unsafe-inline'",
  `script-src 'self' 'unsafe-inline'${desenvolvimento ? " 'unsafe-eval'" : ""}`,
  `connect-src 'self' ${origemApi}${desenvolvimento ? " ws: http://localhost:8000 http://127.0.0.1:8000" : ""}`.trim(),
].join("; ");
const recursosRevalidaveis = [
  "/",
  "/manifest.webmanifest",
  "/sw.js",
  "/pwa-build.js",
  "/offline.html",
  "/offline.css",
];

const nextConfig: NextConfig = {
  output: "standalone",
  allowedDevOrigins: origensDesenvolvimento,
  poweredByHeader: false,
  experimental: { proxyTimeout: 360000, proxyClientMaxBodySize: "14mb" },
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${apiInterna}/:path*` }];
  },
  async headers() {
    return [
      {
        source: "/:path*",
        headers: [
          { key: "Content-Security-Policy", value: politica },
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "Referrer-Policy", value: "no-referrer" },
          { key: "Permissions-Policy", value: "camera=(self), microphone=(), geolocation=()" },
          ...(desenvolvimento
            ? []
            : [{ key: "Strict-Transport-Security", value: "max-age=31536000" }]),
        ],
      },
      ...recursosRevalidaveis.map((source) => ({
        source,
        headers: [{ key: "Cache-Control", value: "no-cache, must-revalidate" }],
      })),
    ];
  },
};

export default nextConfig;
