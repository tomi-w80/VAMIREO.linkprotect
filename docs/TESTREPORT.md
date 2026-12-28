# Testreport 0.4.6

28.12.2026. **Entwicklungsstand, keine Produktionsabnahme.** Alle Daten sind fiktiv.

## Automatische Tests

| Prüfung | Ergebnis | Umgebung |
|---|---|---|
| Backend, pytest | 115 bestanden | Python 3.12, PostgreSQL 16 lokal |
| LDAPS, STARTTLS, Kerberos | 3 bestanden, Dienstkonto als `name@domäne`, `DOMÄNE\name` und Bind-DN | **Simulation:** Samba-Test-AD im Container |
| Gateway-Erweiterung, Perl | 397 Prüfungen bestanden | Perl 5.38; **Attrappen** für die Gateway-Module, echter TLS-Testserver |
| Lint, Format, Typen (Backend und Frontend) | ohne Befund | ruff, mypy, ESLint, TypeScript |
| Abgleich Modell und Migration | keine Abweichung | Alembic |
| Migration 0004 → 0005 mit fiktiven Altdaten, zurück und erneut | bestanden | Status, Regeln, Rollen und Protokoll bleiben erhalten; PostgreSQL 16 |
| Vitest | 65 bestanden | einschließlich Kontrast aller Farbpaare und Hilfeverweise |
| Playwright | 50 bestanden | Chromium, **simulierte API-Antworten** |
| axe | keine Verstöße auf 22 Seiten | hell, dunkel und 360 px; ersetzt keine Prüfung mit Screenreader |
| Skriptprüfung | ohne Befund | shellcheck |

Die GitHub-CI prüft jeden Commit zusätzlich mit PostgreSQL 17, den ausgelieferten Images und Trivy. Maßgeblich ist ihr Ergebnis am jeweiligen Commit.

## Mail-Gateway

Ein Testsystem gibt es nicht. Ersatzweise wurde mit dem **Quellcode von pmg-api 9.1.11** (Proxmox, GitHub) und der auf dem Gateway eingesetzten `Defang.pm` geprüft. Echt waren Mail-Parser, Regelverarbeitung, Disclaimer, API und Regeldatenbank. **Ersetzt** waren die Zustellung an Postfix, die Erkennung von Dateitypen und die Proxmox-Fassung der MIME-Bibliothek.

| Ablauf | Ergebnis |
|---|---|
| Installationsskript mit Selbsttest, Entfernen stellt die Datei bytegleich wieder her | bestanden |
| Neue Modi über die API anlegen, lesen, ändern; falscher Wert wird abgelehnt | bestanden |
| Pilotregel vor bisheriger Regel, zwei Empfänger: Pilot erhält Portaladressen, die andere Person die bisherige Behandlung | bestanden |
| Dasselbe ohne erreichbares Portal: Pilot erhält entschärfte Links | bestanden |
| Bisherige Modi mit und ohne Erweiterung, 3.000 zufällige E-Mails | gleiche Ergebnisse (Prüfsumme) |
| E-Mail → Erweiterung → TLS → Backend → Status im Portal | bestanden |
| E-Mail mit 600 Links | 0,27 Sekunden |
| 120.000 zufällig zusammengesetzte schädliche HTML-Inhalte, Ergebnis von Chromium gelesen | kein erreichbares fremdes Ziel |

Dabei gefundene und behobene Fehler der Erweiterung: Links in `<style>` innerhalb von SVG blieben erhalten, sehr viele schließende Klammern hielten den Filter auf, ein stummer TLS-Server überschritt die Zeitgrenze, und der Selbsttest scheiterte an der Ladereihenfolge der Gateway-Module.

Zu 0.4.1 geprüft: Das nginx-Beispiel zur Begrenzung von `/api/gateway/` (Installationsanleitung, Abschnitt 3) lässt mit nginx 1.24 nur die eingetragene Adresse zu, auch bei verschleierten Pfaden.

Zu 0.4.5 geprüft: Bilder bleiben erhalten. 18.000 zufällig zusammengesetzte schädliche HTML-Inhalte wurden in Chromium wirklich geöffnet; angefordert wurden dabei ausschließlich Bilder. Der erste Lauf zeigte, dass externe Stylesheets als Links im Portal registriert wurden; das ist behoben. Mit ausgeschalteten Bildern bleibt das Ergebnis der 120.000 Inhalte unverändert.

## Rückmeldung aus der ersten Installation

Die Einrichtung des Verzeichnisdienstes wies ein Dienstkonto in der Schreibweise `name@domäne` ab. Der Test gegen das Test-AD hatte nur den Bind-DN verwendet. Behoben mit 0.4.2, alle drei Schreibweisen sind jetzt Teil dieses Tests. Laut Rückmeldung funktioniert die Anmeldung am echten Active Directory seitdem.

Der Mailserver ist dort nur über Port 25 ohne Verschlüsselung erreichbar. 0.4.3 ergänzt dafür das interne Relay, geprüft gegen einen lokalen SMTP-Server (Simulation).

Der Pilot am echten Mail-Gateway (PMG 9.1) hat mit einem Postfach begonnen. Laut Rückmeldung vom 28.12.2026 führen Links in Test-E-Mail und Newsletter zum Portal, die Benachrichtigung der Linkprüfung kommt per E-Mail an, und der Test mit angehaltenem Portal ist erledigt. Im Newsletter fehlten die Bilder, behoben mit 0.4.5; die Bestätigung auf dem Gateway steht aus. Seit 0.4.4 zeigen Portal und Fachbereich Adressen im Klartext.

## Durchlauf im echten Stack

Ausgeführt mit Version 0.3.0. Seitdem geändert ist die Registrierung; sie prüft `scripts/test-stack.sh` in der CI.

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

- eigene Prüfung am echten Active Directory (nur Rückmeldung zur Anmeldung), echte Windows-Anmeldung an Domänen-PC oder Terminalserver
- Update einer bestehenden Installation von 0.2.0 auf 0.3.0 mit den Skripten (nur die Datenbankmigration ist geprüft)
- eigene Prüfung auf einem laufenden Proxmox Mail Gateway (nur Rückmeldungen aus dem Pilot); Cluster und Dauerbetrieb dort
- Darstellung umgeschriebener E-Mails in Outlook und auf dem Smartphone; Webmailer nur nach Bildschirmfotos aus dem Pilot
- Update einer bestehenden Installation von 0.3.0 oder 0.4.5 auf 0.4.6
- gemeinsame Anmeldung über OpenID Connect (noch nicht entwickelt)
- OWASP ZAP, Prüfung mit Screenreader
- Installation als App auf echten Android-, iOS- und Windows-Geräten
- Parallelbetrieb mit einer anderen VAMIREO-Anwendung, Last und große Datenmengen
