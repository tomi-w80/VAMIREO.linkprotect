# Changelog

## [0.4.6] – 2026-12-28

### Hinzugefügt
- Sys → Einstellungen: E-Mails zu neuen Freigabeanfragen gehen wahlweise an alle Linkprüfer persönlich, nur an eine gemeinsame Adresse (zum Beispiel ein Ticketsystem) oder an beide. Ohne Änderung bleibt es bei den persönlichen E-Mails.

### Geändert
- Der Umschalter in der Navigation zeigt Symbol und Schriftzug „Link Protect“ wie in den anderen VAMIREO-Anwendungen.

## [0.4.5] – 2026-12-28

Dieses Update betrifft die Gateway-Erweiterung: `pmg/install.sh` auf dem Mail Gateway erneut ausführen.

### Geändert
- Bilder in E-Mails, zum Beispiel in Newslettern, bleiben erhalten. Das gilt für Bilder, Hintergrundbilder und Outlook-Bilder von öffentlichen Webservern. Bildadressen mit IP-Adresse, internem Namen, Sonderport oder Zugangsdaten werden weiterhin entfernt, ebenso Skripte, Formulare, Stylesheets und eingebettete Seiten. Mit `"remote_images": false` in `/etc/pmg/linkprotect.json` bleiben alle fremden Bilder gesperrt.

### Behoben
- Externe Stylesheets und Schriftarten in E-Mails wurden als Links im Portal registriert.
- Eingebettete Bilder in Stilangaben konnten beschädigt werden.

## [0.4.4] – 2026-12-28

### Geändert
- Portal, Linkprüfung, Regeln, Statistik und Benachrichtigungen zeigen Adressen im Klartext, zum Beispiel `www.example.org` statt `www[.]example[.]org`. Sie sind weiterhin nicht anklickbar. In E-Mails bleiben die Klammern.
- Linkprüfung: „Adresse kopieren“ übernimmt die vollständige Adresse in die Zwischenablage.

## [0.4.3] – 2026-12-28

### Hinzugefügt
- E-Mail-Versand über ein internes Relay ohne Verschlüsselung (Port 25). Die Administration muss bestätigen, dass der Mailserver nur im internen Netz erreichbar ist. Eine Anmeldung ist dabei nicht möglich, damit keine Zugangsdaten im Klartext übertragen werden.

## [0.4.2] – 2026-12-28

### Behoben
- Verzeichnisdienst: Das Dienstkonto wurde nur als vollständiger Bind-DN angenommen. Jetzt sind auch `name@domäne` und `DOMÄNE\name` möglich, wie in den anderen VAMIREO-Anwendungen.
- Bei ungültigen Angaben nennt die Meldung das betroffene Feld und ein Beispiel.

## [0.4.1] – 2026-12-28

### Geändert
- Neue Passwörter lokaler Konten dürfen nicht fast nur aus dem Namen der Organisation oder der Anwendung bestehen. Das gilt für jede Installation mit ihrem eigenen Namen; bestehende Passwörter bleiben gültig.

### Sicherheit
- Die Installationsanleitung zeigt, wie der HTTPS-Proxy die Registrierung von Links auf das Mail-Gateway begrenzt.

## [0.4.0] – 2026-12-28

### Hinzugefügt
- Links in eingehenden E-Mails lassen sich im Proxmox Mail Gateway durch Portaladressen ersetzen. Das Ziel steht entschärft daneben.
- Die neue Funktion erweitert die vorhandene Defang-Aktion um zwei Modi: `linkprotect` führt Links über das Portal, `inert` entschärft sie nur. Bestehende Regeln arbeiten unverändert weiter.
- Installation, Aktualisierung und Rückweg auf dem Gateway mit einem Skript, dazu ein Prüfwerkzeug für einzelne E-Mails ohne Eingriff in den Mailverkehr.

### Geändert
- Geschützte Adressen dürfen bis zu 8.192 Zeichen lang sein, vorher 2.048.

### Sicherheit
- Ist das Portal nicht erreichbar oder eine Adresse nicht zulässig, wird der Link entschärft. Mailteile, die sich nicht sicher aufbereiten lassen, werden durch einen Hinweis ersetzt.

### Technik
- `POST /api/gateway/links` nimmt alle Links einer E-Mail in einer Anfrage an und ersetzt `/api/gateway/register`. Der bisherige Testadapter entfällt.

## [0.3.0] – 2026-12-28

### Hinzugefügt
- Neuer Fachbereich für die Linkprüfung: Übersicht, Links, Freigaben, Regeln, Statistik und Protokoll.
- Freigaben gelten für genau eine Adresse, sind immer befristet und lassen sich widerrufen. Domain-Regeln können befristet sein; Sperrlisten mit bis zu 5.000 Domains lassen sich importieren.
- „Meine Anfragen“: Wer angemeldet eine Prüfung anfordert, sieht den Stand und wird über die Entscheidung benachrichtigt.
- Benachrichtigungen über die Glocke und auf Wunsch per E-Mail.
- Benutzereinstellungen mit Profilbild, Farbschema, E-Mail-Benachrichtigungen und Erneuerung der Zwei-Faktor-Anmeldung.
- Administration: eigene Rollen, E-Mail-Versand mit Vorlagen und Versandprotokoll, Einstellungen mit Löschfristen, Verweise auf andere VAMIREO-Anwendungen, unveränderliches Audit-Protokoll mit alten und neuen Werten.
- Handbuch mit Volltextsuche, Inhaltsverzeichnis, Druck einzelner Kapitel und „?“ neben jeder Seitenüberschrift.
- Die Anwendung lässt sich auf PC und Smartphone als App installieren.
- Skripte für Installation, Update, verschlüsseltes Backup, Wiederherstellung und Deinstallation.

