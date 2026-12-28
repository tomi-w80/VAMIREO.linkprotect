import { readFileSync } from "node:fs";
import AxeBuilder from "@axe-core/playwright";
import { expect, type Page, type Route } from "@playwright/test";

export const admin = {
  id: "a".repeat(48),
  username: "admin.test",
  display_name: "Testverwaltung",
  email: "admin@example.org",
  role: "sys_admin",
  source: "local",
  active: true,
  mfa: true,
  password_change_required: false,
  avatar_version: null,
  last_login_at: "2026-12-28T08:00:00+00:00",
};
export const reviewer = {
  ...admin,
  id: "b".repeat(48),
  username: "reviewer.test",
  display_name: "Testprüfung",
  email: "reviewer@example.org",
  role: "reviewer",
};
const SYS = [
  "sys.users.read",
  "sys.users.write",
  "sys.roles.read",
  "sys.roles.write",
  "sys.organization.read",
  "sys.organization.write",
  "sys.ldap.read",
  "sys.ldap.write",
  "sys.kerberos.read",
  "sys.kerberos.write",
  "sys.mail.read",
  "sys.mail.write",
  "sys.mail.log",
  "sys.mail.content",
  "sys.settings.read",
  "sys.settings.write",
  "sys.audit.read",
];
const WORK = [
  "link.read",
  "link.inspect",
  "link.decide",
  "rule.read",
  "rule.write",
  "stats.read",
  "link.audit",
];

export const session = (user = admin, stage = "active") => ({
  stage,
  user,
  csrf: "f".repeat(64),
  auth_method: user.source === "ad" ? "ldap" : "local",
  role_name: { sys_admin: "Systemadministration", reviewer: "Linkprüfung" }[user.role] ?? "Keine Rechte",
  permissions: { sys_admin: SYS, reviewer: WORK }[user.role] ?? [],
});

const page = (items: unknown[], extra = {}) => ({
  total: items.length,
  page: 1,
  page_size: 50,
  items,
  ...extra,
});
const time = "2026-12-28T09:30:00+00:00";
export const link = {
  id: "c".repeat(48),
  domain: "example.org",
  secure: true,
  status: "requested",
  requested_by: ["Testperson"],
  requested_at: time,
  created_at: time,
  expires_at: "2027-01-04T09:30:00+00:00",
};
const series = Array.from({ length: 30 }, (_, i) => ({
  day: new Date(Date.UTC(2026, 10, 29 + i)).toISOString().slice(0, 10),
  registered: (i * 7) % 23,
  requested: i % 4,
  approved: i % 3,
  denied: i % 2,
  released: i % 5,
}));
const audit = page(
  [
    {
      id: 1,
      event: "settings_updated",
      subject: "settings",
      actor: "admin.test",
      details: { link_ttl_days: { vorher: 7, nachher: 14 } },
      created_at: time,
    },
  ],
  { events: ["settings_updated", "logout"] },
);

