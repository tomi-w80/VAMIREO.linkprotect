# Testreport 0.1.0 – 28.12.2026

**Entwicklungsstand – keine Produktionsabnahme.**

| Test | Ergebnis | Umgebung / Einschränkung |
|---|---|---|
| Backend: pytest, festgelegte direkte Python-Versionen | 20 bestanden | API-/Persistenztests mit SQLite in Python 3.12; PostgreSQL noch offen |
| Alembic Upgrade / Downgrade / Upgrade | bestanden | SQLite-Testdatenbank |
| Frontend: TypeScript + Vite | Build erfolgreich | Node 24 lokal; CI nutzt Node 22 |
| Frontend: Vitest | 2 bestanden | lokale Unit-Tests |
| Playwright: Warnseite, Antrag, Abbruch, Dark Mode, 360px, Bestätigung | 2 bestanden | Chromium 143 aus npm-Browserpaket (normaler Browserdownload lokal nicht erreichbar), **simulierte API-Antworten** |
| axe automatische Checks | keine Verstöße in geprüften Zuständen | Bestandteil der beiden Playwright-Tests, keine vollständige WCAG-Abnahme |
| Perl-Syntax | bestanden | `perl -c pmg/register-test.pl` |
| Compose-YAML | lesbar | keine Docker-Engine verfügbar; Docker-Compose-Lauf, Image-Scan und PostgreSQL-Abnahme ausstehend |
| PMG 9.1 mit echter MIME-Nachricht | nicht durchgeführt | vorhandene Defang-Funktion nicht verändert |
| Sys, LDAP, 2FA, OIDC, Kerberos, SMTP, PWA, Backup, ZAP | nicht durchgeführt | Umsetzung und Abnahme folgen |

Keine realen Mitarbeiter- oder Maildaten verwendet. Bekannte Grenzen siehe Architektur und Anforderungsmatrix. CI ist vorzubereiten und das Ergebnis separat zu prüfen; bis dahin keine Freigabe und kein Versionstag.
