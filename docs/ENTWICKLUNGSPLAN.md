# Entwicklungsplan

| Phase | Ergebnis | Stand |
|---|---|---|
| 0.1 | Technischer Pilot: lokales Warnportal, sichere Registrierungsreferenz, Freigabeablauf, CLI, Compose und Tests | in main übernommen; Tag/Publikation separat |
| 0.2 | VAMIREO-Shell und Sys nach recruiting: Organisation/Logo, lokale verpflichtende 2FA, Rollen, LDAP/Kerberos, OIDC-Konfiguration | Teilausbau: Shell, lokale 2FA, feste Rollen und Logo; LDAP und Kerberos implementiert (echte AD-/Windows-Abnahme offen), OIDC und volle TA-Abdeckung offen |
| 0.3 | Fachoberfläche (Übersicht, Regeln, Freigaben, Audit, Statistiken), SMTP, Worker, Benachrichtigungen, Ablauf/Löschung, PWA | offen |
| 0.4 | PMG-9.1-MIME-Integration mit sichere(r)m Rollback, Defang-Fallback bei Fehler, Pilot mit fiktiven Mails; Betriebs-/Backupscripts | offen |
| 0.5 | Integrations-/Sicherheits-/Barrierefreiheitstests, Abnahme, Zielumgebung, Dokumentation, Wiederherstellung | offen |
| 1.0 | Produktion | erst nach vollständiger Abnahme und Zustimmung |

Weiterentwicklung ohne Änderungen an produktivem PMG bis zur separaten Freigabe.
