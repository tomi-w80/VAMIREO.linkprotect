# Administration – Entwicklungsstand 0.1.0, 28.12.2026

Nur privilegierte Testoperatoren mit Zugriff auf Docker-Host. Kein Web-Sys-Login. Vollständige Sys-Pflichtgliederung, LDAP, SMTP, lokale 2FA und Logo-Upload folgen in den nächsten Phasen.

```sh
docker compose exec backend python -m app.cli list
# Eine ID aus der Liste auswählen (Testdaten):
docker compose exec backend python -m app.cli inspect <ID>
docker compose exec backend python -m app.cli approve <ID>
docker compose exec backend python -m app.cli deny <ID>
docker compose exec backend python -m app.cli rule allow example.org
docker compose exec backend python -m app.cli rule deny example.org
docker compose exec backend python -m app.cli rule remove example.org
docker compose exec backend python -m app.cli purge
```

Inspect gibt vertrauliche Ziel-URL auf dem Terminal aus (nicht in Logs); keine realen Ziel-URLs im Pilot. Entscheidungen gelten höchstens bis zum Ablauf der Referenz. Deny schlägt Allow. Regeln gelten für exakt die Domain, nicht deren Subdomains. Freigabe ist keine Garantie. Einmalig kontrollieren, dass ein gesperrter oder abgelaufener Link nicht geöffnet wird. CLI-Purge entfernt abgelaufene Links, Audit-Aufbewahrung folgt später. Derzeit ist nur das Original-Produktlogo eingebaut. Kein manueller Austausch im Container; die geplante Sys-Organisation liefert den dauerhaften Upload mit Dateiprüfung/ClamAV.
