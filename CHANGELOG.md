# Changelog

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
