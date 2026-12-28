# Testplan

## Automatisch bei jedem Push (CI)

| Bereich | Inhalt |
|---|---|
| Backend | Lint, Format, Typen, Migration vor und zurück, Abgleich von Modell und Migration, pytest mit PostgreSQL |
| Test-AD | LDAPS, STARTTLS und Kerberos gegen eine fiktive Samba-Domäne (Simulation) |
| Frontend | Lint, Typen, Vitest, Build |
| Browser | Playwright mit simulierten API-Antworten; axe auf allen Seiten hell, dunkel und 360 px |
| Mail-Gateway | Perl-Tests der Erweiterung unter Debian 13: Umschreiben, Zeichensätze, TLS-Testserver, Einbindung, Installation und Rückweg; Gateway-Module als Attrappen |
| Images | Bau und Trivy-Scan, kritische Befunde brechen ab |
| Stack | Skriptprüfung, Installation, Registrierung, Backup, Wiederherstellung mit echten Containern |

## Von Hand vor jeder Übernahme

- Durchlauf im echten Stack: Erstanmeldung, Logo, Benutzer, E-Mail, Link von der Registrierung bis zum Öffnen
- Update von der vorherigen Version
- Druck des Handbuchs

## Vor der Abnahme

- echtes AD, echte Windows-Anmeldung an Domänen-PC und Terminalserver
- Pilot auf dem Proxmox Mail Gateway mit einem Postfach (Installationsanleitung, Abschnitt 9), einschließlich Ausfall des Portals: Der Link muss dann entschärft sein
- Installation als App auf Android, iOS und Windows
- OWASP ZAP gegen die laufende Anwendung, Bedienung mit Screenreader
- Wiederherstellung mit realistischer Datenmenge

Nicht ausgeführte Tests werden nie als bestanden geführt.
