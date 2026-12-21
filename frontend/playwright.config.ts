import { defineConfig } from "@playwright/test";
const port = process.env.TEST_PORT;
export default defineConfig({
  testDir: "tests",
  timeout: 60000,
  workers: 1,
  use: {
    baseURL: "http://127.0.0.1:" + port,
    channel: process.env.CHROME_CHANNEL || "chrome",
    locale: "ru-RU",
  },
});
