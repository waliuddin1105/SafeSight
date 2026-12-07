import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "tests",
  testMatch: ["alerts.spec.ts", "routing.spec.ts"],
  use: { baseURL: "http://127.0.0.1:5174", headless: true, channel: "chrome", launchOptions: { executablePath: process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE } },
  webServer: { command: "npm run dev -- --port 5174", url: "http://127.0.0.1:5174", reuseExistingServer: true, timeout: 30000 },
  workers: 1,
});
