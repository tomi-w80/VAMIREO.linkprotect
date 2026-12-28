import type { IconName } from "./Icon";

/**
 * Einzige Beschreibung der Navigation (TA-N06). Die Rechte blenden nur aus; geprüft wird immer auf dem Server.
 * Der Test nav.test.ts stellt sicher, dass jeder Punkt eine Seite mit demselben Recht hat.
 */
export interface NavItem {
  to: string;
  label: string;
  perm?: string;
}
export interface NavGroup {
  id: string;
  label: string;
  icon: IconName;
  items: NavItem[];
}

export const WORK_NAV: NavGroup[] = [
  {
    id: "links",
    label: "Linkschutz",
    icon: "link",
    items: [
      { to: "/uebersicht", label: "Übersicht", perm: "link.read" },
      { to: "/links", label: "Links", perm: "link.read" },
      { to: "/freigaben", label: "Freigaben", perm: "link.read" },
      { to: "/regeln", label: "Regeln", perm: "rule.read" },
    ],
  },
  {
    id: "auswertung",
    label: "Auswertung",
    icon: "stats",
    items: [
      { to: "/statistik", label: "Statistik", perm: "stats.read" },
      { to: "/protokoll", label: "Protokoll", perm: "link.audit" },
    ],
  },
  { id: "eigene", label: "Meine Links", icon: "list", items: [{ to: "/anfragen", label: "Meine Anfragen" }] },
];

export const SYS_NAV: NavGroup[] = [
  {
    id: "benutzer",
    label: "Benutzer und Rechte",
    icon: "users",
    items: [
      { to: "/sys/benutzer", label: "Benutzer", perm: "sys.users.read" },
      { to: "/sys/rollen", label: "Rollen und Rechte", perm: "sys.roles.read" },
    ],
  },
  {
    id: "organisation",
    label: "Organisation",
    icon: "home",
    items: [{ to: "/sys/organisation", label: "Organisation", perm: "sys.organization.read" }],
  },
  {
    id: "anbindungen",
    label: "Anbindungen",
    icon: "mail",
    items: [
      { to: "/sys/ldap", label: "Verzeichnisdienst (LDAP)", perm: "sys.ldap.read" },
      { to: "/sys/windows", label: "Windows-Anmeldung", perm: "sys.kerberos.read" },
      { to: "/sys/mail", label: "E-Mail-Versand", perm: "sys.mail.read" },
    ],
  },
  {
    id: "system",
    label: "System",
    icon: "system",
    items: [
      { to: "/sys/einstellungen", label: "Einstellungen", perm: "sys.settings.read" },
      { to: "/sys/audit", label: "Audit-Protokoll", perm: "sys.audit.read" },
    ],
  },
];

/** Für alle angemeldeten Personen (TA-S01), deshalb in beiden Bereichen. */
export const INFO_NAV: NavGroup = {
  id: "info",
  label: "Info",
  icon: "info",
  items: [
    { to: "/sys/software-info", label: "Software-Info" },
    { to: "/sys/changelog", label: "Changelog" },
    { to: "/sys/handbuch", label: "Handbuch" },
  ],
};

export type Can = (permission?: string) => boolean;

function visible(groups: NavGroup[], can: Can): NavGroup[] {
  return groups
    .map((g) => ({ ...g, items: g.items.filter((i) => can(i.perm)) }))
    .filter((g) => g.items.length > 0);
}

/** Sys-Konten haben keine fachlichen Seiten, auch nicht „Meine Anfragen“. */
export function areas(can: Can, permissions: string[]): { work: NavGroup[]; sys: NavGroup[] } {
  const sys = visible(SYS_NAV, can);
  return { work: permissions.some((p) => p.startsWith("sys.")) ? [] : visible(WORK_NAV, can), sys };
}

export const isActive = (item: NavItem, path: string): boolean =>
  path === item.to || path.startsWith(item.to + "/");

export function startPage(can: Can, permissions: string[]): string {
  const { work, sys } = areas(can, permissions);
  return (work[0] ?? sys[0] ?? INFO_NAV).items[0]!.to;
}
