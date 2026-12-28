import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: "./e2e",
  fullyParallel: true,
  timeout: 15_000,
  use: {
    baseURL: "http://127.0.0.1:4173",
    browserName: "chromium",
    // Ohne Farbübergänge, damit axe nie einen Zwischenton misst.
    contextOptions: { reducedMotion: "reduce" },
    launchOptions: process.env.CHROMIUM_PATH
      ? { executablePath: process.env.CHROMIUM_PATH, args: ["--no-sandbox"] }
      : {},
  },
  webServer: {
    command: "npm run dev -- --host 127.0.0.1 --port 4173 --strictPort",
    url: "http://127.0.0.1:4173",
  },
});
