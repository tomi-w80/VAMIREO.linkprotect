import { expect, test, type Route } from "@playwright/test";
import { expectAccessible, link, mockApi, reviewer } from "./mock";

test("Link prüfen: Adresse erst auf Wunsch, Freigabe mit Frist", async ({ page, context }) => {
  await context.grantPermissions(["clipboard-read", "clipboard-write"]);
  let sent: unknown;
  await mockApi(page, reviewer, {
    [`POST /api/work/links/${link.id}/inspect`]: { url: "https://example.org/pfad?id=1" },
    [`POST /api/work/links/${link.id}/decision`]: (route: Route) => {
      expect(route.request().headers()["x-csrf-token"]).toBe("f".repeat(64));
      sent = route.request().postDataJSON();
      return route.fulfill({ json: { status: "approved" } });
    },
  });
  await page.goto("/app/links?status=requested");
  await page.getByRole("button", { name: "Prüfen example.org" }).first().click();
  const dialog = page.getByRole("dialog", { name: "Link prüfen" });
  await expect(dialog.getByText("https://example.org")).toHaveCount(0);
  await expectAccessible(page);
  await dialog.getByRole("button", { name: "Vollständige Adresse anzeigen" }).click();
  await expect(dialog.getByText("https://example.org/pfad?id=1")).toBeVisible();
  await expect(dialog.getByRole("link")).toHaveCount(0);
  await dialog.getByRole("button", { name: "Adresse kopieren" }).click();
  await expect(dialog.getByText("Adresse kopiert.")).toBeVisible();
  expect(await page.evaluate(() => navigator.clipboard.readText())).toBe("https://example.org/pfad?id=1");
  await expectAccessible(page);
  await dialog.getByLabel("Freigabe für (Tage)").fill("3");
  await dialog.getByRole("button", { name: "Freigeben" }).click();
  await expect(page.getByText("example.org wurde freigegeben")).toBeVisible();
  expect(sent).toEqual({ decision: "approve", days: 3, note: "" });
});

test("HTTP-Links sind nicht freigabefähig, aber sperrbar", async ({ page }) => {
  await mockApi(page, reviewer);
  await page.goto("/app/links");
  await page.getByRole("button", { name: "Prüfen example.org" }).nth(1).click();
  await expect(page.getByRole("button", { name: "Freigeben" })).toBeDisabled();
  await expect(page.getByRole("button", { name: "Sperren" })).toBeEnabled();
  await page.keyboard.press("Escape");
  await expect(page.getByRole("dialog")).toHaveCount(0);
});

test("Sperrliste importieren und Regel anlegen", async ({ page }) => {
  const sent: unknown[] = [];
  const record = (json: unknown) => (route: Route) => {
    sent.push(route.request().postDataJSON());
    return route.fulfill({ json });
  };
  await mockApi(page, reviewer, {
    "POST /api/work/rules/import": record({ added: 2, existing: 0, invalid: 0 }),
    "PUT /api/work/rules": record({ domain: "good.example" }),
  });
  await page.goto("/app/regeln");
  await page.getByRole("button", { name: "Sperrliste importieren" }).click();
  await page.getByLabel("Domains, eine je Zeile").fill("# Liste\nbad.example\n0.0.0.0 worse.example\n");
  await expect(page.getByText("2 Domains erkannt")).toBeVisible();
  await page.getByRole("button", { name: "Domains sperren" }).click();
  await expect(page.getByText("2 neu gesperrt")).toBeVisible();
  await page.getByRole("button", { name: "Schließen" }).click();
  await page.getByRole("button", { name: "Regel anlegen" }).click();
  await page.getByLabel("Domain", { exact: true }).fill("good.example");
  await page.getByLabel("Wirkung").last().selectOption("allow");
  await expectAccessible(page);
  await page.getByRole("button", { name: "Speichern" }).click();
  await expect(page.getByText("Regel für good.example gespeichert.")).toBeVisible();
  expect(sent).toEqual([
    { hosts: ["bad.example", "worse.example"], note: "" },
    { host: "good.example", action: "allow", note: "", days: null },
  ]);
});

test("Diagrammwerte sind per Tastatur und als Tabelle erreichbar", async ({ page }) => {
  await mockApi(page, reviewer);
  await page.goto("/app/statistik");
  const chart = page.getByRole("img", { name: /^Geschützte Links, je Tag/ });
  await chart.focus();
  await expect(page.locator(".chart").first()).toContainText("28.12.2026");
  await page.keyboard.press("ArrowLeft");
  await expect(page.locator(".chart").first()).toContainText("27.12.2026");
  await page.getByText("Werte als Tabelle").click();
  await expect(page.getByRole("rowheader", { name: "29.11.2026" })).toBeVisible();
});

test("Lange Sperrliste: Einfügen und Datei bleiben flüssig", async ({ page }) => {
  await mockApi(page, reviewer);
  await page.goto("/app/regeln");
  await page.getByRole("button", { name: "Sperrliste importieren" }).click();
  const list = Array.from({ length: 5000 }, (_, i) => `gesperrt-${i}.lange-beispiel-domain.example`).join(
    "\n",
  );
  const box = page.getByLabel("Domains, eine je Zeile");
  await box.evaluate((element, text) => {
    const clipboardData = new DataTransfer();
    clipboardData.setData("text/plain", text);
    element.dispatchEvent(new ClipboardEvent("paste", { clipboardData, bubbles: true, cancelable: true }));
  }, list);
  await expect(page.getByText("5000 Domains erkannt")).toBeVisible();
  await expect(page.getByRole("button", { name: "Domains sperren" })).toBeEnabled();
  await page.getByLabel(/Datei auswählen/).setInputFiles({
    name: "liste.txt",
    mimeType: "text/plain",
    buffer: Buffer.from(list + "\nnoch.example"),
  });
  await expect(page.getByText("5001 Domains erkannt")).toBeVisible();
  await expect(page.getByRole("button", { name: "Domains sperren" })).toBeDisabled();
});
