import { expect, test, type Route } from "@playwright/test";
import { admin, API, expectAccessible, mockApi, reviewer, session } from "./mock";

test("Erstanmeldung: Passwort, Zwei-Faktor und Wiederherstellungscodes vor der Anwendung", async ({
  page,
}) => {
  await mockApi(page, null, {
    "POST /api/auth/login": session(admin, "password_change"),
    "POST /api/auth/password": session(admin, "mfa_setup"),
    "POST /api/auth/mfa/setup": { manual_key: "TESTSECRET" },
    "GET /api/auth/mfa/qr": (r: Route) => r.fulfill({ status: 404 }),
    "POST /api/auth/mfa/confirm": { ...session(admin), recovery_codes: ["fake-test-code"] },
  });
  await page.goto("/app/");
  await expect(page.getByRole("heading", { name: "Anmelden" })).toBeVisible();
  await expectAccessible(page);
  await page.getByLabel("Benutzername").fill("admin.test");
  await page.getByLabel("Passwort", { exact: true }).fill("example-test-pass");
  await page.getByRole("button", { name: "Anmelden", exact: true }).click();
  await expect(page.getByRole("heading", { name: "Passwort ändern" })).toBeVisible();
  await expect(page.getByLabel("Aktuelles Passwort")).toHaveValue("");
  await page.getByLabel("Aktuelles Passwort").fill("example-test-pass");
  await page.getByLabel("Neues Passwort", { exact: true }).fill("changed-test-pass");
  await page.getByLabel("Neues Passwort wiederholen").fill("changed-test-pass");
  await page.getByRole("button", { name: "Bestätigen" }).click();
  await page.getByRole("button", { name: "Einrichtung starten" }).click();
  await page.getByLabel("Einmalcode").fill("123456");
  await page.getByRole("button", { name: "Bestätigen" }).click();
  await expect(page.getByRole("heading", { name: "Wiederherstellungscodes" })).toBeVisible();
  await expect(page.getByRole("banner").getByRole("button")).toHaveCount(0);
  await page.getByRole("checkbox").check();
  await page.getByRole("button", { name: "Weiter zur Anwendung" }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Benutzer" })).toBeVisible();
});

test("Windows-Anmeldung: automatischer Versuch fällt zurück, Abmelden verhindert den nächsten", async ({
  page,
}) => {
  let attempts = 0;
  await mockApi(page, null, {
    "/api/auth/windows/status": { enabled: true, auto_login: true },
    "POST /api/auth/windows": (r: Route) => {
      expect(r.request().headers()["x-vamireo-login"]).toBe("1");
      attempts++;
      return attempts === 1
        ? r.fulfill({ status: 401, json: { detail: "Fehlgeschlagen." } })
        : r.fulfill({ json: { ...session({ ...reviewer, source: "ad" }), auth_method: "kerberos" } });
    },
    "POST /api/auth/logout": { ok: true },
  });
  await page.goto("/app/");
  await expect(page.getByRole("alert")).toContainText("Windows-Anmeldung fehlgeschlagen");
  await page.getByRole("button", { name: "Mit Windows-Anmeldung anmelden" }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Übersicht" })).toBeVisible();
  await page.getByRole("button", { name: "Profilmenü" }).click();
  await expect(page.getByText("AD-Konto (Windows-Anmeldung)")).toBeVisible();
  await page.getByRole("button", { name: "Abmelden" }).click();
  await expect(page.getByRole("button", { name: "Mit Windows-Anmeldung anmelden" })).toBeEnabled();
  // React führt Effekte in der Entwicklungsumgebung doppelt aus; gezählt wird trotzdem nur ein Versuch.
  expect(attempts).toBe(2);
});

test("AD-Konto: kein lokales Passwort und kein lokaler zweiter Faktor", async ({ page }) => {
  await mockApi(page, { ...reviewer, source: "ad", mfa: false });
  await page.goto("/app/einstellungen");
  await expect(page.getByRole("heading", { name: "AD-Konto", exact: true })).toBeVisible();
  await expect(page.getByRole("button", { name: "Passwort ändern" })).toHaveCount(0);
  await expect(page.getByRole("heading", { name: "Zwei-Faktor-Anmeldung" })).toHaveCount(0);
});

test("Verzeichnisdienst testen und speichern, ohne das gespeicherte Passwort zu zeigen", async ({ page }) => {
  await mockApi(page, admin, {
    "POST /api/sys/ldap/test": (r: Route) => {
      expect(r.request().postDataJSON().bind_password).toBeNull();
      return r.fulfill({ json: { server: "dc.example.test", tls_version: "TLSv1.3" } });
    },
    "PUT /api/sys/ldap": (r: Route) =>
      r.fulfill({
        json: { ...(API["/api/sys/ldap"] as object), ...r.request().postDataJSON(), revision: 2 },
      }),
  });
  await page.goto("/app/sys/ldap");
  await expect(page.getByLabel("Bind-Passwort", { exact: true })).toHaveValue("");
  await page.getByLabel("Domänencontroller (DNS-Name)").fill("dc.example.test");
  await page.getByRole("button", { name: "Verbindung testen" }).click();
  await expect(page.getByRole("status").filter({ hasText: "Verbindung erfolgreich" })).toBeVisible();
  await page.getByRole("button", { name: "Speichern" }).click();
  await expect(page.getByText("Konfiguration gespeichert.")).toBeVisible();
});

test("Internes Relay über Port 25: nur mit Bestätigung und ohne Anmeldung", async ({ page }) => {
  let sent: Record<string, unknown> | undefined;
  await mockApi(page, admin, {
    "PUT /api/sys/mail": (r: Route) => {
      sent = r.request().postDataJSON();
      return r.fulfill({ json: { ...(API["/api/sys/mail"] as object), ...sent, revision: 2 } });
    },
  });
  await page.goto("/app/sys/mail");
  await page.getByLabel("Server (DNS-Name)").fill("mail.example.test");
  await page.getByLabel("Absenderadresse").fill("linkprotect@example.test");
  await page.getByLabel("Verschlüsselung").selectOption("none");
  await expect(page.getByLabel("Port", { exact: true })).toHaveValue("25");
  await expect(page.getByLabel("Benutzername (optional)")).toHaveCount(0);
  await expectAccessible(page);
  await page.getByRole("button", { name: "Speichern" }).click();
  expect(sent).toBeUndefined();
  await page.getByLabel(/nur im internen Netz erreichbar/).check();
  await page.getByRole("button", { name: "Speichern" }).click();
  await expect(page.getByText("E-Mail-Versand gespeichert.")).toBeVisible();
  expect(sent).toMatchObject({
    security: "none",
    port: 25,
    username: "",
    password: "",
    confirm_unencrypted: true,
  });
});

test("Benutzer bearbeiten: eigenes Konto geschützt, Startpasswort einmalig sichtbar", async ({ page }) => {
  let sent: unknown;
  const path = "/api/sys/users/" + reviewer.id;
  await mockApi(page, admin, {
    [`POST ${path}/reset-password`]: { password: "einmal-angezeigt" },
    [`PUT ${path}`]: (r: Route) => {
      sent = r.request().postDataJSON();
      return r.fulfill({ json: reviewer });
    },
  });
  await page.goto("/app/sys/benutzer");
  await expect(page.getByText("Eigenes Konto")).toBeVisible();
  await expect(page.getByRole("button", { name: "Bearbeiten admin.test" })).toHaveCount(0);
  await page.getByRole("button", { name: "Bearbeiten reviewer.test" }).click();
  await expectAccessible(page);
  await page.getByRole("button", { name: "Passwort zurücksetzen" }).click();
  await expect(page.getByText("einmal-angezeigt")).toBeVisible();
  await page.getByLabel("Rolle", { exact: true }).selectOption("none");
  await page.getByRole("button", { name: "Speichern" }).click();
  await expect(page.getByText("Konto reviewer.test gespeichert.")).toBeVisible();
  expect(sent).toMatchObject({ role: "none", active: true });
});

test("Rolle anlegen: Rechte nur aus dem gewählten Bereich", async ({ page }) => {
  let sent: unknown;
  await mockApi(page, admin, {
    "POST /api/sys/roles": (r: Route) => {
      sent = r.request().postDataJSON();
      return r.fulfill({ json: {} });
    },
  });
  await page.goto("/app/sys/rollen");
  await page.getByRole("button", { name: "Rolle anlegen" }).click();
  await page.getByLabel("Name", { exact: true }).fill("Revision");
  await page.getByLabel("Übersicht und Links sehen").check();
  await page.getByLabel("Bereich").selectOption("sys");
  await expect(page.getByLabel("Übersicht und Links sehen")).toHaveCount(0);
  await page.getByLabel("Audit-Protokoll sehen").check();
  await expectAccessible(page);
  await page.getByRole("button", { name: "Speichern" }).click();
  await expect(page.getByText("Rolle „Revision“ gespeichert.")).toBeVisible();
  expect(sent).toEqual({ name: "Revision", description: "", area: "sys", permissions: ["sys.audit.read"] });
});

test("Abgelaufene Sitzung führt zur Anmeldung", async ({ page }) => {
  await mockApi(page, admin, {
    "/api/sys/audit": (r: Route) => r.fulfill({ status: 401, json: { detail: "Bitte anmelden." } }),
  });
  await page.goto("/app/sys/audit");
  await expect(page.getByRole("heading", { name: "Anmelden" })).toBeVisible();
});

test("Freigabeanfragen an eine gemeinsame Adresse melden", async ({ page }) => {
  let sent: Record<string, unknown> = {};
  await mockApi(page, admin, {
    "PUT /api/sys/settings": (route: Route) => {
      sent = route.request().postDataJSON();
      return route.fulfill({ json: { ...(API["/api/sys/settings"] as object), ...sent, revision: 2 } });
    },
  });
  await page.goto("/app/sys/einstellungen");
  await expect(page.getByLabel("Gemeinsame E-Mail-Adresse")).toHaveCount(0);
  await page.getByLabel("Neue Anfragen melden an").selectOption("Nur eine gemeinsame Adresse");
  await page.getByLabel("Gemeinsame E-Mail-Adresse").fill("ticket@example.org");
  await expectAccessible(page);
  await page.getByRole("button", { name: "Einstellungen speichern" }).click();
  await expect(page.getByText("Einstellungen gespeichert.")).toBeVisible();
  expect(sent).toMatchObject({ review_mail_to: "shared", review_mail_address: "ticket@example.org" });
});
