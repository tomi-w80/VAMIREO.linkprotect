# Changelog

## [0.1.0] – 2026-12-28 (Entwicklungsstand)

### Hinzugefügt
- Warnportal mit VAMIREO.linkprotect-Logo und responsiver Darstellung.
- Gateway-Registrierung, signierte Linkreferenzen, verschlüsselte URL-Speicherung, Freigabeanfrage und lokale Pilotverwaltung.
- Compose-Entwurf, Migrationen, Unit-/API- und Browser-Tests, CI und Perl-Testadapter.

### Sicherheit
- Standardmäßig keine Weiterleitung. Sperren haben Vorrang. Nur HTTPS-Ziele können explizit geöffnet werden.
- Keine serverseitigen Aufrufe der Zielwebseiten, keine externen Prüfdienste.

### Dokumentation
- Pflichtenheft, Anforderungsmatrix, Entwicklungsplan, Architektur und Pilot-Testreport.
- Offene Anforderungen: vollständige Sys-Administrationsoberfläche, Authentifizierung, produktive PMG-Anbindung und alle Abnahmetests.