### Geändert
- Neue Oberfläche unter `/app` mit eigenen Adressen je Seite; das Warnportal ist davon getrennt.
- Jedes Konto hat genau eine Rolle, entweder für den Sys-Bereich oder für den Fachbereich.
- Die Dauer geschützter Links steht jetzt in Sys → Einstellungen.

### Behoben
- Das Logo wird ohne leeren Rand angezeigt und ist in der Kopfzeile lesbar.

### Sicherheit
- Jeder Endpunkt verlangt genau ein Recht; ein Test schlägt fehl, wenn eines fehlt.
- Anmeldeversuche werden je tatsächlicher Client-Adresse begrenzt, auch hinter einem vorgelagerten Proxy.

### Technik
- Neue Dienste `redis`, `worker` und `scheduler`; das Backend hat ein Netz für ausgehende Verbindungen zu AD und Mailserver. `compose.ldap.yaml` entfällt.
- Die Umgebungsvariable `LINK_TTL_HOURS` entfällt. Neu sind `COMPOSE_FILE` und `TRUSTED_PROXY`. `scripts/init-env.sh` ist in `scripts/install.sh` aufgegangen.
- Datenbankmigration 0005. Bisherige Einzelfreigaben behalten ihren Stand.
- CI mit Lint, Typprüfung, Migrationsabgleich und Stack-Test (Installation, Backup, Wiederherstellung).

### Dokumentation
- Handbücher, Installation, Architektur, Datenmodell, Rollen, Anforderungsmatrix und Testreport überarbeitet; Datenschutzdokumentation neu.
- Offen bleiben die gemeinsame Anmeldung über den zentralen Anmeldedienst, das Umschreiben von E-Mails im Proxmox Mail Gateway und die Abnahme in der Zielumgebung.

## [0.2.0] – 2026-12-28 (Phase 2, Teilausbau)

### Hinzugefügt
- VAMIREO-Shell mit responsiver Navigation, Sys-Benutzern, festen Rollen, Organisationsdaten, Logo, Sys-Audit sowie Software-Info, Changelog und Handbuch.
- Lokale Anmeldung mit Argon2id, erzwungenem initialem Passwortwechsel, TOTP und einmaligen Wiederherstellungscodes.
- Separate Linkprüfer-Oberfläche. Keine fachlichen Rechte für Sys-Administratoren.
- Persistenter Organisationslogo-Upload mit zwingender ClamAV-Prüfung, Bildvalidierung und Rücksetzung auf das Produktlogo.
- Datenbankmigration 0002, Anmeldungsschutz, zusätzliche API- und Browser-Tests.
- AD/LDAP aus der recruiting-Referenz: LDAPS/STARTTLS mit zwingender Zertifikatsprüfung, eine verschachtelte Zugangsgruppe, objectGUID-Zuordnung und Sys-Verbindungstest.
- AD-Konten ohne Rechte bei Erstlogin, expliziter Import und fachliche Rollenkopie, ausdrücklich bestätigte Umstellung lokaler Nicht-Sys-Konten, 15-Minuten-Revalidierung und konfigurationsbezogener Sitzungswiderruf. Migration 0003 und optionales AD-Netz.
- Separater CI-Testjob mit Wegwerf-Samba-AD für LDAPS und STARTTLS.
- Windows-Anmeldung (SPNEGO/Kerberos mit AES), Sys-Keytab-Status, optionaler automatischer Login, AD-Rechteprüfung, separater Sitzungswiderruf und Datenbank-Replay-Schutz (Migration 0004).

### Sicherheit
- Pillow auf 13.0.0 aktualisiert, nachdem Trivy fünf kritische Befunde in 12.2.0 gemeldet hatte. Bilddekodierung zusätzlich bereits beim Öffnen auf PNG, JPEG und WebP begrenzt.

### Offen
- Phase 2 ist noch nicht abgeschlossen. OIDC, Abnahme des AD-/Kerberos-Anschlusses, frei definierbare Rollen, vollständige Sys-Vorgaben, echte Virenscanner-/Compose-Integration und Produktionsabnahme fehlen.

## [0.1.0] – 2026-12-28 (Entwicklungsstand)

### Hinzugefügt
- Warnportal mit VAMIREO.linkprotect-Logo und responsiver Darstellung.
- Gateway-Registrierung, signierte Linkreferenzen, verschlüsselte URL-Speicherung, Freigabeanfrage und lokale Pilotverwaltung.
- Compose-Entwurf, Migrationen, Unit-/API- und Browser-Tests, CI und Perl-Testadapter.

### Behoben
- CI-Runner auf Ubuntu 24.04 festgelegt; Trivy-Action auf verifizierten Release-Tag korrigiert.

### Sicherheit
- Vite und Vitest auf gepatchte Versionen angehoben; npm audit meldet lokal 0 bekannte Schwachstellen.
- Standardmäßig keine Weiterleitung. Sperren haben Vorrang. Nur HTTPS-Ziele können explizit geöffnet werden.
- Keine serverseitigen Aufrufe der Zielwebseiten, keine externen Prüfdienste.

### Dokumentation
- Pflichtenheft, Anforderungsmatrix, Entwicklungsplan, Architektur und Pilot-Testreport.
- Offene Anforderungen: vollständige Sys-Administrationsoberfläche, Authentifizierung, produktive PMG-Anbindung und alle Abnahmetests.
