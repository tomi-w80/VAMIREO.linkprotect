# Testreport 0.3.0

28.12.2026. **Entwicklungsstand, keine Produktionsabnahme.** Alle Daten sind fiktiv.

## Automatische Tests

| Prüfung | Ergebnis | Umgebung |
|---|---|---|
| Backend, pytest | 103 bestanden | Python 3.12, PostgreSQL 16 lokal |
| LDAPS, STARTTLS, Kerberos | 3 bestanden | **Simulation:** Samba-Test-AD im Container |
| Lint, Format, Typen (Backend und Frontend) | ohne Befund | ruff, mypy, ESLint, TypeScript |
| Abgleich Modell und Migration | keine Abweichung | Alembic |
| Migration 0004 → 0005 mit fiktiven Altdaten, zurück und erneut | bestanden | Status, Regeln, Rollen und Protokoll bleiben erhalten; PostgreSQL 16 |
| Vitest | 65 bestanden | einschließlich Kontrast aller Farbpaare und Hilfeverweise |
| Playwright | 48 bestanden | Chromium, **simulierte API-Antworten** |
| axe | keine Verstöße auf 22 Seiten | hell, dunkel und 360 px; ersetzt keine Prüfung mit Screenreader |
| Skriptprüfung | ohne Befund | shellcheck |

Die GitHub-CI prüft jeden Commit zusätzlich mit PostgreSQL 17, den ausgelieferten Images und Trivy. Maßgeblich ist ihr Ergebnis am jeweiligen Commit.

## Durchlauf im echten Stack

Sieben echte Container und Mailpit, Browser gegen das echte Backend. **Einschränkung:** Für den lokalen Bau war die Debian- und Alpine-Paketquelle nicht erreichbar. Verwendet wurde das volle Python-Image ohne Aktualisierung der Systempakete; der übrige Aufbau war gleich.

| Ablauf | Ergebnis |
|---|---|
| Installation, Erstanmeldung mit Passwortwechsel und Zwei-Faktor | bestanden |
| Logo und Profilbild durch echtes ClamAV | bestanden |
| Link registrieren, anfragen, Benachrichtigung, freigeben, öffnen ohne Referer | bestanden |
| E-Mail über STARTTLS mit eigener CA | bestanden, **Simulation:** Mailpit |
| Import von 5.000 Domains | bestanden |
| Service Worker, Manifest, Offline-Seite | bestanden |
| Alle Seiten ohne CSP- oder Konsolenfehler | bestanden |
| Backup und Wiederherstellung auf leerem System | bestanden, 29 Sekunden, gleiche Prüfsumme der Daten |
| Falsches Kennwort, Abbruch, Backup aus neuerer Version | richtig abgewiesen |
| Update 0.3.0 auf eine Testversion 0.3.1 | bestanden, 30 Sekunden |
| Deinstallation mit und ohne Daten | bestanden |

Nach diesem Durchlauf kamen Handbuchdruck, Kontexthilfe und kleine Gestaltungsänderungen hinzu. Sie sind durch die automatischen Tests abgedeckt. `scripts/test-stack.sh` (Installation, Registrierung, Backup, Wiederherstellung) wurde mit dem Endstand erneut bestanden.

Im Durchlauf gefundene und behobene Fehler: Nach einem Update konnte das Backend Programmdateien wegen zu strenger Dateirechte nicht lesen. Lange Sperrlisten blockierten beim Einfügen den Browser. Der erste CI-Lauf zu 0.3.0 (52283278758) zeigte außerdem, dass lange Überschriften bei 360 px mit breiteren Schriften überliefen. Alle Seiten werden jetzt zusätzlich mit vergrößertem Zeichenabstand geprüft (WCAG 1.4.12).

## Nicht ausgeführt

- echtes Active Directory, echte Windows-Anmeldung an Domänen-PC oder Terminalserver
- Update einer bestehenden Installation von 0.2.0 auf 0.3.0 mit den Skripten (nur die Datenbankmigration ist geprüft)
- Umschreiben von E-Mails im Proxmox Mail Gateway (noch nicht entwickelt)
- gemeinsame Anmeldung über OpenID Connect (noch nicht entwickelt)
- OWASP ZAP, Prüfung mit Screenreader
- Installation als App auf echten Android-, iOS- und Windows-Geräten
- Parallelbetrieb mit einer anderen VAMIREO-Anwendung, Last und große Datenmengen