export const API: Record<string, unknown> = {
  "/api/branding": { name: "Testorganisation", short_name: "Test", has_logo: false },
  "/api/auth/windows/status": { enabled: false, auto_login: false },
  "/api/info": {
    name: "VAMIREO.linkprotect",
    version: readFileSync("../VERSION", "utf-8").trim(),
    released: "2026-12-28",
    status: "Entwicklungsstand – nicht produktionsbereit",
    license: "GPL-3.0-or-later",
    schema: "0005",
    helpdesk: "",
  },
  "/api/me/apps": [{ name: "VAMIREO.doku", url: "https://doku.example.org/" }],
  "/api/me/notifications": {
    unread: 1,
    items: [
      {
        id: 1,
        kind: "review_requested",
        text: "Freigabe angefragt: example.org",
        target: "/app/links?status=requested",
        created_at: time,
        read: false,
      },
    ],
  },
  "/api/me/requests": [{ ...link, portal_url: "http://127.0.0.1:4173/link#token=x" }],
  "/api/sys/users": [
    { ...admin, role_name: "Systemadministration" },
    { ...reviewer, role_name: "Linkprüfung" },
  ],
  "/api/sys/roles/options": [
    { id: "none", name: "Keine Rechte", area: "work", grantable: true },
    { id: "sys_admin", name: "Systemadministration", area: "sys", grantable: true },
    { id: "reviewer", name: "Linkprüfung", area: "work", grantable: true },
  ],
  "/api/sys/roles": {
    roles: [
      {
        id: "reviewer",
        name: "Linkprüfung",
        description: "Prüft Links",
        area: "work",
        builtin: true,
        editable: true,
        permissions: WORK,
        revision: 1,
        users: 1,
      },
    ],
    catalogue: [
      { id: "link.read", area: "work", group: "Links", label: "Übersicht und Links sehen" },
      { id: "sys.audit.read", area: "sys", group: "System", label: "Audit-Protokoll sehen" },
    ],
  },
  "/api/sys/organization": {
    name: "Testorganisation",
    short_name: "Test",
    address: "",
    phone: "",
    email: "",
    website: "",
    has_logo: false,
  },
  "/api/sys/ldap": {
    enabled: false,
    host: "",
    security: "ldaps",
    base_dn: "",
    bind_dn: "",
    access_group_dn: "",
    ca_certificates_pem: "",
    revision: 1,
    has_bind_password: true,
  },
  "/api/sys/kerberos": {
    enabled: false,
    auto_login: false,
    realm: "EXAMPLE.TEST",
    revision: 1,
    active: false,
    service_principal: "HTTP/portal.example.org@EXAMPLE.TEST",
    entries: [
      {
        principal: "HTTP/portal.example.org@EXAMPLE.TEST",
        kvno: 2,
        enctype: 18,
        enctype_name: "AES256-SHA1",
        strong: true,
      },
    ],
    problems: ["Verzeichnisdienst ist nicht eingerichtet."],
  },
  "/api/sys/mail": {
    enabled: false,
    host: "",
    port: 587,
    security: "starttls",
    username: "",
    from_address: "",
    from_name: "",
    reply_to: "",
    ca_certificates_pem: "",
    max_attempts: 6,
    revision: 1,
    has_password: false,
  },
  "/api/sys/mail/templates": [
    {
      key: "review_requested",
      label: "Neue Freigabeanfrage",
      subject: "Neue Freigabeanfrage",
      body: "Hallo {{name}}",
      custom: false,
      placeholders: [{ name: "name", description: "Anzeigename", required: false }],
    },
  ],
  "/api/sys/mail/log": page([
    {
      id: "m1",
      recipient: "reviewer@example.org",
      template: "Neue Freigabeanfrage",
      status: "failed",
      attempts: 6,
      max_attempts: 6,
      last_error: "Mailserver nicht erreichbar.",
      created_at: time,
      sent_at: null,
      next_attempt_at: null,
    },
  ]),
  "/api/sys/settings": {
    session_idle_minutes: 30,
    session_absolute_hours: 10,
    link_ttl_days: 7,
    approval_default_days: 7,
    approval_max_days: 30,
    notification_retention_days: 90,
    mail_log_retention_days: 90,
    audit_retention_months: 24,
    release_mail_enabled: true,
    review_mail_to: "reviewers",
    review_mail_address: "",
    helpdesk: "",
    vamireo_apps: [{ name: "VAMIREO.doku", url: "https://doku.example.org/" }],
    revision: 1,
    public_url: "https://linkprotect.example.org",
  },
  "/api/sys/audit": audit,
  "/api/work/overview": {
    approval_days: { default: 7, max: 30 },
    status: { review: 12, requested: 3, approved: 4, blocked: 1200 },
    expiring_approvals: 1,
    rules: 8,
  },
  "/api/work/links": page([
    link,
    { ...link, id: "d".repeat(48), secure: false, status: "blocked", requested_by: [] },
  ]),
  "/api/work/decisions": page([
    {
      id: "e".repeat(64),
      domain: "example.org",
      action: "allow",
      note: "",
      decided_by: "Testprüfung",
      created_at: time,
      expires_at: time,
    },
  ]),
  "/api/work/rules": page([
    {
      host: "bad.example",
      domain: "bad.example",
      action: "deny",
      note: "Sperrliste",
      created_by: "Testprüfung",
      created_at: time,
      expires_at: null,
    },
  ]),
  "/api/work/stats": {
    totals: { registered: 320, requested: 44, approved: 29, denied: 15, released: 60 },
    series,
    top_domains: [
      { domain: "example.org", count: 40 },
      { domain: "sehr-lange-beispieldomain-fuer-schmale-anzeigen.example", count: 3 },
    ],
  },
  "/api/work/audit": audit,
};

type Handler = unknown | ((route: Route) => Promise<void>);

/** Beantwortet alle API-Aufrufe aus der Tabelle oben. Unbekannte Aufrufe schlagen sichtbar fehl. */
export async function mockApi(
  target: Page,
  user: typeof admin | null,
  overrides: Record<string, Handler> = {},
) {
  await target.route("**/api/**", (route) => {
    const path = new URL(route.request().url()).pathname;
    const method = route.request().method();
    const custom = overrides[`${method} ${path}`] ?? overrides[path];
    if (typeof custom === "function") return (custom as (r: Route) => Promise<void>)(route);
    if (custom !== undefined) return route.fulfill({ json: custom });
    if (path === "/api/auth/session")
      return user
        ? route.fulfill({ json: session(user) })
        : route.fulfill({ status: 401, json: { detail: "Bitte anmelden." } });
    if (path === "/api/me/profile")
      return route.fulfill({
        json: {
          ...user,
          mail_kinds: [
            {
              kind: "review_decided",
              label: "Entscheidungen über eigene Anfragen",
              mail: true,
              shared: false,
            },
          ],
          recovery_codes_left: 8,
        },
      });
    if (method === "GET" && path in API) return route.fulfill({ json: API[path] });
    return route.fulfill({ status: 501, json: { detail: `Nicht simuliert: ${method} ${path}` } });
  });
}

export async function expectAccessible(target: Page) {
  const result = await new AxeBuilder({ page: target })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"])
    .analyze();
  expect(result.violations.map((v) => ({ id: v.id, nodes: v.nodes.map((n) => n.html) }))).toEqual([]);
}
