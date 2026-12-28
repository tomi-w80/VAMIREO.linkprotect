import { expect, test } from "@playwright/test";
import { admin, expectAccessible, mockApi, reviewer } from "./mock";

test("Sys-Konto sieht nur Sys, in der vorgegebenen Reihenfolge", async ({ page }) => {
  await mockApi(page, admin);
  await page.goto("/app/");
  await expect(page).toHaveURL(/\/app\/sys\/benutzer$/);
  const nav = page.getByRole("navigation", { name: "Hauptnavigation" });
  await expect(nav.getByRole("button")).toHaveText([
    "Benutzer und Rechte",
    "Organisation",
    "Anbindungen",
    "System",
    "Info",
  ]);
  await expect(nav.getByRole("link", { name: "linkprotect" })).toHaveCount(0);
  await expect(nav.getByRole("link", { name: "Benutzer", exact: true })).toHaveAttribute(
    "aria-current",
    "page",
  );
  await page.goto("/app/links");
  await expect(page.getByRole("heading", { name: "Kein Zugriff" })).toBeVisible();
});

test("Gruppen und Einklappen merkt sich der Browser", async ({ page }) => {
  await mockApi(page, reviewer);
  await page.goto("/app/");
  await expect(page.getByRole("heading", { level: 1, name: "Übersicht" })).toBeVisible();
  await page.getByRole("button", { name: "Info", exact: true }).click();
  await expect(page.getByRole("link", { name: "Changelog", exact: true })).toBeVisible();
  await page.reload();
  await expect(page.getByRole("link", { name: "Changelog", exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Navigation einklappen" }).click();
  await page.reload();
  await expect(page.getByRole("button", { name: "Navigation ausklappen" })).toBeVisible();
  await expectAccessible(page);
  await page.getByRole("button", { name: "Auswertung" }).click();
  await expect(page.getByRole("link", { name: "Statistik" })).toBeVisible();
});

test("Schublade auf dem Smartphone, per Tastatur schließbar", async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 740 });
  await page.emulateMedia({ colorScheme: "dark" });
  await mockApi(page, reviewer);
  await page.goto("/app/");
  const nav = page.getByRole("navigation", { name: "Hauptnavigation" });
  await expect(nav).toBeHidden();
  await page.getByRole("button", { name: "Navigation öffnen" }).click();
  await expect(nav).toBeVisible();
  await expect(nav.getByRole("link", { name: "sys", exact: true })).toHaveCount(0);
  await expectAccessible(page);
  await page.keyboard.press("Escape");
  await expect(nav).toBeHidden();
  await page.getByRole("button", { name: "Navigation öffnen" }).click();
  await nav.getByRole("link", { name: "Regeln" }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Regeln" })).toBeVisible();
  await expect(nav).toBeHidden();
});

test("Glocke, Profilmenü und Verweise auf andere Anwendungen", async ({ page }) => {
  let read = 0;
  await mockApi(page, reviewer, {
    "POST /api/me/notifications/1/read": (route: import("@playwright/test").Route) => {
      read++;
      return route.fulfill({ json: { ok: true } });
    },
  });
  await page.goto("/app/");
  await page.getByRole("button", { name: "Benachrichtigungen, 1 ungelesen" }).click();
  await expectAccessible(page);
  await page.getByRole("button", { name: /Freigabe angefragt/ }).click();
  await expect(page).toHaveURL(/\/app\/links\?status=requested$/);
  expect(read).toBe(1);
  const other = page.getByRole("link", { name: /VAMIREO\.doku/ });
  await expect(other).toHaveAttribute("target", "_blank");
  await expect(other).toHaveAttribute("rel", /noopener/);
  await page.getByRole("button", { name: "Profilmenü" }).click();
  await expect(page.getByText("Lokales Konto · Linkprüfung")).toBeVisible();
  await page.getByRole("link", { name: "Info und Handbuch" }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Software-Info" })).toBeVisible();
});

test("Gewähltes Farbschema gilt schon vor dem ersten Zeichnen", async ({ page }) => {
  await mockApi(page, reviewer);
  await page.goto("/app/einstellungen");
  await page.getByLabel("Farbschema").selectOption("dark");
  // Programm blockieren: nur theme-init.js darf jetzt noch wirken.
  await page.route("**/src/app/main.tsx", (r) => r.abort());
  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
});

test("Hinweis bei abweichender Serverversion", async ({ page }) => {
  await mockApi(page, reviewer, { "/api/info": { version: "0.0.0" } });
  await page.goto("/app/");
  await expect(page.getByText("Version 0.0.0 ist verfügbar.")).toBeVisible();
});

test("Handbuchsuche springt zum Abschnitt; Administrationshandbuch nur mit Sys-Rechten", async ({ page }) => {
  await mockApi(page, reviewer);
  await page.goto("/app/sys/handbuch/administration");
  await expect(page.getByRole("heading", { level: 1, name: "Benutzerhandbuch" })).toBeVisible();
  await expect(page.getByRole("navigation", { name: "Handbücher" })).toHaveCount(0);
  await page.getByLabel("Im Handbuch suchen").fill("freigabe");
  await expect(page.locator(".search-hits mark").first()).toBeVisible();
  await page.locator(".search-hits a").first().click();
  await expect(page.locator(".markdown :focus")).toBeVisible();
});
