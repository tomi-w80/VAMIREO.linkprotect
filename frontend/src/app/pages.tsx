import { lazy, type ComponentType, type LazyExoticComponent } from "react";

export interface PageDef {
  path: string;
  /** Recht, das auch der Server für diese Seite verlangt; ohne Angabe genügt die Anmeldung. */
  perm?: string;
  page: LazyExoticComponent<ComponentType>;
}

export const PAGES: PageDef[] = [
  { path: "/uebersicht", perm: "link.read", page: lazy(() => import("./pages/work/OverviewPage")) },
  { path: "/links", perm: "link.read", page: lazy(() => import("./pages/work/LinksPage")) },
  { path: "/freigaben", perm: "link.read", page: lazy(() => import("./pages/work/DecisionsPage")) },
  { path: "/regeln", perm: "rule.read", page: lazy(() => import("./pages/work/RulesPage")) },
  { path: "/statistik", perm: "stats.read", page: lazy(() => import("./pages/work/StatsPage")) },
  { path: "/protokoll", perm: "link.audit", page: lazy(() => import("./pages/work/WorkAuditPage")) },
  { path: "/anfragen", page: lazy(() => import("./pages/work/RequestsPage")) },
  { path: "/einstellungen", page: lazy(() => import("./pages/AccountPage")) },
  { path: "/sys/benutzer", perm: "sys.users.read", page: lazy(() => import("./pages/sys/UsersPage")) },
  { path: "/sys/rollen", perm: "sys.roles.read", page: lazy(() => import("./pages/sys/RolesPage")) },
  {
    path: "/sys/organisation",
    perm: "sys.organization.read",
    page: lazy(() => import("./pages/sys/OrganizationPage")),
  },
  { path: "/sys/ldap", perm: "sys.ldap.read", page: lazy(() => import("./pages/sys/LdapPage")) },
  { path: "/sys/windows", perm: "sys.kerberos.read", page: lazy(() => import("./pages/sys/KerberosPage")) },
  { path: "/sys/mail", perm: "sys.mail.read", page: lazy(() => import("./pages/sys/MailPage")) },
  {
    path: "/sys/einstellungen",
    perm: "sys.settings.read",
    page: lazy(() => import("./pages/sys/SettingsPage")),
  },
  { path: "/sys/audit", perm: "sys.audit.read", page: lazy(() => import("./pages/sys/SysAuditPage")) },
  { path: "/sys/software-info", page: lazy(() => import("./pages/info/SoftwareInfoPage")) },
  { path: "/sys/changelog", page: lazy(() => import("./pages/info/ChangelogPage")) },
  { path: "/sys/handbuch", page: lazy(() => import("./pages/info/HandbookPage")) },
  { path: "/sys/handbuch/:book", page: lazy(() => import("./pages/info/HandbookPage")) },
];
