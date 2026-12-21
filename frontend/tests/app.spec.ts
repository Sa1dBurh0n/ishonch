import { test, expect } from "@playwright/test";
for (const width of [390, 1280, 320]) {
  test("layout " + width, async ({ page }) => {
    await page.setViewportSize({ width, height: 850 });
    const errors: string[] = [];
    page.on("pageerror", (e) => errors.push(e.message));
    await page.goto("/");
    await expect(page.locator("textarea")).toBeVisible();
    await page.waitForTimeout(600);
    await page.screenshot({ path: "test-results/" + width + ".png" });
    await expect(page.locator("nav button")).toHaveCount(4);
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(width);
    await page.locator(".round").click();
    await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
    await page.waitForTimeout(400);
    await page.screenshot({ path: "test-results/" + width + "-dark.png" });
    await page.locator(".chip").last().click();
    await page.getByText("O‘zbekcha").click();
    await expect(page.locator("h1")).toContainText("Ishonishdan");
    expect(errors).toEqual([]);
  });
}
test("flow", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 812 });
  await page.goto("/");
  const tabs = page.locator("nav button");
  await tabs.nth(1).click();
  await page.locator("label").click();
  await expect(page.locator("input")).toBeChecked();
  await tabs.first().click();
  await page.locator(".heading button").click();
  await expect(page.locator(".examples button")).toHaveCount(15);
  await page.locator(".examples button").first().click();
  await page.locator(".primary").click();
  await expect(page.locator("h1")).toHaveText("Высокий риск");
  await expect(page.locator("mark").first()).toBeVisible();
  await page.screenshot({ path: "test-results/risk.png", fullPage: true });
  await page.getByText("Сообщить об ошибке").click();
  await expect(page.getByText("Отзыв принят")).toBeVisible();
  await tabs.nth(1).click();
  await expect(page.locator(".row")).toHaveCount(1);
  await page.locator("select").first().selectOption("low");
  await expect(page.locator(".row")).toHaveCount(0);
  await page.locator("select").first().selectOption("high");
  page.on("dialog", (dialog) => dialog.accept());
  await page.locator(".row button").click();
  await expect(page.locator(".row")).toHaveCount(0);
  await tabs.nth(2).click();
  await page.locator(".panel").first().click();
  await page.locator(".panel").last().click();
  await expect(page.getByText("Верно")).toBeVisible();
  await tabs.last().click();
  await expect(page.getByText("Конфиденциальность")).toBeVisible();
});
test("mobile OCR and private share", async ({ page }) => {
  await page.addInitScript(() => {
    let clipboard = "";
    Object.defineProperty(navigator, "share", {
      configurable: true,
      value: async ({ text }: ShareData) => {
        document.body.dataset.shared = text;
      },
    });
    Object.defineProperty(navigator, "clipboard", {
      value: {
        writeText: async (text: string) => {
          clipboard = text;
        },
        readText: async () => clipboard,
      },
    });
  });
  await page.setViewportSize({ width: 360, height: 740 });
  await page.goto("/");
  await page.locator("input[type=file]").setInputFiles("../demo/ocr.png");
  await page.locator(".primary").click();
  await expect(page.locator("h1")).toHaveText("Высокий риск", { timeout: 45000 });
  await page.locator("summary").click();
  await expect(page.getByText("Распознаём текст")).toBeVisible();
  await page.getByText("Поделиться без исходного текста").click();
  const value = await page.locator("body").getAttribute("data-shared");
  expect(value).toContain("ISHONCH");
  expect(value).not.toContain("Срочно сообщите");
  await page.evaluate(() => Object.defineProperty(navigator, "share", { value: undefined }));
  await page.getByText("Поделиться без исходного текста").click();
  expect(await page.evaluate(() => navigator.clipboard.readText())).toBe(value);
  await page.getByText("Проверить ещё").click();
  await page.evaluate(() => navigator.clipboard.writeText("https://payme.uz https://payme-verify.example"));
  await page.locator(".tools button").first().click();
  await expect(page.locator("textarea")).toHaveValue(/payme-verify/);
  await page.locator(".primary").click();
  await expect(page.locator(".domain")).toHaveCount(2);
  await page.locator("nav button").nth(1).click();
  await expect(page.locator(".row")).toHaveCount(0);
});
