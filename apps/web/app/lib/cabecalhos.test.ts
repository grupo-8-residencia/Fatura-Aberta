import { describe, expect, it } from "vitest";
import nextConfig from "../../next.config";

type Cabecalhos = { source: string; headers: { key: string; value: string }[] }[];

async function cabecalhosDe(source: string): Promise<Map<string, string>> {
  const regras = (await nextConfig.headers?.()) as Cabecalhos;
  const regra = regras.find((item) => item.source === source);
  expect(regra, `sem regra de headers para ${source}`).toBeDefined();
  return new Map(regra!.headers.map(({ key, value }) => [key, value]));
}

describe("headers de segurança do web (#181)", () => {
  it("aplica CSP, nosniff, Referrer-Policy e Permissions-Policy a todas as rotas", async () => {
    const headers = await cabecalhosDe("/:path*");

    expect(headers.get("X-Content-Type-Options")).toBe("nosniff");
    expect(headers.get("Referrer-Policy")).toBe("no-referrer");
    expect(headers.get("Permissions-Policy")).toContain("microphone=()");
    expect(headers.get("Content-Security-Policy")).toBeTruthy();
    expect(headers.get("Strict-Transport-Security")).toBe("max-age=31536000");
  });

  it("restringe a CSP à própria origem, sem frames, plugins nem base alternativa", async () => {
    const csp = (await cabecalhosDe("/:path*")).get("Content-Security-Policy") ?? "";
    const diretivas = new Map(
      csp.split(";").map((parte) => {
        const [nome, ...valores] = parte.trim().split(/\s+/);
        return [nome, valores.join(" ")] as const;
      }),
    );

    expect(diretivas.get("default-src")).toBe("'self'");
    expect(diretivas.get("frame-ancestors")).toBe("'none'");
    expect(diretivas.get("object-src")).toBe("'none'");
    expect(diretivas.get("base-uri")).toBe("'none'");
    expect(diretivas.get("script-src")).not.toContain("'unsafe-eval'");
  });

  it("não anuncia o framework no cabeçalho X-Powered-By", () => {
    expect(nextConfig.poweredByHeader).toBe(false);
  });
});
