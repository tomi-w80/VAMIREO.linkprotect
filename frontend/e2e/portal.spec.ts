import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
test.beforeEach(async ({ page }) => {
  await page.route("**/api/branding", (r) =>
    r.fulfill({ json: { name: "", short_name: "", has_logo: false } }),
  );
});
const token = "a".repeat(48) + "." + "b".repeat(64);
test("blocked default, review request and cancellation", async ({ page }) => {
  await page.route("**/api/link/status", (route) =>
    route.fulfill({ json: { domain: "example[.]org", status: "review" } }),
  );
  await page.route("**/api/link/review", (route) =>
    route.fulfill({ json: { domain: "example[.]org", status: "requested", notify: false } }),
  );
  await page.goto("/link#token=" + token);
  await expect(page.getByRole("heading", { name: "Externer Link angehalten" })).toBeVisible();
  await expect(page.getByRole("img", { name: "VAMIREO.linkprotect" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Externe Seite öffnen" })).toHaveCount(0);
  expect(
    (await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21aa"]).analyze()).violations,
  ).toEqual([]);
  await page.getByRole("button", { name: "Prüfung bei der IT anfordern" }).click();
  await expect(page.getByRole("heading", { name: "Prüfung angefordert" })).toBeVisible();
  await expect(page.getByText("Ohne Anmeldung können wir Sie nicht benachrichtigen.")).toBeVisible();
  await page.getByRole("button", { name: "Aufruf abbrechen" }).click();
  await expect(page.getByRole("heading", { name: "Aufruf abgebrochen" })).toBeVisible();
  expect(new URL(page.url()).hash).toBe("");
});
test("dark mobile approved link requires explicit confirmation", async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 740 });
  await page.emulateMedia({ colorScheme: "dark" });
  await page.route("**/api/link/status", (route) =>
    route.fulfill({ json: { domain: "example[.]org", status: "approved" } }),
  );
  await page.goto("/link#token=" + token);
  const button = page.getByRole("button", { name: "Externe Seite öffnen" });
  await expect(button).toBeDisabled();
  await expect(page.getByRole("heading", { name: "Link zur Freigabe verfügbar" })).toBeVisible();
  expect(
    (await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21aa"]).analyze()).violations,
  ).toEqual([]);
  await page.getByRole("checkbox").check();
  await expect(button).toBeEnabled();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(360);
});
