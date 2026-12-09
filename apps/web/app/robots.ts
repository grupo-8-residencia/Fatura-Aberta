import type { MetadataRoute } from "next";

export default function robots(): MetadataRoute.Robots {
  const origem = process.env.FA_URL_PUBLICA;
  return {
    rules: { userAgent: "*", allow: "/", disallow: ["/api/", "/offline.html"] },
    ...(origem ? { sitemap: new URL("/sitemap.xml", origem).href } : {}),
  };
}
