# Administration – Entwicklungsstand 0.2.0, 28.12.2026

Nur isolierter Testbetrieb. Anmeldung unter `/app` ausschließlich per HTTPS. Initialen Sys-Administrator mit `./scripts/create-admin.sh` auf dem Docker-Host anlegen. Passwortwechsel und TOTP sind vor jedem Sys-Zugriff zwingend. Wiederherstellungscodes funktionieren jeweils nur einmal.

- Sys → Benutzer: lokale Konten ohne Rechte erstellen; anschließend explizit eine feste Rolle zuweisen. Eigene Rolle oder eigenes Konto können nicht verändert/deaktiviert werden.
- Sys → Organisation: Kontaktdaten und Logo bearbeiten. PNG, JPEG oder WebP bis 1 MiB; zwingende Malwareprüfung und Bildvalidierung. Rücksetzen stellt Produktlogo wieder her.
- Sys → Audit-Protokoll: Sys-Ereignisse. Fachliche Linkprüfung erfolgt ausschließlich über ein getrenntes Konto mit der Rolle Linkprüfung.
- Vollständige Sys-Pflichtgliederung, dynamische Rollen, LDAP/Kerberos/OIDC, SMTP und vollständige Audit-Abnahme folgen.

Die privilegierte Host-CLI bleibt ausschließlich für Testoperatoren erhalten:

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

Inspect gibt vertrauliche Ziel-URL auf dem Terminal aus (nicht in Logs); keine realen Ziel-URLs im Pilot. Entscheidungen gelten höchstens bis zum Ablauf der Referenz. Deny schlägt Allow. Regeln gelten für exakt die Domain, nicht deren Subdomains. Freigabe ist keine Garantie. Einmalig kontrollieren, dass ein gesperrter oder abgelaufener Link nicht geöffnet wird. CLI-Purge entfernt abgelaufene Links, Audit-Aufbewahrung folgt später. Das Original-Produktlogo ist standardmäßig vorhanden; ein Sys-Upload ersetzt es dauerhaft im Header und Warnportal. Keine direkte Änderung im Container.
