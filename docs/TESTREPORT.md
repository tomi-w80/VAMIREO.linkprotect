# Testreport 0.1.0 – 28.12.2026

**Entwicklungsstand – keine Produktionsabnahme.**

| Test | Ergebnis | Umgebung / Einschränkung |
|---|---|---|
| Backend: pytest, festgelegte direkte Python-Versionen | 20 bestanden | API-/Persistenztests mit SQLite in Python 3.12; zusätzlich 20 Tests und Migration mit echtem PostgreSQL im ersten GitHub-CI-Lauf bestanden |
| Alembic Upgrade / Downgrade / Upgrade | bestanden | SQLite-Testdatenbank |
| Frontend: TypeScript + Vite | Build erfolgreich | Node 24 lokal; CI nutzt Node 22 |
| Frontend: Vitest | 2 bestanden | lokale Unit-Tests |
| Playwright: Warnseite, Antrag, Abbruch, Dark Mode, 360px, Bestätigung | 2 bestanden | Chromium 143 aus npm-Browserpaket (normaler Browserdownload lokal nicht erreichbar), **simulierte API-Antworten** |
| axe automatische Checks | keine Verstöße in geprüften Zuständen | Bestandteil der beiden Playwright-Tests, keine vollständige WCAG-Abnahme |
| Perl-Syntax | bestanden | `perl -c pmg/register-test.pl` |
| Compose-YAML | lesbar | keine lokale Docker-Engine verfügbar; Compose-Lauf und Image-Scan ausstehend |
| PMG 9.1 mit echter MIME-Nachricht | nicht durchgeführt | vorhandene Defang-Funktion nicht verändert |
| Sys, LDAP, 2FA, OIDC, Kerberos, SMTP, PWA, Backup, ZAP | nicht durchgeführt | Umsetzung und Abnahme folgen |

Keine realen Mitarbeiter- oder Maildaten verwendet. Bekannte Grenzen siehe Architektur und Anforderungsmatrix. Erster CI-Lauf: Backend inkl. PostgreSQL erfolgreich; Frontend-Build/Unit-Tests erfolgreich, Browserinstallation unter ubuntu-latest (26.04) nicht unterstützt; Image-Job konnte Trivy-Tag nicht auflösen. Runner auf 24.04 und Trivy-Tag auf v0.36.0 korrigiert. Vite/Vitest aktualisiert; erneute lokale Build-/Unit-/Browser-Tests bestanden, npm audit 0 bekannte Schwachstellen. Erneute CI und Image-Scan sind erforderlich; bis dahin keine Freigabe und kein Versionstag.
