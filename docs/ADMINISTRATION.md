# Administration – Entwicklungsstand 0.2.0, 28.12.2026

Nur isolierter Testbetrieb. Anmeldung unter `/app` ausschließlich per HTTPS. Initialen Sys-Administrator mit `./scripts/create-admin.sh` auf dem Docker-Host anlegen. Passwortwechsel und TOTP sind vor jedem Sys-Zugriff zwingend. Wiederherstellungscodes funktionieren jeweils nur einmal.

- Sys → Benutzer: lokale Konten ohne Rechte erstellen; anschließend explizit eine feste Rolle zuweisen. Eigene Rolle oder eigenes Konto können nicht verändert/deaktiviert werden.
- Sys → Organisation: Kontaktdaten und Logo bearbeiten. PNG, JPEG oder WebP bis 1 MiB; zwingende Malwareprüfung und Bildvalidierung. Rücksetzen stellt Produktlogo wieder her.
- Sys → Audit-Protokoll: Sys-Ereignisse. Fachliche Linkprüfung erfolgt ausschließlich über ein getrenntes Konto mit der Rolle Linkprüfung.
- Vollständige Sys-Pflichtgliederung, dynamische Rollen, Abnahme der LDAP-/Kerberos-Anbindung, OIDC, SMTP und vollständige Audit-Abnahme folgen.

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


## Active Directory

Unter Anbindungen → AD / LDAP ist die Konfiguration, einschließlich CA und Verbindungstest, erreichbar. Nur lokale Sys-Konten können die Einstellungen lesen oder ändern. Das Bind-Passwort wird verschlüsselt gespeichert und nie in den Formulardaten zurückgegeben. Änderungen widerrufen bestehende AD-Sitzungen beim nächsten Zugriff; lokale Konten sind davon unabhängig.

Unter Benutzer → AD-Konto übernehmen kann ein einzelnes AD-Mitglied anhand des Benutzernamens übernommen werden. Standard sind keine Rechte; die optional explizit gewählte Rollenkopie darf nur fachliche Rollen übernehmen. Neu angemeldete Konten haben keine Rechte. Unter Benutzer → Auf AD umstellen ist die explizite Umstellung eines lokalen Nicht-Sys-Kontos mit Bestätigung des exakten Namens möglich. Das AD-Konto muss der Zugangsgruppe angehören; Passwort, MFA, Sitzungen und bestehende Rechte werden bei Umstellung zurückgesetzt. Rollen anschließend ausdrücklich neu vergeben. Sys-Konten können weder übernommen noch auf AD umgestellt werden.

AD-Sitzungen werden mindestens bei der nächsten geschützten Anfrage nach 15 Minuten erneut geprüft; der Browser fragt laufende AD-Sitzungen einmal pro Minute ohne Verlängerung der Inaktivitätsfrist ab. Bei verweigerter/fehlgeschlagener Revalidierung endet die Sitzung. Der nächste Zugriff nach Änderung der AD-Konfiguration widerruft alte AD-Sitzungen. Keine Rechte aus AD-Gruppen.


## Windows-Anmeldung (Kerberos)

Unter Sys → Anbindungen → Windows-Anmeldung werden Realm (groß geschrieben), Aktivierung und automatischer Login eingestellt. Voraussetzung ist aktiviertes AD/LDAP derselben Domäne. Eine gültige Keytab muss bereits auf dem Server liegen. Die Statusansicht zeigt den erwarteten SPN, die Schlüsselversion KVNO und den Verschlüsselungstyp, niemals Schlüssel. Der Realm muss dem AD-Domänenteil des Base-DN entsprechen. Eine fehlerhafte Keytab, ein fremder SPN oder Nicht-AES-Schlüssel verhindern die Aktivierung.

Für Domänen-PCs und Terminalserver die Browser-Einstellungen per Gruppenrichtlinie auf den **exakten** HTTPS-Portalhostname begrenzen:
- Microsoft Edge / Chrome: `AuthServerAllowlist` mit dem FQDN ohne Wildcard, Portal über die lokale Intranetzone zulassen.
- Firefox: `network.negotiate-auth.trusted-uris` auf die exakte HTTPS-Ursprungsadresse begrenzen (Enterprise Policies verwenden).
- Keine NTLM-Fallbacks oder Kerberos-Delegation für diese Anwendung konfigurieren. Die Systemzeit von Clients, DC und Server muss übereinstimmen.

Erst mit einem Testkonto die manuelle Schaltfläche „Mit Windows-Anmeldung anmelden“ erproben, dann optional „Automatische Anmeldung versuchen“ einschalten. Nach Abmeldung unterdrückt der aktuelle Browser-Tab die automatische Wiederanmeldung. Die lokale Passwort-/TOTP-Anmeldung funktioniert unabhängig. Erfolgreiche Windows-Anmeldungen werden getrennt von LDAP-Passwortanmeldungen im Sys-Audit protokolliert. Die gleiche Zugangsgruppe und objectGUID-Zuordnung gelten; keine Sys-Rechte für AD-Konten.

Deaktivierung oder Änderung der Windows-Einstellungen widerruft Kerberos-Sitzungen bei ihrem nächsten Zugriff. LDAP-Passwortsitzungen bleiben davon unberührt (Änderungen der LDAP-Einstellungen treffen beide Arten). Bei Keytab-Rotation: Windows-Anmeldung deaktivieren, neuen Schlüssel bereitstellen, Backend neu erstellen und Keytab-Status prüfen; erst dann erneut aktivieren. Kein Ticket, keine Keytab und kein Dienstpasswort an Support oder GitHub senden. Die Windows-Abnahme auf euren echten Clients ist weiterhin offen.
