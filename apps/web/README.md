# Fatura Aberta na web

A interface Next.js recebe PDF, foto da câmera, foto da galeria ou valores digitados. Mostra os dados para revisão antes da conferência. Os cartões trazem o nível de evidência, os cálculos, as fontes e as limitações aplicáveis. O relatório pode ser baixado, impresso ou enviado ao compartilhamento do aparelho quando o navegador oferece essa opção.

## Rodar localmente

Com a API em `http://127.0.0.1:8000` e Node compatível com `package.json`:

```bash
npm ci
npm run dev
```

A interface usa as rotas da própria origem sob `/api`. Para redirecionar o Next a outra API, defina `FA_PROXY_API_URL` antes de iniciar o servidor local ou compilar a imagem.

## Validar

```bash
npm run lint
npm run typecheck
npm test
npm run build
npm start
```

O build de produção prepara a cópia standalone, com o manifesto, os ícones e o service worker. Para os testes de navegador, mantenha a API e o build de produção em execução:

```bash
npx playwright install chromium webkit
PLAYWRIGHT_BASE_URL=http://127.0.0.1:3000 npm run test:e2e
```

O perfil de produção com HTTPS e leitor de imagens está descrito no [guia de deploy](../../docs/operacao/deploy-observabilidade-carga.md).
