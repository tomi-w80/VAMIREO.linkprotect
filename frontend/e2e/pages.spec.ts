import { expect, test } from "@playwright/test";
import { admin, expectAccessible, mockApi, reviewer } from "./mock";

/** Jede Seite: lädt ohne Fehler, ist barrierearm in Hell und Dunkel und passt auf 360 px Breite. */
const PAGES: [typeof admin, string, string][] = [
  [reviewer, "/uebersicht", "Übersicht"],
  [reviewer, "/links", "Links"],
  [reviewer, "/freigaben", "Freigaben"],
  [reviewer, "/regeln", "Regeln"],
  [reviewer, "/statistik", "Statistik"],
  [reviewer, "/protokoll", "Protokoll"],
  [reviewer, "/anfragen", "Meine Anfragen"],
  [reviewer, "/einstellungen", "Benutzereinstellungen"],
  [reviewer, "/sys/software-info", "Software-Info"],
  [reviewer, "/sys/changelog", "Changelog"],
  [reviewer, "/sys/handbuch", "Benutzerhandbuch"],
  [admin, "/sys/handbuch/administration", "Administrationshandbuch"],
  [admin, "/sys/benutzer", "Benutzer"],
  [admin, "/sys/rollen", "Rollen und Rechte"],
  [admin, "/sys/organisation", "Organisation"],
  [admin, "/sys/ldap", "Verzeichnisdienst (LDAP)"],
  [admin, "/sys/windows", "Windows-Anmeldung"],
  [admin, "/sys/mail", "E-Mail-Versand"],
  [admin, "/sys/mail?bereich=vorlagen", "E-Mail-Versand"],
  [admin, "/sys/mail?bereich=protokoll", "E-Mail-Versand"],
  [admin, "/sys/einstellungen", "Einstellungen"],
  [admin, "/sys/audit", "Audit-Protokoll"],
];

for (const [user, path, title] of PAGES)
  test(`Seite ${path}`, async ({ page }) => {
    const problems: string[] = [];
    page.on("pageerror", (e) => problems.push(e.message));
    page.on("response", (r) => r.status() >= 400 && problems.push(`${r.status()} ${r.url()}`));
    await mockApi(page, user);
    await page.goto("/app" + path);
    await expect(page.getByRole("heading", { level: 1, name: title, exact: true })).toBeVisible();
    await page.waitForLoadState("networkidle");
    for (const colorScheme of ["light", "dark"] as const) {
      await page.emulateMedia({ colorScheme });
      await expect(page.locator("html")).toHaveAttribute("data-theme", colorScheme);
      await expectAccessible(page);
    }
    await page.setViewportSize({ width: 360, height: 740 });
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(360);
    await expectAccessible(page);
    // Breitere Schrift bzw. größerer Zeichenabstand (WCAG 1.4.12) darf nichts abschneiden.
    await page.addStyleTag({
      content: "* { letter-spacing: 0.12em !important; word-spacing: 0.16em !important }",
    });
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(360);
    expect(problems).toEqual([]);
  });

test("Bedienelemente sind auf dem Smartphone mindestens 44 px hoch", async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 740 });
  await mockApi(page, reviewer);
  await page.goto("/app/links");
  await expect(page.getByRole("button", { name: "Prüfen example[.]org" }).first()).toBeVisible();
  const small = await page.evaluate(() =>
    [
      ...document.querySelectorAll<HTMLElement>(
        "button, select, a.button, a.icon-btn, input:not([type=checkbox])",
      ),
    ]
      .filter((e) => e.offsetParent && e.getBoundingClientRect().height < 44)
      .map((e) => e.outerHTML),
  );
  expect(small).toEqual([]);
});
