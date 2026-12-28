const DATE_TIME = new Intl.DateTimeFormat("de-DE", {
  dateStyle: "short",
  timeStyle: "short",
  timeZone: "Europe/Berlin",
});
const NUMBER = new Intl.NumberFormat("de-DE");
export const fmtTime = (iso: string | null | undefined): string =>
  iso ? DATE_TIME.format(new Date(iso)) : "–";
/** Kalendertag ohne Uhrzeit, z. B. „2026-12-28“ → „28.12.2026“. */
export const fmtDay = (day: string): string => day.split("-").reverse().join(".");
export const fmtNumber = (n: number): string => NUMBER.format(n);

export const STATUS_NAMES: Record<string, string> = {
  review: "Nicht freigegeben",
  requested: "Angefragt",
  approved: "Freigegeben",
  blocked: "Gesperrt",
};
export const ACTION_NAMES: Record<string, string> = { allow: "Freigegeben", deny: "Gesperrt" };

export const EVENT_NAMES: Record<string, string> = {
  ad_session_revoked: "AD-Sitzung widerrufen",
  ad_session_unverified: "AD-Sitzung nicht prüfbar",
  ad_user_converted: "Konto auf AD umgestellt",
  ad_user_created: "AD-Konto angelegt",
  ad_user_imported: "AD-Konto übernommen",
  bootstrap_admin: "Erstes Administratorkonto angelegt",
  decision_revoked: "Entscheidung widerrufen",
  ldap_config_updated: "Verzeichnisdienst geändert",
  ldap_login_failed: "AD-Anmeldung fehlgeschlagen",
  ldap_login_success: "AD-Anmeldung erfolgreich",
  ldap_test_failed: "Verzeichnisdienst-Test fehlgeschlagen",
  ldap_test_success: "Verzeichnisdienst-Test erfolgreich",
  ldap_unavailable: "Verzeichnisdienst nicht erreichbar",
  link_approve: "Link freigegeben",
  link_deny: "Link gesperrt",
  link_inspected: "Zieladresse angesehen",
  local_login_failed: "Lokale Anmeldung fehlgeschlagen",
  local_login_success: "Lokale Anmeldung erfolgreich",
  logo_changed: "Logo geändert",
  logo_reset: "Logo zurückgesetzt",
  logout: "Abmeldung",
  mail_config_updated: "E-Mail-Versand geändert",
  mail_content_viewed: "E-Mail-Inhalt angesehen",
  mail_resent: "E-Mail erneut gesendet",
  mail_template_reset: "E-Mail-Vorlage zurückgesetzt",
  mail_template_updated: "E-Mail-Vorlage geändert",
  mail_test_failed: "Testnachricht fehlgeschlagen",
  mail_test_success: "Testnachricht gesendet",
  mfa_enrolled: "Zwei-Faktor eingerichtet",
  mfa_failed: "Zwei-Faktor-Code falsch",
  mfa_reset: "Zwei-Faktor zurückgesetzt",
  organization_updated: "Organisation geändert",
  password_changed: "Passwort geändert",
  password_reset: "Passwort zurückgesetzt",
  password_verified: "Passwort geprüft",
  recovery_codes_renewed: "Wiederherstellungscodes erneuert",
  release_notified: "Update-Mitteilung versendet",
  released: "Freigegebener Link geöffnet",
  review_requested: "Prüfung angefragt",
  role_changed: "Rolle geändert",
  role_created: "Rolle angelegt",
  role_deleted: "Rolle gelöscht",
  rule_allow: "Regel „freigeben“ gespeichert",
  rule_deny: "Regel „sperren“ gespeichert",
  rule_remove: "Regel gelöscht",
  rules_imported: "Sperrliste importiert",
  settings_updated: "Einstellungen geändert",
  user_access_changed: "Konto geändert",
  user_created: "Konto angelegt",
  windows_config_updated: "Windows-Anmeldung geändert",
  windows_login_failed: "Windows-Anmeldung fehlgeschlagen",
  windows_login_success: "Windows-Anmeldung erfolgreich",
  windows_session_revoked: "Windows-Sitzung widerrufen",
};
export const eventName = (event: string): string => EVENT_NAMES[event] ?? event;

function plain(value: unknown): string {
  if (value === null || value === undefined || value === "") return "leer";
  if (value === true) return "ja";
  if (value === false) return "nein";
  if (Array.isArray(value)) return value.length ? value.map(plain).join(", ") : "leer";
  if (typeof value === "object")
    return Object.entries(value)
      .map(([k, v]) => `${k}: ${plain(v)}`)
      .join(", ");
  return String(value);
}

/** Protokolldetails als lesbare Zeilen, Änderungen als „Feld: vorher → nachher“. */
const DETAIL_NAMES: Record<string, string> = {
  aktion: "Aktion",
  aenderungen: "Änderungen",
  approval_default_days: "Vorgabe für Freigaben (Tage)",
  approval_max_days: "Höchstdauer für Freigaben (Tage)",
  audit_retention_months: "Protokoll (Monate)",
  benutzername: "Benutzername",
  bereich: "Bereich",
  empfaenger: "Empfänger",
  entscheidung: "Entscheidung",
  enabled: "Aktiviert",
  helpdesk: "Hilfe und Kontakt",
  link_ttl_days: "Links verfügbar für (Tage)",
  mail_log_retention_days: "Versandprotokoll (Tage)",
  name: "Name",
  neu: "Neu",
  notification_retention_days: "Benachrichtigungen (Tage)",
  rechte: "Rechte",
  release_mail_enabled: "Update-Mitteilungen",
  rolle: "Rolle",
  session_absolute_hours: "Abmelden spätestens (Stunden)",
  session_idle_minutes: "Abmelden ohne Aktivität (Minuten)",
  tage: "Tage",
  ungueltig: "Ungültig",
  vamireo_apps: "Weitere Anwendungen",
  vorhanden: "Bereits vorhanden",
  weg: "Weg",
};
const SUBJECT_NAMES: Record<string, string> = {
  kerberos: "Windows-Anmeldung",
  ldap: "Verzeichnisdienst",
  mail: "E-Mail-Versand",
  organization: "Organisation",
  rules: "Domain-Regeln",
  settings: "Einstellungen",
};
export const subjectName = (subject: string) => SUBJECT_NAMES[subject] ?? subject;

export function detailLines(details: Record<string, unknown> | null): string[] {
  return Object.entries(details ?? {}).map(([name, value]) => {
    const key = DETAIL_NAMES[name] ?? name;
    if (value && typeof value === "object" && "nachher" in value) {
      const change = value as { vorher?: unknown; nachher: unknown };
      return `${key}: ${plain(change.vorher)} → ${plain(change.nachher)}`;
    }
    return `${key}: ${plain(value)}`;
  });
}
