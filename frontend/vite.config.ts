import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import react from "@vitejs/plugin-react";
import { defineConfig, type Connect, type Plugin } from "vite";

const version = readFileSync(resolve(import.meta.dirname, "../VERSION"), "utf-8").trim();

/** Seiten unter /app liefern die Anwendung, alles andere das Warnportal – im Betrieb übernimmt das nginx. */
const appRoutes: Connect.NextHandleFunction = (req, _res, next) => {
  const path = (req.url ?? "").split("?")[0] ?? "";
  if (/^\/app(\/|$)/.test(path) && !/\.[a-z0-9]+$/i.test(path)) req.url = "/app/index.html";
  next();
};
const appFallback: Plugin = {
  name: "app-fallback",
  configureServer: (server) => void server.middlewares.use(appRoutes),
  configurePreviewServer: (server) => void server.middlewares.use(appRoutes),
};

export default defineConfig({
  plugins: [react(), appFallback],
  define: { __APP_VERSION__: JSON.stringify(version) },
  server: { fs: { allow: [".."] }, proxy: { "/api": "http://127.0.0.1:8000" } },
  build: {
    sourcemap: false,
    // Keine data:-Adressen, damit die Content-Security-Policy streng bleiben kann.
    assetsInlineLimit: 0,
    rollupOptions: {
      input: {
        portal: resolve(import.meta.dirname, "index.html"),
        app: resolve(import.meta.dirname, "app/index.html"),
      },
    },
  },
});
