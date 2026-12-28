/** Handbuchabschnitt je Seite, erreichbar über das „?“ neben der Überschrift. Anker prüft help.test.ts. */
const USER = "/sys/handbuch#";
const ADMIN = "/sys/handbuch/administration#";

export const HELP: Record<string, string> = {
  "/uebersicht": USER + "6-1-uebersicht",
  "/links": USER + "6-2-links",
  "/freigaben": USER + "6-3-freigaben",
  "/regeln": USER + "6-4-regeln",
  "/statistik": USER + "6-5-statistik",
  "/protokoll": USER + "6-6-protokoll",
  "/anfragen": USER + "3-meine-anfragen",
  "/einstellungen": USER + "5-benutzereinstellungen",
  "/sys/benutzer": ADMIN + "2-1-benutzer",
  "/sys/rollen": ADMIN + "2-2-rollen-und-rechte",
  "/sys/organisation": ADMIN + "3-organisation",
  "/sys/ldap": ADMIN + "4-1-verzeichnisdienst-ldap",
  "/sys/windows": ADMIN + "4-2-windows-anmeldung-kerberos",
  "/sys/mail": ADMIN + "4-3-e-mail-versand",
  "/sys/einstellungen": ADMIN + "5-1-einstellungen",
  "/sys/audit": ADMIN + "5-2-audit-protokoll",
};
